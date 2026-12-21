from datetime import timedelta

import pytest
from django.utils import timezone

from conduit.access.models import State
from conduit.accounts.models import Character, Token, User
from conduit.eve.models import EveAlliance, EveCorporation


@pytest.fixture(autouse=True)
def _clear_cache():
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Tests never reach the internet (ESI, Discord, zKillboard...): looking up or connecting to anything but this
    machine fails at once, so a test can't pass or hang on whatever a real server answers. (No leading underscore:
    the plugins' conftests take core's fixtures with a star import.)"""
    import ipaddress
    import socket

    def local(host) -> bool:
        if host in ("localhost", "", None):
            return True
        try:
            return ipaddress.ip_address(str(host).split("%")[0]).is_loopback
        except ValueError:
            return False

    real_connect, real_connect_ex, real_getaddrinfo = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo

    def connect(self, address):
        if isinstance(address, tuple) and not local(address[0]):
            raise OSError(f"tests may not connect to {address[0]}")
        return real_connect(self, address)

    def connect_ex(self, address):
        if isinstance(address, tuple) and not local(address[0]):
            raise OSError(f"tests may not connect to {address[0]}")
        return real_connect_ex(self, address)

    def getaddrinfo(host, port=None, *args, **kwargs):
        name = (host.decode() if isinstance(host, bytes) else str(host or "")).rstrip(".").lower()
        if name.endswith(".example") or name in ("example.com", "example.org", "example.net"):
            # Reserved for examples: answer with example.com's documented public address, without asking DNS.
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", int(port or 0)))]
        if not local(host if not isinstance(host, bytes) else host.decode()):
            raise socket.gaierror(f"tests may not look up {host}")
        return real_getaddrinfo(host, port, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)


@pytest.fixture(autouse=True)
def _no_affiliation_calls(monkeypatch):
    """Linking a character queues an ESI affiliation update; keep tests offline."""
    from conduit.eve import tasks

    monkeypatch.setattr(tasks.update_affiliations, "delay", lambda *a, **k: None)
    from conduit.sheet import tasks as sheet_tasks

    monkeypatch.setattr(sheet_tasks.sync_section, "delay", lambda *a, **k: None)


@pytest.fixture
def corp(db):
    alliance = EveAlliance.objects.create(id=99000001, name="Test Alliance", ticker="TEST")
    return EveCorporation.objects.create(id=98000001, name="Test Corp", ticker="TCORP", alliance=alliance)


def member_state():
    """A members' state (not public) for test users; the lowest priority so it never outranks a test's own."""
    return State.objects.get_or_create(name="Test Member", defaults={"priority": -1000})[0]


def make_user(char_id=90000001, name="Pilot One", corporation=None, scopes="publicData", member=True):
    """A user with a main character. ``member`` puts them in a members' state, so members-only plugins let them in."""
    user = User.objects.create(username=f"char_{char_id}", state=member_state() if member else None)
    char = Character.objects.create(
        id=char_id,
        name=name,
        owner_hash=f"hash-{char_id}",
        user=user,
        corporation=corporation,
        alliance=corporation.alliance if corporation else None,
    )
    Token.objects.create(
        character=char,
        access_token="access",
        refresh_token="refresh",
        expires_at=timezone.now() + timedelta(minutes=20),
        scopes=scopes,
    )
    user.main_character = char
    user.save()
    return user


@pytest.fixture
def user(db):
    return make_user()


@pytest.fixture
def admin_user(db):
    u = make_user(90000099, "Admin Pilot")
    u.is_superuser = True
    u.save()
    return u


@pytest.fixture
def api_client(client):
    """Django test client that sends JSON and passes CSRF like the web UI does."""
    from django.test import Client

    c = Client(enforce_csrf_checks=True)
    c.get("/api/core/bootstrap")

    def call(method, path, data=None):
        kwargs = {"content_type": "application/json", "HTTP_X_CSRFTOKEN": c.cookies["csrftoken"].value}
        if data is not None:
            kwargs["data"] = data
        return getattr(c, method)(path, **kwargs)

    c.call = call
    return c


@pytest.fixture(autouse=True)
def _public_dns(monkeypatch):
    """Webhook URLs are resolved to refuse internal addresses; keep tests offline with a public answer
    unless a test patches resolution itself."""
    import socket

    real = socket.getaddrinfo

    def fake(host, port, *args, **kwargs):
        if host.endswith((".example", ".example.com")) or host in {"example.com", "discord.example", "hooks.example"}:
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]
        return real(host, port, *args, **kwargs)

    monkeypatch.setattr("conduit.events.safety.socket.getaddrinfo", fake)
