"""Turning events into webhook requests."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time

import httpx
from celery import shared_task
from django.conf import settings
from django.utils import timezone

from . import bus
from .safety import UnsafeUrl, check_url, pin

log = logging.getLogger(__name__)
LEVEL_COLORS = {"info": 0x38BDF8, "success": 0x34D399, "warning": 0xFBBF24, "danger": 0xF43F5E}


def describe(event: dict) -> tuple[str, str, str]:
    """A human title, description and level for an event."""
    data = event.get("data", {})
    etype = bus.EVENT_TYPES.get(event["event"])
    title = data.get("title") or (etype.label if etype else event["event"])
    text = data.get("summary") or data.get("body") or ""
    if not text:
        text = ", ".join(f"{k}: {v}" for k, v in data.items() if isinstance(v, (str, int, float)) and not k.endswith("_id"))
    return title, text[:1800], data.get("level", "info")


def discord_mentions(event: dict, mention: str = "", always: bool = False) -> tuple[str, dict]:
    """The message text that makes Discord ping people, and the ``allowed_mentions`` that lets it.

    ``mention`` is the webhook's own setting ("here", "everyone" or a role id): used when the event asks for a ping
    (``ping: true`` in its payload) or when the webhook pings on every message. An event may also name roles of its
    own (``mention_roles``: role ids), e.g. a timer that pings the capital pilots; those are used when it asks for a
    ping. Nothing else in the message can ping: text people typed stays text."""
    data = event.get("data", {})
    ping = bool(data.get("ping"))
    wanted: list[str] = []
    if mention and (ping or always):
        wanted.append(mention)
    if ping:
        wanted.extend(str(r) for r in data.get("mention_roles") or [] if str(r).isdigit())
    parts, roles = [], []
    for m in dict.fromkeys(wanted):
        if m in ("here", "everyone"):
            parts.append(f"@{m}")
        elif m.isdigit():
            parts.append(f"<@&{m}>")
            roles.append(m)
    allowed = {"parse": ["everyone"] if any(p.startswith("@") for p in parts) else [], "roles": roles}
    return " ".join(parts), allowed


def render(kind: str, event: dict, mention: str = "", mention_always: bool = False) -> dict:
    if kind == "json":
        return event
    title, text, level = describe(event)
    site = settings.SITE_URL
    if kind == "discord":
        title, text = _discord_plain_links(title), _discord_plain_links(text)
        embed = {
            "title": title[:256],
            "description": text[:1800],
            "color": LEVEL_COLORS.get(level, LEVEL_COLORS["info"]),
            "timestamp": event["at"],
            "footer": {"text": f"EvE Conduit · {event['event']}"},
        }
        link = event.get("data", {}).get("link")
        if link:
            embed["url"] = site + link if link.startswith("/") else link
        content, allowed = discord_mentions(event, mention, mention_always)
        return {"username": "EvE Conduit", "content": content, "embeds": [embed], "allowed_mentions": allowed}
    # slack: <...> makes pings (<!channel>) and disguised links, and titles can be text people typed (a fit's or an
    # announcement's name), so escape the three characters Slack asks for.
    title, text = _slack_escape(title), _slack_escape(text)
    return {"text": f"*{title}*\n{text}" if text else f"*{title}*"}


def _discord_plain_links(value: str) -> str:
    """Titles and texts carry things people typed (a join request's message, a fleet's form-up, a note on a blueprint
    request), and Discord would show "[Verify here](https://evil.example)" in them as a link that hides where it
    goes, under the site's own name. A zero-width space between "]" and "(" leaves the text readable and the address
    in plain sight. Nothing the site or its plugins write uses such links; bold, lists and the rest stay as they are.
    """
    return (value or "").replace("](", "]\u200b(")


def _slack_escape(value: str) -> str:
    return (value or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def sign(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def _client() -> httpx.Client:
    # No redirects: a 3xx could bounce the request to an internal address.
    return httpx.Client(timeout=10, follow_redirects=False)


def send(url: str, body: bytes, headers: dict[str, str]) -> int:
    """POST ``body`` to ``url`` and return the status. The host is checked and resolved first, and the request
    goes to the address that was checked. Only the status comes back: the reply body is never read, so an admin
    can't use a webhook to read whatever the URL returns."""
    addresses = check_url(url)
    target, pinned_headers, extensions = pin(url, addresses)
    with _client() as client, client.stream("POST", target, content=body, headers={**headers, **pinned_headers},
                                            extensions=extensions) as resp:
        return resp.status_code


@bus.on("*")
def _queue(event: bus.Event):
    from .models import Webhook
    from .pings import apply

    data = apply(event.as_dict())
    for hook_id, events in Webhook.objects.filter(enabled=True).values_list("pk", "events"):
        # "Every event" leaves out private ones (one member's notifications, leadership-only announcements, hidden
        # groups' members).
        if (not events and not (bus.is_private(event.name) or event.private)) or event.name in events:
            deliver.delay(hook_id, data)


@shared_task(bind=True, max_retries=4)
def deliver(self, hook_id: int, event: dict, retry: bool = True) -> str:
    from .models import Webhook, WebhookDelivery

    hook = Webhook.objects.filter(pk=hook_id, enabled=True).first()
    if hook is None:
        return "gone"
    body = json.dumps(render(hook.kind, event, hook.mention, hook.mention_always), default=str).encode()
    headers = {"Content-Type": "application/json", "User-Agent": "EvE-Conduit-Webhooks"}
    if hook.kind == "json":
        headers["X-Conduit-Event"] = event["event"]
        headers["X-Conduit-Signature"] = sign(hook.secret, body)
    started = time.monotonic()
    status, error, unsafe = None, "", False
    try:
        status = send(hook.url, body, headers)
        if not 200 <= status < 300:
            error = f"HTTP {status}" + (" (redirects are not followed)" if 300 <= status < 400 else "")
    except UnsafeUrl as exc:
        error, unsafe = str(exc)[:300], True
    except httpx.TimeoutException:
        error = "timed out"
    except httpx.HTTPError as exc:
        error = f"connection failed ({exc.__class__.__name__})"
    ok = not error
    WebhookDelivery.objects.create(
        webhook=hook, event=event["event"], status=status, ok=ok, error=error,
        duration_ms=int((time.monotonic() - started) * 1000), attempt=self.request.retries + 1,
    )
    hook.last_status, hook.last_error, hook.last_delivery_at = status, error, timezone.now()
    hook.failures = 0 if ok else hook.failures + 1
    hook.save(update_fields=["last_status", "last_error", "last_delivery_at", "failures"])
    if retry and not ok and not unsafe and (status is None or status == 429 or status >= 500) and self.request.retries < self.max_retries:
        raise self.retry(countdown=30 * 2**self.request.retries)
    return "ok" if ok else "failed"
