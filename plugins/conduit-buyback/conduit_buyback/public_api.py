"""Mounted at /api/public/p/buyback/ for everyone, signed in or not. Only programs marked public show up here.

Quotes made here never belong to an account (even when the visitor is signed in), so another site can't make
quotes in a member's name.
"""

import ipaddress

from django.core.cache import cache
from ninja import Router, Schema
from ninja.errors import HttpError
from pydantic import Field

from conduit.audit.services import client_ip

from . import services
from .models import BuybackSettings, Program, Quote

router = Router(tags=["buyback (public)"])
#: Quotes per visitor in ``WINDOW`` seconds. A visitor is an IPv4 address or an IPv6 /64 (what one home or server gets,
#: so a single machine can't count as millions of visitors).
QUOTE_LIMIT = 30
#: Quotes kept (with a tracking number) for all visitors together in ``WINDOW`` seconds. Past it the calculator still
#: prices pastes (stored prices only, so cheap), it just doesn't keep them: a few addresses can't lock everyone out, and
#: many can't fill the database.
GLOBAL_LIMIT = 600
WINDOW = 600
#: Far more than the lines a public quote takes (``pricing.PUBLIC_MAX_LINES``) could need.
MAX_PASTE = 40_000


def _public(program_id: int) -> Program:
    p = Program.objects.filter(pk=program_id, public=True, active=True).select_related("owner__corporation").first()
    if p is None:
        raise HttpError(404, "No such program")
    return p


@router.get("/programs")
def programs(request):
    qs = Program.objects.filter(public=True, active=True).select_related("owner__corporation").prefetch_related("locations", "item_rules")
    s = BuybackSettings.load()
    return {"programs": [services.program_out(p, settings=s) for p in qs], "prices": services.prices_out(s)}


@router.get("/programs/{program_id}")
def program(request, program_id: int):
    return services.program_out(_public(program_id))


class QuoteIn(Schema):
    text: str = Field(max_length=MAX_PASTE)


STORED_KEY = "buyback:public-quotes:stored"


def visitor(request) -> str:
    """Who is asking, for the limit: the IPv4 address, or the /64 network of an IPv6 address."""
    ip = client_ip(request) or "unknown"
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    if addr.version == 6:
        if addr.ipv4_mapped:
            return str(addr.ipv4_mapped)
        return str(ipaddress.ip_network(f"{addr}/64", strict=False))
    return str(addr)


def _count(request) -> None:
    if services.count_use(f"buyback:public-quotes:{visitor(request)}", WINDOW) > QUOTE_LIMIT:
        raise HttpError(429, "Too many quotes; wait a few minutes")


@router.post("/programs/{program_id}/quote")
def make_quote(request, program_id: int, payload: QuoteIn):
    p = _public(program_id)
    _count(request)
    store = (cache.get(STORED_KEY) or 0) < GLOBAL_LIMIT
    try:
        out = services.quote(p, payload.text, user=None, public=True, store=store)
    except services.BuybackError as exc:
        raise HttpError(exc.status, str(exc)) from None
    if out.get("quote"):
        services.count_use(STORED_KEY, WINDOW)
    return out


@router.get("/quotes/{tracking_number}")
def get_quote(request, tracking_number: str):
    """A public quote, for whoever has its tracking number. Contracts show only their state, not who made them."""
    q = Quote.objects.select_related("program__owner__corporation").filter(tracking_number=tracking_number.lower(), public=True).first()
    if q is None:
        raise HttpError(404, "No such quote")
    latest = q.contracts.first()
    return {
        **services.quote_out(q, with_lines=True),
        "contract": {"status": latest.status, "status_label": services.STATUS_LABELS.get(latest.status, latest.status)} if latest else None,
    }
