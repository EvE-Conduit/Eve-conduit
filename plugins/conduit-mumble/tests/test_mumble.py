"""Mumble: accounts, what the authenticator is told, temporary access links, settings and group mapping."""

from datetime import timedelta

import pytest
from django.contrib.auth.models import Group, Permission
from django.core.cache import cache
from django.utils import timezone

from conduit.access.groups import add_member
from conduit.external import areas
from conduit.external.models import ApiKey
from conduit.notify.models import Notification
from conduit.plugins.services import set_enabled, sync_installed
from conduit_mumble import services
from conduit_mumble.models import GroupMapping, MumbleSettings, MumbleUser, TempLink, TempUser
from tests.conftest import make_user


@pytest.fixture
def setup(db, corp):
    sync_installed()
    set_enabled("mumble", True)
    MumbleSettings.objects.update_or_create(pk=1, defaults={"host": "voice.example.com", "port": 64738, "server_name": "Test comms"})
    caps = Group.objects.create(name="Capitals")
    GroupMapping.objects.create(group=caps, mumble_group="capitals")
    pilot = make_user(90000001, "Pilot One", corporation=corp)
    pilot.user_permissions.add(Permission.objects.get(codename="access_mumble"))
    GroupMapping.objects.create(state=pilot.state, mumble_group="member")
    return pilot, caps


@pytest.fixture
def authenticator(db):
    """What the authenticator next to the Mumble server does: calls with an API key holding p.mumble:auth."""
    areas.set_enabled("p.mumble", True)
    _, secret = ApiKey.issue(name="Mumble authenticator", scopes=["p.mumble:auth"])

    def call(client, method, path, data=None):
        kwargs = {"HTTP_AUTHORIZATION": f"Bearer {secret}", "content_type": "application/json"}
        if data is not None:
            kwargs["data"] = data
        return getattr(client, method)(f"/api/v1/p/mumble{path}", **kwargs)

    return call


def login(client, auth, name, password="", certhash=""):
    resp = auth(client, "post", "/authenticate", {"name": name, "password": password, "certhash": certhash, "version": "1.0.0"})
    assert resp.status_code == 200, resp.content
    return resp.json()


def create(api_client, pilot, password=""):
    api_client.force_login(pilot)
    resp = api_client.call("post", "/api/p/mumble/account", {"password": password})
    assert resp.status_code == 200, resp.content
    return resp.json()


# --- accounts ---------------------------------------------------------------------------------------------------------


def test_member_creates_an_account_and_sees_what_they_get(setup, api_client):
    pilot, caps = setup
    add_member(pilot, caps, "admin")
    api_client.force_login(pilot)
    me = api_client.call("get", "/api/p/mumble/me").json()
    assert me["configured"] and me["can_link"] and me["account"] is None
    assert me["username_preview"] == "Pilot_One" and me["display_preview"] == "[TCORP] Pilot One"
    assert me["groups_due"] == ["capitals", "member"] and me["server"] == {"name": "Test comms", "host": "voice.example.com", "port": 64738}

    body = create(api_client, pilot)
    assert body["account"]["username"] == "Pilot_One" and body["account"]["display_name"] == "[TCORP] Pilot One"
    assert len(body["password"]) == 14 and body["connect_url"].startswith("mumble://Pilot_One:") and "@voice.example.com:64738/" in body["connect_url"]
    assert body["account"]["url"] == "mumble://Pilot_One@voice.example.com:64738/?title=Test+comms&version=1.2.0"
    acct = MumbleUser.objects.get(user=pilot)
    assert acct.password_hash.startswith(("pbkdf2", "argon2", "scrypt", "bcrypt", "md5")) and body["password"] not in acct.password_hash
    # Only one account each.
    assert api_client.call("post", "/api/p/mumble/account", {"password": ""}).status_code == 409


def test_own_password_must_be_long_enough(setup, api_client):
    pilot, _ = setup
    api_client.force_login(pilot)
    resp = api_client.call("post", "/api/p/mumble/account", {"password": "short"})
    assert resp.status_code == 400 and "8 characters" in resp.json()["detail"]
    body = create(api_client, pilot, "correct horse battery")
    assert body["password"] == "correct horse battery"


def test_no_access_no_account(setup, api_client):
    pilot, _ = setup
    pilot.user_permissions.clear()
    api_client.force_login(pilot)
    assert api_client.call("post", "/api/p/mumble/account", {"password": ""}).status_code == 403
    assert not api_client.call("get", "/api/p/mumble/me").json()["can_link"]


def test_usernames_are_unique_and_mumble_safe(setup, corp):
    pilot, _ = setup
    s = MumbleSettings.load()
    s.username_format = "{corp_ticker}-{character}"
    s.save()
    assert services.username_for(pilot, s) == "TCORP-Pilot_One"
    other = make_user(90000002, "Pilot One", corporation=corp)  # same name on another account
    services.create_account(pilot, s=s)
    assert services.username_for(other, s) == "TCORP-Pilot_One_2"
    odd = make_user(90000003, "Jöhn   O'Brien", corporation=corp)
    assert services.username_for(odd, s) == "TCORP-J_hn_O_Brien"


# --- what the authenticator is told -----------------------------------------------------------------------------------


def test_authenticator_gets_id_name_and_groups(setup, api_client, client, authenticator):
    pilot, caps = setup
    add_member(pilot, caps, "admin")
    password = create(api_client, pilot)["password"]
    answer = login(client, authenticator, "pilot_one", password)  # Mumble names are matched without case
    assert answer == {"result": "ok", "id": pilot.pk, "name": "[TCORP] Pilot One", "groups": ["capitals", "member"], "kind": "member"}
    acct = MumbleUser.objects.get(user=pilot)
    assert acct.last_login_at is not None and acct.groups == ["capitals", "member"]
    assert MumbleSettings.load().authenticator_seen_at is not None and MumbleSettings.load().authenticator_version == "1.0.0"

    assert login(client, authenticator, "Pilot_One", "wrong") == {"result": "reject"}
    assert login(client, authenticator, "Nobody", "x") == {"result": "fallthrough"}
    assert authenticator(client, "get", "/users/by-name?name=PILOT_ONE").json() == {"id": pilot.pk}
    assert authenticator(client, "get", "/users/by-name?name=nobody").status_code == 404
    info = authenticator(client, "get", f"/users/{pilot.pk}").json()
    assert info["name"] == "[TCORP] Pilot One" and info["username"] == "Pilot_One" and "90000001" in info["texture_url"]
    assert authenticator(client, "get", "/users/424242").status_code == 404
    assert authenticator(client, "post", "/ping", {"version": "1.0.1"}).json()["ok"]


def test_groups_follow_the_site_at_every_login(setup, api_client, client, authenticator):
    pilot, caps = setup
    password = create(api_client, pilot)["password"]
    assert login(client, authenticator, "Pilot_One", password)["groups"] == ["member"]
    add_member(pilot, caps, "admin")
    assert login(client, authenticator, "Pilot_One", password)["groups"] == ["capitals", "member"]
    pilot.user_permissions.clear()
    assert login(client, authenticator, "Pilot_One", password) == {"result": "reject", "reason": "no access"}


def test_certificate_is_remembered_after_a_password_login(setup, api_client, client, authenticator):
    pilot, _ = setup
    password = create(api_client, pilot)["password"]
    cert = "ab" * 20
    assert login(client, authenticator, "Pilot_One", "", cert)["result"] == "reject"  # unknown certificate yet
    assert login(client, authenticator, "Pilot_One", password, cert)["result"] == "ok"
    assert MumbleUser.objects.get(user=pilot).cert_hash == cert
    assert login(client, authenticator, "Pilot_One", "", cert)["result"] == "ok"
    assert login(client, authenticator, "Pilot_One", "", "cd" * 20)["result"] == "reject"
    api_client.force_login(pilot)
    me = api_client.call("get", "/api/p/mumble/me").json()
    assert me["account"]["certificate_remembered"]
    me = api_client.call("delete", "/api/p/mumble/account/certificate").json()
    assert not me["account"]["certificate_remembered"]
    assert login(client, authenticator, "Pilot_One", "", cert)["result"] == "reject"
    # Switched off under Setup: nothing is remembered any more.
    login(client, authenticator, "Pilot_One", password, cert)
    s = MumbleSettings.load()
    s.allow_cert_auth = False
    s.save()
    assert login(client, authenticator, "Pilot_One", "", cert)["result"] == "reject"


def test_repeated_failures_lock_passwords_but_not_the_certificate(setup, api_client, client, authenticator):
    """Ten wrong passwords lock password logins for the name a while (no guessing); a remembered certificate still
    gets in, so whoever guesses can't lock out a member who has one."""
    pilot, _ = setup
    password = create(api_client, pilot)["password"]
    cert = "ab" * 20
    assert login(client, authenticator, "Pilot_One", password, cert)["result"] == "ok"  # remembers the certificate
    for _ in range(services.FAILS_LIMIT):
        assert login(client, authenticator, "Pilot_One", "wrong") == {"result": "reject"}
    refused = login(client, authenticator, "Pilot_One", password)
    assert refused["result"] == "reject" and refused["reason"] == services.LOCKED_REASON_CERT
    assert login(client, authenticator, "Pilot_One", "", cert)["result"] == "ok"
    assert login(client, authenticator, "Pilot_One", "wrong", cert)["result"] == "ok"  # the certificate is enough
    assert login(client, authenticator, "Pilot_One", "", "cd" * 20)["reason"] == services.LOCKED_REASON_CERT
    # Without a remembered certificate the refusal doesn't offer one.
    MumbleUser.objects.filter(user=pilot).update(cert_hash="")
    assert login(client, authenticator, "Pilot_One", password)["reason"] == services.LOCKED_REASON
    cache.clear()
    assert login(client, authenticator, "Pilot_One", password)["result"] == "ok"


def test_authenticator_needs_the_scope_and_the_api_switched_on(setup, client, db):
    _, secret = ApiKey.issue(name="Other bot", scopes=["directory:read"])
    resp = client.post("/api/v1/p/mumble/authenticate", {"name": "x"}, content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {secret}")
    assert resp.status_code == 403
    _, secret = ApiKey.issue(name="Mumble", scopes=["p.mumble:auth"])
    resp = client.post("/api/v1/p/mumble/authenticate", {"name": "x"}, content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {secret}")
    assert resp.status_code == 403 and "switched off" in resp.json()["detail"]
    assert client.post("/api/v1/p/mumble/authenticate", {"name": "x"}, content_type="application/json").status_code == 401


def test_new_password_and_deleting_the_account(setup, api_client, client, authenticator):
    pilot, _ = setup
    old = create(api_client, pilot)["password"]
    body = api_client.call("post", "/api/p/mumble/account/password", {"password": ""}).json()
    new = body["password"]
    assert new != old and login(client, authenticator, "Pilot_One", old)["result"] == "reject"
    assert login(client, authenticator, "Pilot_One", new)["result"] == "ok"
    me = api_client.call("delete", "/api/p/mumble/account").json()
    assert me["account"] is None and not MumbleUser.objects.exists()
    assert login(client, authenticator, "Pilot_One", new) == {"result": "fallthrough"}


# --- temporary access -------------------------------------------------------------------------------------------------


@pytest.fixture
def host(setup, corp):
    """Someone allowed to hand out temporary links."""
    fc = make_user(90000010, "Fleet Commander", corporation=corp)
    fc.user_permissions.add(Permission.objects.get(codename="create_temp_links"))
    return fc


def make_link(api_client, who, **body):
    api_client.force_login(who)
    resp = api_client.call("post", "/api/p/mumble/temp", {"label": "Diplo meeting", "hours": 4, "max_uses": 0, **body})
    return resp


def test_temp_link_lets_a_guest_in_until_it_expires(host, api_client, client, authenticator, settings):
    settings.SITE_URL = "https://auth.example.com"
    resp = make_link(api_client, host)
    assert resp.status_code == 200, resp.content
    link = resp.json()
    assert link["status"] == "active" and link["groups"] == ["temp"] and link["url"].startswith("https://auth.example.com/public/p/mumble/temp/")
    token = link["url"].rsplit("/", 1)[1]

    # The page a visitor sees, without signing in.
    page = client.get(f"/api/public/p/mumble/temp/{token}").json()
    assert page == {"label": "Diplo meeting", "server": "Test comms", "host": "voice.example.com", "port": 64738,
                    "expires_at": link["expires_at"], "status": "active", "invited_by": "Fleet Commander"}
    assert client.get("/api/public/p/mumble/temp/nope").status_code == 404

    resp = client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Jane Doe"}, content_type="application/json")
    assert resp.status_code == 200, resp.content
    guest = resp.json()
    assert guest["username"] == "Jane_Doe" and guest["display_name"] == "[TEMP] Jane Doe" and guest["groups"] == ["temp"]
    assert guest["url"] == f"mumble://Jane_Doe:{guest['password']}@voice.example.com:64738/?title=Test+comms&version=1.2.0"
    temp = TempUser.objects.get()
    assert temp.expires_at.isoformat() == link["expires_at"]

    answer = login(client, authenticator, "jane_doe", guest["password"])
    assert answer == {"result": "ok", "id": services.TEMP_ID_OFFSET + temp.pk, "name": "[TEMP] Jane Doe", "groups": ["temp"], "kind": "temp"}
    assert authenticator(client, "get", f"/users/{services.TEMP_ID_OFFSET + temp.pk}").json()["kind"] == "temp"
    assert login(client, authenticator, "Jane_Doe", "wrong")["result"] == "reject"

    # The link's owner sees who used it.
    api_client.force_login(host)
    mine = api_client.call("get", "/api/p/mumble/temp").json()
    assert mine["links"][0]["uses"] == 1 and mine["links"][0]["users"][0]["display_name"] == "[TEMP] Jane Doe" and mine["links"][0]["users"][0]["last_login_at"]

    # Time's up.
    TempUser.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    TempLink.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    assert login(client, authenticator, "Jane_Doe", guest["password"])["reason"] == "temporary access has ended"
    resp = client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Late Comer"}, content_type="application/json")
    assert resp.status_code == 410 and "expired" in resp.json()["detail"]


def test_temp_links_stop_when_their_maker_loses_the_permission(host, api_client, client, authenticator):
    link = make_link(api_client, host).json()
    token = link["url"].rsplit("/", 1)[1]
    guest = client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Jane Doe"}, content_type="application/json").json()
    assert login(client, authenticator, "Jane_Doe", guest["password"])["result"] == "ok"

    host.user_permissions.clear()
    assert client.get(f"/api/public/p/mumble/temp/{token}").json()["status"] == "creator_lost"
    assert login(client, authenticator, "Jane_Doe", guest["password"])["reason"] == "temporary access has ended"
    resp = client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Late Comer"}, content_type="application/json")
    assert resp.status_code == 410 and "any more" in resp.json()["detail"]
    # Given back: the link works again. Leaving the site (deactivated, or the account gone) stops it too.
    host.user_permissions.add(Permission.objects.get(codename="create_temp_links"))
    assert client.get(f"/api/public/p/mumble/temp/{token}").json()["status"] == "active"
    host.is_active = False
    host.save()
    assert login(client, authenticator, "Jane_Doe", guest["password"])["reason"] == "temporary access has ended"
    host.delete()
    assert TempLink.objects.get().status() == "creator_lost"


def test_temp_link_limits_and_revoking(host, api_client, client, authenticator):
    assert make_link(api_client, host, hours=100).status_code == 400  # over the 48-hour cap
    assert make_link(api_client, host, label="  ").status_code == 400
    assert make_link(api_client, host, groups=["directors"]).status_code == 403  # only managers pick other groups
    link = make_link(api_client, host, max_uses=1).json()
    token = link["url"].rsplit("/", 1)[1]
    first = client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Guest A"}, content_type="application/json").json()
    resp = client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Guest B"}, content_type="application/json")
    assert resp.status_code == 410 and "used up" in resp.json()["detail"]
    assert client.get(f"/api/public/p/mumble/temp/{token}").json()["status"] == "used_up"
    # A name the host already uses in Mumble can't be taken by a guest.
    assert login(client, authenticator, "Guest_A", first["password"])["result"] == "ok"

    api_client.force_login(host)
    out = api_client.call("delete", f"/api/p/mumble/temp/{link['id']}").json()
    assert out["status"] == "revoked"
    assert login(client, authenticator, "Guest_A", first["password"])["result"] == "reject"
    assert client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Guest C"}, content_type="application/json").status_code == 410


def test_cutting_off_one_guest(host, api_client, client, authenticator):
    link = make_link(api_client, host).json()
    token = link["url"].rsplit("/", 1)[1]
    a = client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Guest A"}, content_type="application/json").json()
    b = client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Guest B"}, content_type="application/json").json()
    api_client.force_login(host)
    temp_a = TempUser.objects.get(username="Guest_A")
    out = api_client.call("delete", f"/api/p/mumble/temp/users/{temp_a.pk}").json()
    assert [u["active"] for u in out["users"]] == [True, False]  # newest first
    assert login(client, authenticator, "Guest_A", a["password"])["result"] == "reject"
    assert login(client, authenticator, "Guest_B", b["password"])["result"] == "ok"


def test_guest_names_cant_take_a_members_login(setup, host, api_client, client):
    pilot, _ = setup
    create(api_client, pilot)
    link = make_link(api_client, host).json()
    token = link["url"].rsplit("/", 1)[1]
    for name in ("Pilot One", "pilot_one", "PILOT ONE"):
        resp = client.post(f"/api/public/p/mumble/temp/{token}", {"name": name}, content_type="application/json")
        assert resp.status_code == 400 and "belongs to someone" in resp.json()["detail"], name
    assert not TempUser.objects.exists()
    assert client.post(f"/api/public/p/mumble/temp/{token}", {"name": "!"}, content_type="application/json").status_code == 400


def test_visitors_are_rate_limited(host, api_client, client):
    from conduit_mumble import public_api

    link = make_link(api_client, host).json()
    token = link["url"].rsplit("/", 1)[1]
    for i in range(public_api.REDEEM_LIMIT):
        assert client.post(f"/api/public/p/mumble/temp/{token}", {"name": f"Guest {i}"}, content_type="application/json").status_code == 200
    assert client.post(f"/api/public/p/mumble/temp/{token}", {"name": "One more"}, content_type="application/json").status_code == 429


def test_temp_links_need_the_permission_and_the_switch(setup, host, api_client):
    pilot, _ = setup
    api_client.force_login(pilot)
    assert api_client.call("get", "/api/p/mumble/temp").status_code == 403
    assert not api_client.call("get", "/api/p/mumble/me").json()["can_temp"]
    s = MumbleSettings.load()
    s.temp_enabled = False
    s.save()
    assert make_link(api_client, host).status_code == 403
    api_client.force_login(host)
    assert not api_client.call("get", "/api/p/mumble/me").json()["can_temp"]


def test_links_are_private_unless_you_manage_mumble(host, api_client, corp):
    make_link(api_client, host)
    other = make_user(90000011, "Other FC", corporation=corp)
    other.user_permissions.add(Permission.objects.get(codename="create_temp_links"))
    api_client.force_login(other)
    assert api_client.call("get", "/api/p/mumble/temp").json()["links"] == []
    link_id = TempLink.objects.get().pk
    assert api_client.call("delete", f"/api/p/mumble/temp/{link_id}").status_code == 404
    other.user_permissions.add(Permission.objects.get(codename="manage_mumble"))
    api_client.force_login(other)
    out = api_client.call("get", "/api/p/mumble/temp").json()
    assert len(out["links"]) == 1 and out["can_manage"] and out["known_groups"] == ["capitals", "member", "temp"]
    assert make_link(api_client, other, groups=["capitals"]).json()["groups"] == ["capitals"]


def test_cleanup_forgets_old_guests(host, api_client, client):
    link = make_link(api_client, host).json()
    token = link["url"].rsplit("/", 1)[1]
    client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Guest A"}, content_type="application/json")
    assert services.cleanup() == {"temp_users": 0, "temp_links": 0}
    TempUser.objects.update(expires_at=timezone.now() - timedelta(days=8))
    assert services.cleanup()["temp_users"] == 1 and TempLink.objects.exists()
    TempLink.objects.update(expires_at=timezone.now() - timedelta(days=31))
    assert services.cleanup()["temp_links"] == 1 and not TempLink.objects.exists()


# --- admin ------------------------------------------------------------------------------------------------------------


@pytest.fixture
def manager(setup, corp):
    m = make_user(90000020, "Comms Director", corporation=corp)
    m.user_permissions.add(Permission.objects.get(codename="manage_mumble"))
    return m


def test_settings_and_mappings(manager, api_client, setup):
    pilot, caps = setup
    api_client.force_login(pilot)
    assert api_client.call("get", "/api/p/mumble/admin").status_code == 403
    api_client.force_login(manager)
    body = {"host": "mumble://Voice.Example.com/", "port": 64738, "server_name": "Comms", "username_format": "{character}",
            "display_format": "{corp_ticker} {character}", "allow_cert_auth": True, "temp_enabled": True, "temp_group": "Guests!",
            "temp_display_format": "(guest) {name}", "temp_max_hours": 12}
    resp = api_client.call("put", "/api/p/mumble/admin/settings", body)
    assert resp.status_code == 200, resp.content
    st = resp.json()["settings"]
    assert st["host"] == "voice.example.com" and st["temp_group"] == "guests" and st["temp_max_hours"] == 12
    assert api_client.call("put", "/api/p/mumble/admin/settings", {**body, "display_format": "{nope}"}).status_code == 400
    assert api_client.call("put", "/api/p/mumble/admin/settings", {**body, "host": "voice example"}).status_code == 400
    assert api_client.call("put", "/api/p/mumble/admin/settings", {**body, "port": 70000}).status_code == 400

    resp = api_client.call("put", "/api/p/mumble/admin/mappings", {"mappings": [
        {"kind": "group", "target_id": caps.pk, "mumble_group": "Capital Pilots"},
        {"kind": "state", "target_id": pilot.state_id, "mumble_group": "member"},
        {"kind": "state", "target_id": pilot.state_id, "mumble_group": "member"},  # a repeat is folded
    ]})
    assert resp.status_code == 200, resp.content
    assert [(m["kind"], m["mumble_group"]) for m in resp.json()["mappings"]] == [("group", "capitalpilots"), ("state", "member")]
    assert resp.json()["known_groups"] == ["capitalpilots", "guests", "member"]
    assert api_client.call("put", "/api/p/mumble/admin/mappings", {"mappings": [{"kind": "group", "target_id": 999, "mumble_group": "x"}]}).status_code == 400


def test_manager_lists_accounts_resets_passwords_and_deletes(manager, setup, api_client, client, authenticator):
    pilot, _ = setup
    create(api_client, pilot)
    api_client.force_login(manager)
    rows = api_client.call("get", "/api/p/mumble/admin/members").json()
    assert len(rows) == 1 and rows[0]["user"]["name"] == "Pilot One" and rows[0]["groups_due"] == ["member"] and rows[0]["has_access"]
    assert rows[0]["characters"][0]["name"] == "Pilot One" and rows[0]["characters"][0]["main"]
    reset = api_client.call("post", f"/api/p/mumble/admin/members/{pilot.pk}/password").json()
    assert reset["username"] == "Pilot_One" and login(client, authenticator, "Pilot_One", reset["password"])["result"] == "ok"
    assert Notification.objects.filter(user=pilot, category="p.mumble", title__contains="reset").exists()
    assert api_client.call("delete", f"/api/p/mumble/admin/members/{pilot.pk}").status_code == 200
    assert not MumbleUser.objects.exists() and Notification.objects.filter(user=pilot, title__contains="deleted").exists()
    assert api_client.call("delete", f"/api/p/mumble/admin/members/{pilot.pk}").status_code == 404


def test_authenticator_files_come_with_the_site_filled_in(manager, api_client, settings):
    settings.SITE_URL = "https://auth.example.org"
    api_client.force_login(manager)
    resp = api_client.get("/api/p/mumble/admin/authenticator/authenticator.ini")
    assert resp.status_code == 200 and resp["Content-Disposition"].endswith('"authenticator.ini"')
    assert "url = https://auth.example.org" in resp.content.decode() and "p.mumble:auth" in resp.content.decode()
    script = api_client.get("/api/p/mumble/admin/authenticator/conduit_mumble_authenticator.py")
    assert script.status_code == 200 and b"ServerUpdatingAuthenticator" in script.content
    assert api_client.get("/api/p/mumble/admin/authenticator/conduit-mumble-authenticator.service").status_code == 200
    assert api_client.get("/api/p/mumble/admin/authenticator/etc_passwd").status_code == 404


def test_admin_overview_counts(manager, host, setup, api_client, client):
    pilot, _ = setup
    create(api_client, pilot)
    link = make_link(api_client, host).json()
    token = link["url"].rsplit("/", 1)[1]
    client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Guest A"}, content_type="application/json")
    api_client.force_login(manager)
    out = api_client.call("get", "/api/p/mumble/admin").json()
    assert out["stats"] == {"accounts": 1, "temp_active": 1, "temp_links": 1} and out["scope"] == "p.mumble:auth"
    assert len(api_client.call("get", "/api/p/mumble/admin/temp").json()) == 1


# --- the site account changes -----------------------------------------------------------------------------------------


def test_merged_accounts_keep_one_mumble_login(setup, corp, api_client, django_capture_on_commit_callbacks):
    from conduit.accounts.services import move_characters

    pilot, _ = setup
    second = make_user(90000002, "Pilot Alt", corporation=corp)
    second.user_permissions.add(Permission.objects.get(codename="access_mumble"))
    create(api_client, second)
    admin = make_user(90000099, "Admin")
    admin.is_superuser = True
    admin.save()
    with django_capture_on_commit_callbacks(execute=True):
        move_characters(admin, second, pilot, [90000002])
    assert MumbleUser.objects.get(user=pilot).username == "Pilot_Alt"
    # Both had one: the main keeps its own and the old account's is deleted.
    third = make_user(90000003, "Pilot Alt Two", corporation=corp)
    third.user_permissions.add(Permission.objects.get(codename="access_mumble"))
    create(api_client, third)
    with django_capture_on_commit_callbacks(execute=True):
        move_characters(admin, third, pilot, [90000003])
    assert list(MumbleUser.objects.values_list("username", flat=True)) == ["Pilot_Alt"]


def test_new_member_states_may_use_mumble(setup, db, django_capture_on_commit_callbacks):
    from conduit.access.models import State

    with django_capture_on_commit_callbacks(execute=True):
        st = State.objects.create(name="Blues", priority=5)
        guests = State.objects.create(name="Everyone", priority=-5, public=True)
    assert st.permissions.filter(codename="access_mumble").exists()
    assert not guests.permissions.filter(codename="access_mumble").exists()


# --- regressions --------------------------------------------------------------------------------------------------------


def test_failed_logins_are_counted_per_account_not_per_spelling(setup, api_client, client, authenticator):
    """The lockout follows the account the database found, so another spelling of the name (case, or accents on
    databases that ignore them) doesn't start a fresh count."""
    pilot, _ = setup
    password = create(api_client, pilot)["password"]
    acct = MumbleUser.objects.get(user=pilot)
    for name in ("Pilot_One", "pilot_one", "PILOT_ONE"):
        assert login(client, authenticator, name, "wrong") == {"result": "reject"}
    assert cache.get(services._fails_key(acct)) == 3
    assert not [k for k in getattr(cache, "_cache", {}) if "mumble:fails:pilot" in k]
    cache.set(services._fails_key(acct), services.FAILS_LIMIT, 60)
    assert login(client, authenticator, "pIlOt_OnE", password)["reason"] == services.LOCKED_REASON


def test_a_new_password_forgets_the_remembered_certificate(setup, manager, api_client, client, authenticator):
    pilot, _ = setup
    password = create(api_client, pilot)["password"]
    cert = "ab" * 20
    assert login(client, authenticator, "Pilot_One", password, cert)["result"] == "ok"
    assert login(client, authenticator, "Pilot_One", "", cert)["result"] == "ok"
    api_client.force_login(pilot)
    new = api_client.call("post", "/api/p/mumble/account/password", {"password": ""}).json()
    assert not new["account"]["certificate_remembered"]
    assert login(client, authenticator, "Pilot_One", "", cert)["result"] == "reject"
    # A manager's reset does the same.
    assert login(client, authenticator, "Pilot_One", new["password"], cert)["result"] == "ok"
    api_client.force_login(manager)
    assert api_client.call("post", f"/api/p/mumble/admin/members/{pilot.pk}/password").status_code == 200
    assert MumbleUser.objects.get(user=pilot).cert_hash == ""


def test_site_says_who_has_to_leave_the_server(setup, host, api_client, client, authenticator):
    """What the authenticator asks every few seconds: members who lost access and guests whose access ended go;
    ids the site has no account for are only reported, never ended."""
    pilot, _ = setup
    create(api_client, pilot)
    link = make_link(api_client, host).json()
    token = link["url"].rsplit("/", 1)[1]
    client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Jane Doe"}, content_type="application/json")
    client.post(f"/api/public/p/mumble/temp/{token}", {"name": "John Roe"}, content_type="application/json")
    jane, john = (services.TEMP_ID_OFFSET + TempUser.objects.get(username=n).pk for n in ("Jane_Doe", "John_Roe"))

    def check(ids):
        resp = authenticator(client, "post", "/sessions/check", {"ids": ids, "version": "1.1.0"})
        assert resp.status_code == 200, resp.content
        return resp.json()

    everyone = [0, -1, pilot.pk, 424242, jane, john]
    assert check(everyone) == {"end": [], "unknown": [424242]}
    assert MumbleSettings.load().authenticator_version == "1.1.0"
    # The bulk check agrees with has_access for every way the permission can be held.
    assert services._users_with_access([pilot, host]) == {u.pk for u in (pilot, host) if services.has_access(u)} == {pilot.pk}

    # One guest is cut off, the member loses the permission.
    api_client.force_login(host)
    temp_id = john - services.TEMP_ID_OFFSET
    assert api_client.call("delete", f"/api/p/mumble/temp/users/{temp_id}").status_code == 200
    pilot.user_permissions.clear()
    answer = check(everyone)
    assert [row["id"] for row in answer["end"]] == [pilot.pk, john] and all(row["reason"] for row in answer["end"])
    # The link is withdrawn: the other guest goes too. A guest login that no longer exists counts as ended.
    assert api_client.call("delete", f"/api/p/mumble/temp/{link['id']}").status_code == 200
    assert [row["id"] for row in check([jane, services.TEMP_ID_OFFSET + 999])["end"]] == [jane, services.TEMP_ID_OFFSET + 999]
    # A switched-off account, and the permission through a group.
    group = Group.objects.create(name="Voice")
    group.permissions.add(Permission.objects.get(codename="access_mumble"))
    pilot.groups.add(group)
    assert check([pilot.pk])["end"] == []
    pilot.is_active = False
    pilot.save()
    assert [row["id"] for row in check([pilot.pk])["end"]] == [pilot.pk]
    assert client.post("/api/v1/p/mumble/sessions/check", {"ids": [1]}, content_type="application/json").status_code == 401


def _authenticator_script():
    import importlib.util
    from pathlib import Path

    path = Path(services.__file__).parent / "authenticator" / "conduit_mumble_authenticator.py"
    spec = importlib.util.spec_from_file_location("conduit_mumble_authenticator_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_authenticator_decides_whom_to_disconnect():
    """The authenticator's side, without a Mumble server: who of the listed sessions goes for a given answer."""
    script = _authenticator_script()
    users = [(1, 7), (2, 8), (3, -1), (4, 0), (5, 9), (6, 7)]
    assert script.checked_ids(users) == {7, 8, 9}
    answer = {"end": [{"id": 7, "reason": "no access"}], "unknown": [8, 9]}
    # 8 was let in by this authenticator (its account was deleted since); 9 is one of the server's own users.
    assert script.sessions_to_kick(users, answer, {8}) == [(1, "no access"), (2, "Your Mumble account no longer exists"), (6, "no access")]
    assert script.sessions_to_kick(users, None, {7, 8}) == []  # the site couldn't be asked: nobody goes
    assert script.sessions_to_kick(users, {"end": [], "unknown": []}, {7}) == []

    class User:
        def __init__(self, session, userid):
            self.session, self.userid = session, userid

    class Server:
        kicked = []

        def getUsers(self):
            return {s: User(s, u) for s, u in users}

        def kickUser(self, session, reason):
            if session == 6:
                raise RuntimeError("left already")
            self.kicked.append((session, reason))

    class Site:
        asked = None

        def check_sessions(self, ids):
            Site.asked = set(ids)
            return answer

    assert script.end_sessions(Server(), Site(), {8}) == 2
    assert Site.asked == {7, 8, 9} and Server.kicked == [(1, "no access"), (2, "Your Mumble account no longer exists")]


def test_authenticator_attaches_again_on_every_check():
    """A Mumble server restarted between two checks has forgotten its authenticator: it's told again each time, with
    the same object."""
    script = _authenticator_script()

    class Server:
        told = []

        def id(self):
            return 1

        def setAuthenticator(self, prx):
            self.told.append(prx)

    class Adapter:
        added = 0

        def addWithUUID(self, servant):
            Adapter.added += 1
            return f"proxy-{Adapter.added}"

    class Murmur:
        class ServerUpdatingAuthenticatorPrx:
            @staticmethod
            def uncheckedCast(obj):
                return obj

    attached, server = {}, Server()
    for _ in range(3):
        script.attach(Murmur, Adapter(), server, lambda s: object(), attached)
    assert Server.told == ["proxy-1"] * 3 and Adapter.added == 1 and attached == {1: "proxy-1"}


def test_temp_link_numbers_must_make_sense(host, api_client):
    # JSON lets NaN through as a number; it used to reach timedelta and fail with a server error.
    for hours in (float("nan"), float("inf")):
        with pytest.raises(services.MumbleError):
            services.create_temp_link(host, "x", hours)
    assert make_link(api_client, host, max_uses=10**12).status_code == 400


# --- groups taken away while connected ---------------------------------------------------------------------------


def test_losing_a_mumble_group_while_connected_ends_the_session(setup, api_client, client, authenticator, corp):
    """Mumble keeps the groups a session got at login until it ends: someone removed from a group mapped to one has to
    connect again, or they would keep its channels and rights. Gaining a group disconnects nobody."""
    from conduit.access.groups import remove_member

    pilot, caps = setup
    other = make_user(90000002, "Pilot Two", corporation=corp)
    other.user_permissions.add(Permission.objects.get(codename="access_mumble"))
    add_member(pilot, caps, "admin")
    password = create(api_client, pilot)["password"]
    other_password = create(api_client, other)["password"]
    assert login(client, authenticator, "Pilot_One", password)["groups"] == ["capitals", "member"]
    assert login(client, authenticator, "Pilot_Two", other_password)["groups"] == ["member"]

    def check(ids):
        return authenticator(client, "post", "/sessions/check", {"ids": ids, "version": "1.1.0"}).json()

    assert check([pilot.pk, other.pk]) == {"end": [], "unknown": []}
    add_member(other, caps, "admin")  # comes with their next login
    assert check([pilot.pk, other.pk]) == {"end": [], "unknown": []}
    remove_member(pilot, caps, "admin")
    answer = check([pilot.pk, other.pk])
    assert [row["id"] for row in answer["end"]] == [pilot.pk] and "connect again" in answer["end"][0]["reason"]
    # Connecting again gives the groups they have now, and they may stay.
    assert login(client, authenticator, "Pilot_One", password)["groups"] == ["member"]
    assert check([pilot.pk, other.pk]) == {"end": [], "unknown": []}
    # A mapping taken away counts too.
    GroupMapping.objects.filter(state=pilot.state).delete()
    assert [row["id"] for row in check([pilot.pk, other.pk])["end"]] == [pilot.pk, other.pk]


# --- names kept for the Mumble server ------------------------------------------------------------------------------


def test_names_kept_for_the_mumble_server(setup, host, manager, api_client, client, authenticator):
    """SuperUser and the names an admin keeps for the server's own registered users can't be taken by a guest or a new
    account, and logins with them always go to the Mumble server."""
    api_client.force_login(manager)
    st = api_client.call("get", "/api/p/mumble/admin").json()["settings"]
    body = {k: st[k] for k in ("host", "port", "server_name", "username_format", "display_format", "allow_cert_auth", "temp_enabled",
                               "temp_group", "temp_display_format", "temp_max_hours")}
    resp = api_client.call("put", "/api/p/mumble/admin/settings", {**body, "reserved_names": [" ServerAdmin ", "serveradmin", "Old Boss"]})
    assert resp.status_code == 200, resp.content
    assert resp.json()["settings"]["reserved_names"] == ["ServerAdmin", "Old Boss"]
    # A page that doesn't send them (an older one) keeps them.
    assert api_client.call("put", "/api/p/mumble/admin/settings", body).json()["settings"]["reserved_names"] == ["ServerAdmin", "Old Boss"]
    assert api_client.call("put", "/api/p/mumble/admin/settings", {**body, "reserved_names": ["x" * 61]}).status_code == 400

    link = make_link(api_client, host).json()
    token = link["url"].rsplit("/", 1)[1]
    for name in ("ServerAdmin", "SERVERADMIN", "SuperUser", "superuser", "Old Boss", "old_boss"):
        cache.clear()  # the public page is rate limited
        resp = client.post(f"/api/public/p/mumble/temp/{token}", {"name": name}, content_type="application/json")
        assert resp.status_code == 400 and "belongs to someone" in resp.json()["detail"], name
    assert not TempUser.objects.exists()
    for name in ("ServerAdmin", "superuser", "SuperUser"):
        assert login(client, authenticator, name, "murmur-pw") == {"result": "fallthrough"}
        assert authenticator(client, "get", f"/users/by-name?name={name}").status_code == 404
    # New accounts never get one: they get the next free name.
    assert services.unique_username("ServerAdmin") == "ServerAdmin_2"
    assert services.unique_username("superuser") == "superuser_2"


def test_a_name_reserved_later_goes_back_to_the_mumble_server(setup, host, api_client, client, authenticator):
    """A guest who got a name before the admin kept it for the server no longer gets in with it: the server decides."""
    link = make_link(api_client, host).json()
    token = link["url"].rsplit("/", 1)[1]
    guest = client.post(f"/api/public/p/mumble/temp/{token}", {"name": "ServerAdmin"}, content_type="application/json").json()
    assert login(client, authenticator, "ServerAdmin", guest["password"])["result"] == "ok"
    MumbleSettings.objects.update(reserved_names=["ServerAdmin"])
    assert login(client, authenticator, "serveradmin", guest["password"]) == {"result": "fallthrough"}
    for _ in range(12):
        login(client, authenticator, "ServerAdmin", "wrong")  # nothing here to lock either
    assert login(client, authenticator, "ServerAdmin", "murmur-pw") == {"result": "fallthrough"}


# --- name formats ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("field,fmt", [("display_format", "{character:>100000000}"), ("username_format", "{character!r}"),
                                       ("display_format", "{character.__class__}"), ("temp_display_format", "{name:{name}}"),
                                       ("temp_display_format", "{name[0]}"), ("display_format", "{}")])
def test_name_formats_take_plain_placeholders_only(manager, api_client, field, fmt):
    """Field widths and the like would build huge strings at every login."""
    api_client.force_login(manager)
    body = {"host": "voice.example.com", "port": 64738, "username_format": "{character}", "display_format": "[{corp_ticker}] {character}",
            "temp_display_format": "[TEMP] {name}", "temp_group": "temp", "temp_max_hours": 48}
    resp = api_client.call("put", "/api/p/mumble/admin/settings", {**body, field: fmt})
    assert resp.status_code == 400, fmt
    assert MumbleSettings.load().display_format == "[{corp_ticker}] {character}"


def test_a_stored_format_with_a_width_falls_back_to_the_name(setup):
    pilot, _ = setup
    MumbleSettings.objects.update(display_format="{character:>100000000}")
    assert services.display_name_for(pilot) == "Pilot One"
    MumbleSettings.objects.update(display_format="[{corp_ticker}] {character}")
    assert services.display_name_for(pilot) == "[TCORP] Pilot One"


def test_a_name_seen_logging_in_on_the_mumble_server_cant_be_taken(setup, host, api_client, client, authenticator):
    """Without the admin listing them: a name that went to the Mumble server's own users is remembered for a while."""
    assert login(client, authenticator, "ServerAdmin", "murmur-pw") == {"result": "fallthrough"}
    link = make_link(api_client, host).json()
    token = link["url"].rsplit("/", 1)[1]
    resp = client.post(f"/api/public/p/mumble/temp/{token}", {"name": "serveradmin"}, content_type="application/json")
    assert resp.status_code == 400 and "belongs to someone" in resp.json()["detail"]
    assert login(client, authenticator, "ServerAdmin", "murmur-pw") == {"result": "fallthrough"}
    assert client.post(f"/api/public/p/mumble/temp/{token}", {"name": "Jane Doe"}, content_type="application/json").status_code == 200
