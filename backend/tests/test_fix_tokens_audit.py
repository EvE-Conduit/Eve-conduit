"""Audit fixes: token refresh against a login at the same moment (DATA-03), the SSO request deadline (DATA-04),
undeletable logs in the Django back-office (AUTH-03) and the client address behind a CDN (AUTH-04)."""

import ipaddress
import threading
import time
from datetime import timedelta

import httpx
import pytest
from django.utils import timezone

from conduit.accounts.models import Token
from conduit.esi import tokens
from conduit.esi.exceptions import TokenInvalid


@pytest.fixture
def char(user):
    c = user.main_character
    Token.objects.filter(character=c).update(expires_at=timezone.now() + timedelta(seconds=10), refresh_token="RT-old",
                                             scopes="publicData")
    return c


# --- DATA-03 ---------------------------------------------------------------------------------------------


def test_a_login_during_a_refresh_is_kept(char, monkeypatch):
    def token_request(data):
        # While EVE answers the refresh, the owner logs in again granting a new scope.
        tokens.save_token(char, {"access_token": "AT-new-login", "refresh_token": "RT-new-login", "expires_in": 1199},
                          ["publicData", "esi-wallet.read_character_wallet.v1"])
        return {"access_token": "AT-old-grant", "refresh_token": "RT-old-grant-rotated", "expires_in": 1199}

    monkeypatch.setattr(tokens, "_token_request", token_request)
    assert tokens.get_access_token(char) == "AT-new-login"
    t = Token.objects.get(character=char)
    assert t.refresh_token == "RT-new-login" and t.access_token == "AT-new-login"
    assert "esi-wallet.read_character_wallet.v1" in t.scope_set


def test_invalid_grant_does_not_mark_a_fresh_login_invalid(char, monkeypatch):
    def token_request(data):
        tokens.save_token(char, {"access_token": "AT-new", "refresh_token": "RT-new", "expires_in": 1199}, ["publicData"])
        raise TokenInvalid("invalid_grant", oauth_error="invalid_grant")

    monkeypatch.setattr(tokens, "_token_request", token_request)
    assert tokens.get_access_token(char) == "AT-new"
    t = Token.objects.get(character=char)
    assert t.refresh_token == "RT-new" and t.valid is True


def test_refresh_still_saves_and_invalidates_without_a_new_login(char, monkeypatch):
    monkeypatch.setattr(tokens, "_token_request", lambda data: {"access_token": "AT-2", "refresh_token": "RT-2", "expires_in": 1199})
    assert tokens.get_access_token(char) == "AT-2"
    assert Token.objects.get(character=char).refresh_token == "RT-2"

    Token.objects.filter(character=char).update(expires_at=timezone.now())

    def refused(data):
        raise TokenInvalid("invalid_grant", oauth_error="invalid_grant")
    monkeypatch.setattr(tokens, "_token_request", refused)
    with pytest.raises(TokenInvalid):
        tokens.get_access_token(char)
    assert Token.objects.get(character=char).valid is False


# --- DATA-04 ---------------------------------------------------------------------------------------------


def test_sso_request_has_a_total_deadline():
    assert tokens.SSO_DEADLINE < tokens.REFRESH_LOCK_TTL
    release = threading.Event()
    started = time.monotonic()
    with pytest.raises(httpx.TimeoutException):
        tokens._with_deadline(lambda: release.wait(5), 0.2)  # a server trickling its answer
    assert time.monotonic() - started < 2
    release.set()


def test_token_request_uses_the_deadline(monkeypatch):
    monkeypatch.setattr(tokens, "_basic_auth", lambda: "Basic x")
    monkeypatch.setattr(tokens, "SSO_DEADLINE", 0.2)
    release = threading.Event()

    def slow_post(*a, **k):
        release.wait(5)
        return httpx.Response(200, json={}, request=httpx.Request("POST", tokens.TOKEN_URL))
    monkeypatch.setattr(tokens.httpx, "post", slow_post)
    with pytest.raises(httpx.HTTPError):
        tokens._token_request({"grant_type": "refresh_token", "refresh_token": "x"})
    release.set()


def test_deadline_passes_results_and_errors_through():
    assert tokens._with_deadline(lambda: 42, 1) == 42
    with pytest.raises(ValueError):
        tokens._with_deadline(lambda: int("x"), 1)


# --- AUTH-03 ---------------------------------------------------------------------------------------------


@pytest.mark.django_db
def test_admin_cannot_delete_snoop_audit_or_service_log_entries(client, admin_user, user):
    from conduit.audit.models import AuditEvent, ServiceLog, SnoopEvent

    admin_user.is_staff = True
    admin_user.save()
    snoop = SnoopEvent.objects.create(viewer_id=admin_user.pk, viewer_name="Admin Pilot", character_id=90000001,
                                      character_name="Pilot One", owner_id=user.pk, owner_name="Pilot One", section="mail")
    audit = AuditEvent.objects.create(action="site.admin_added", summary="made X an administrator")
    service = ServiceLog.objects.create(level="ERROR", logger="x", message="boom")
    client.force_login(admin_user)
    for path, pk in (("snoopevent", snoop.pk), ("auditevent", audit.pk), ("servicelog", service.pk)):
        r = client.post(f"/django-admin/audit/{path}/{pk}/delete/", {"post": "yes"})
        assert r.status_code == 403, path
        r = client.post(f"/django-admin/audit/{path}/", {"action": "delete_selected", "_selected_action": [pk], "post": "yes"})
        assert r.status_code in (200, 302, 403), path
    assert SnoopEvent.objects.filter(pk=snoop.pk).exists()
    assert AuditEvent.objects.filter(pk=audit.pk).exists()
    assert ServiceLog.objects.filter(pk=service.pk).exists()


# --- AUTH-04 ---------------------------------------------------------------------------------------------


CDN = [ipaddress.ip_network("127.0.0.0/8"), ipaddress.ip_network("203.0.113.0/24")]


def test_client_ip_walks_back_past_trusted_hops(rf, settings):
    from conduit.audit.services import client_ip

    settings.CONDUIT_TRUSTED_PROXIES = CDN
    # visitor 198.51.100.5 -> CDN edge 203.0.113.10 -> nginx (appends the CDN's address) -> gunicorn
    req = rf.get("/", REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="198.51.100.5, 203.0.113.10")
    assert client_ip(req) == "198.51.100.5"
    # Whatever the visitor wrote themselves, left of their own address, is ignored.
    req = rf.get("/", REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="10.9.9.9, 198.51.100.5, 203.0.113.10")
    assert client_ip(req) == "198.51.100.5"
    # Garbage before trusted hops: the last good address.
    req = rf.get("/", REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="nonsense, 203.0.113.10")
    assert client_ip(req) == "203.0.113.10"


def test_client_ip_default_proxies_unchanged(rf, settings):
    from conduit.audit.services import client_ip

    settings.CONDUIT_TRUSTED_PROXIES = [ipaddress.ip_network("127.0.0.0/8")]
    req = rf.get("/", REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="1.2.3.4, 198.51.100.5")
    assert client_ip(req) == "198.51.100.5"  # last hop, as before
    req = rf.get("/", REMOTE_ADDR="198.51.100.9", HTTP_X_FORWARDED_FOR="1.2.3.4")
    assert client_ip(req) == "198.51.100.9"  # not from a trusted proxy: the header isn't believed
    req = rf.get("/", REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="1.2.3.4, bogus")
    assert client_ip(req) == "127.0.0.1"


@pytest.mark.django_db
def test_behind_a_cdn_one_visitor_does_not_lock_out_others(client, settings):
    settings.CONDUIT_TRUSTED_PROXIES = CDN
    for _ in range(41):
        client.get("/sso/login", REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="198.51.100.66, 203.0.113.11")
    r = client.get("/sso/login", REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="192.0.2.200, 203.0.113.11")
    assert r.status_code != 429
