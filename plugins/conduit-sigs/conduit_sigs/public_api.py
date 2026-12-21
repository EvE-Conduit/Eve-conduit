"""Mounted at /api/public/p/sigs/ for everyone, signed in or not: each SIG's own page.

Read only. It shows what the public page shows and nothing else: never vetters, counts or who has asked. Lookups are
rate-limited by IP address, so the slugs can't be guessed by brute force.
"""

from conduit.audit.services import client_ip
from django.core.cache import cache
from ninja import Router
from ninja.errors import HttpError

from . import services
from .models import Program

router = Router(tags=["sigs (public)"])
#: Lookups one visitor (by IP address) may make in ``WINDOW`` seconds.
LOOKUP_LIMIT, WINDOW = 60, 600


def _count(request) -> None:
    key = f"sigs:public-lookup:{client_ip(request) or 'unknown'}"
    cache.add(key, 0, timeout=WINDOW)
    try:
        used = cache.incr(key)
    except ValueError:  # expired between add and incr
        cache.set(key, 1, timeout=WINDOW)
        used = 1
    if used > LOOKUP_LIMIT:
        raise HttpError(429, "Too many tries from here; wait a few minutes")


@router.get("/program/{slug}")
def program(request, slug: str):
    _count(request)
    p = Program.objects.filter(slug=(slug or "").lower()[:40]).first()
    if p is None or not p.link_enabled:
        raise HttpError(404, "This SIG isn't taking requests")
    return {**services.program_public(p), "join": f"/p/sigs/join/{p.slug}",
            "sign_in": f"/sso/login?next=/p/sigs/join/{p.slug}"}
