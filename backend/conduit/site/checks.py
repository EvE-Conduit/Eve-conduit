"""Warnings about risky production settings, on Administration > Health and from ``manage.py check --deploy``.

They're deploy checks on purpose: as ordinary checks Django would print them before every management command
(migrate, collectstatic ...), on stderr, where installers that watch for errors mistake them for failures."""

from django.conf import settings
from django.core.checks import Warning, register

DOC = "See docs/security.md."


def security_warnings() -> list[dict]:
    out = []
    production = not settings.DEBUG

    def warn(code, msg, hint):
        out.append({"id": f"conduit.W{code:03d}", "message": msg, "hint": f"{hint} {DOC}"})

    if production and not settings.CONDUIT_TOKEN_KEY:
        warn(1, "CONDUIT_TOKEN_KEY is not set, so stored EVE logins are encrypted with a key derived from CONDUIT_SECRET_KEY.",
             "Set CONDUIT_TOKEN_KEY to its own Fernet key, then run `manage.py rotate_token_key`.")
    if settings.DEBUG and settings.SITE_URL.startswith("https://"):
        warn(2, "CONDUIT_DEBUG is on for a public (https) site: errors show source code and settings to visitors.",
             "Remove CONDUIT_DEBUG from the environment.")
    if production and len(settings.SECRET_KEY) < 40:
        warn(3, "CONDUIT_SECRET_KEY is shorter than 40 characters.", "Generate a long random value.")
    if production and not settings.SITE_URL.startswith("https://"):
        warn(4, "CONDUIT_SITE_URL isn't https://, so session cookies are sent without the Secure flag.",
             "Serve the site over HTTPS and set CONDUIT_SITE_URL to the https:// address.")
    if settings.CONDUIT_WEBHOOK_ALLOW_PRIVATE:
        warn(5, "CONDUIT_WEBHOOK_ALLOW_PRIVATE is on: webhooks may post to private and internal addresses.",
             "Leave it off unless webhooks really must reach internal services.")
    if production and settings.CONDUIT_DJANGO_ADMIN:
        warn(6, "The Django back-office is reachable at /django-admin/.",
             "Set CONDUIT_DJANGO_ADMIN=false, or allow it only from trusted addresses in nginx/Caddy.")
    if not settings.CONDUIT_RATE_LIMITS:
        warn(7, "Rate limiting is switched off (CONDUIT_RATE_LIMITS=false).", "Switch it back on unless the proxy limits requests.")
    unlimited = _unlimited_staff_groups()
    if unlimited:
        warn(8, "These groups give site permissions and are open to any state, so whoever is in them keeps those "
                f"permissions after leaving the alliance (as a Guest): {', '.join(unlimited)}.",
             "Set Allowed states on each of them (for example Member), so people leave them when they leave.")
    routes = _self_service_routes()
    if routes:
        warn(10, "Anyone allowed may join these groups, and they lead to a group that gives site permissions (as its "
                 f"leader group, or through a smart group's rules), so a member can join and then take those permissions: "
                 f"{', '.join(routes)}.",
             "Close those groups (leaders or admins add members), or remove them as leader groups and from the rules.")
    if production and _cache_without_password(getattr(settings, "REDIS_URL", "")):
        warn(9, "Redis (the cache and task queue) has no password. The app keeps pickled data there, so anyone who can "
                "write to it, such as another account on this server, could run code as the app.",
             _CACHE_HINTS.get(settings.CONDUIT_INSTALL_KIND, "Give Redis a password and add it to REDIS_URL "
                                                              "(redis://:PASSWORD@host:6379/0)."))
    return out


_CACHE_HINTS = {
    "baremetal": "Run `sudo conduit cache-password`: it gives Redis a password, puts it in conduit.env and restarts.",
    "docker": "Add REDIS_PASSWORD=<40 random letters and digits> to .env, then run `docker compose up -d`.",
    "windows": "In the install folder, add `--auth Password --password <40 random letters and digits>` to the arguments "
               "in services\\conduit-garnet.xml, set REDIS_URL=redis://:<that password>@127.0.0.1:<port>/0 in conduit.env, "
               "then run `Restart-Service conduit-garnet` and `conduit restart` in an administrator PowerShell.",
}


def _cache_without_password(url: str) -> bool:
    """True for a redis:// URL with no password; unix sockets and empty URLs (no Redis) are left alone."""
    from urllib.parse import urlsplit

    if not (url or "").startswith(("redis://", "rediss://")):
        return False
    return not urlsplit(url).password


def _unlimited_staff_groups() -> list[str]:
    """Names of groups with no allowed states that give core permissions. Empty if the database isn't ready."""
    try:
        from django.contrib.auth.models import Group

        from conduit.access.services import STAFF_APPS

        return sorted(
            Group.objects.filter(permissions__content_type__app_label__in=STAFF_APPS)
            .exclude(profile__allowed_states__isnull=False)
            .values_list("name", flat=True)
            .distinct()
        )
    except Exception:  # noqa: BLE001 - checks run before migrate too
        return []


def _self_service_routes() -> list[str]:
    try:
        from conduit.access.services import self_service_routes

        return self_service_routes()
    except Exception:  # noqa: BLE001 - checks run before migrate too
        return []


@register(deploy=True)
def check_security(app_configs, **kwargs):
    return [Warning(w["message"], hint=w["hint"], id=w["id"]) for w in security_warnings()]
