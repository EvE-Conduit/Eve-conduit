"""Extra Discord servers (such as a SIG server): joining from the Discord page, roles following the allowed groups,
removing people who lose access (never anyone who was there before), unlinking, and the main server staying as it
was. Discord itself is faked, with a second server next to the main one."""

import json
import re

import httpx
import pytest
from django.contrib.auth.models import Group, Permission
from django.db import IntegrityError, connection

from conduit.access.groups import add_member, remove_member
from conduit_discord import discord_api, servers, services
from conduit_discord.models import DiscordAccount, DiscordSettings, ExtraServer, RoleMapping, ServerMembership
from tests.conftest import make_user

from test_discord import BOT, GUILD, ME, R_CAPS, R_HAND, FakeDiscord, link, setup  # noqa: F401

SIG = "110000000000000001"
R_SIG, R_SIG_HAND, R_SIG_BOT, R_SIG_HIGH = "410000000000000001", "410000000000000002", "410000000000000003", "410000000000000004"
OTHER = "300000000000000099"
BASE = "/api/p/discord"


class TwoServers(FakeDiscord):
    """The main server of the base class, plus a SIG server with its own members and roles."""

    def __init__(self):
        super().__init__()
        self.sig_members: dict[str, dict] = {BOT: {"roles": [R_SIG_BOT], "nick": None}}
        self.sig_roles = [
            {"id": SIG, "name": "@everyone", "position": 0, "permissions": "0", "color": 0},
            {"id": R_SIG, "name": "sig-member", "position": 1, "permissions": "0", "color": 0},
            {"id": R_SIG_HAND, "name": "Given by hand", "position": 2, "permissions": "0", "color": 0},
            {"id": R_SIG_BOT, "name": "Conduit", "position": 5, "permissions": str(discord_api.BOT_PERMISSIONS), "color": 0, "managed": True},
            {"id": R_SIG_HIGH, "name": "SIG lead", "position": 9, "permissions": "0", "color": 0},
        ]
        #: Who signs in with Discord (the user token's owner).
        self.oauth_user = ME

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path, method = request.url.path.removeprefix("/api/v10"), request.method
        if path == "/users/@me" and request.headers.get("authorization") == "Bearer user-token":
            self.calls.append((method, path))
            return httpx.Response(200, json={"id": self.oauth_user, "username": "pilot", "global_name": "Pilot", "avatar": None})
        if not path.startswith(f"/guilds/{SIG}"):
            return super().__call__(request)
        self.calls.append((method, path))
        if self.rate_limit_next:
            self.rate_limit_next = False
            return httpx.Response(429, json={"retry_after": 0.01})
        assert request.headers.get("authorization") == "Bot bot-token"
        if path == f"/guilds/{SIG}":
            return httpx.Response(200, json={"id": SIG, "name": "Black Ops SIG", "icon": None})
        if path == f"/guilds/{SIG}/roles":
            return httpx.Response(200, json=self.sig_roles)
        m = re.fullmatch(rf"/guilds/{SIG}/members/(\d+)", path)
        if m:
            uid, body = m.group(1), json.loads(request.content) if request.content else {}
            if method == "GET":
                return httpx.Response(200, json=self.sig_members[uid]) if uid in self.sig_members else httpx.Response(404, json={"message": "Unknown Member", "code": 10007})
            if method == "PUT":
                if uid in self.sig_members:
                    return httpx.Response(204)
                assert body["access_token"] == "user-token"
                self.sig_members[uid] = {"roles": body.get("roles", []), "nick": body.get("nick")}
                return httpx.Response(201, json=self.sig_members[uid])
            if method == "PATCH":
                self.sig_members[uid].update(body)
                return httpx.Response(200, json=self.sig_members[uid])
            if method == "DELETE":
                self.sig_members.pop(uid, None)
                return httpx.Response(204)
        return httpx.Response(404, json={"message": "Unknown route"})


@pytest.fixture
def discord(monkeypatch):
    fake = TwoServers()
    monkeypatch.setattr(discord_api, "_client", lambda: httpx.Client(transport=httpx.MockTransport(fake)))
    return fake


@pytest.fixture
def sig(setup):
    """The pilot from ``setup``, a Vetted group that may join the SIG server, and the server with Vetted → sig-member."""
    pilot, caps = setup
    vetted = Group.objects.create(name="Black Ops Vetted")
    server = ExtraServer.objects.create(guild_id=SIG, name="Black Ops SIG", nickname_format="{character}")
    server.allowed_groups.add(vetted)
    RoleMapping.objects.create(group=vetted, server=server, role_id=R_SIG, role_name="sig-member")
    return pilot, vetted, server


def join(api_client, pilot, server):
    api_client.force_login(pilot)
    resp = api_client.call("post", f"{BASE}/servers/{server.pk}/join")
    if resp.status_code != 200:
        return resp
    url = resp.json()["url"]
    assert "scope=identify+guilds.join" in url
    state = re.search(r"state=([^&]+)", url).group(1)
    from urllib.parse import unquote

    return api_client.call("post", f"{BASE}/link/finish", {"code": "good-code", "state": unquote(state)})


def fresh(user):
    return type(user).objects.get(pk=user.pk)  # drops the permission cache


# --- the migration -----------------------------------------------------------------------------------------------


@pytest.mark.django_db(transaction=True)
def test_the_migration_keeps_existing_mappings_on_the_main_server():
    from django.db.migrations.executor import MigrationExecutor

    before, after = [("discord", "0006_guest_stays")], [("discord", "0007_extra_servers")]
    executor = MigrationExecutor(connection)
    executor.migrate(before)
    old = executor.loader.project_state(before).apps
    group = old.get_model("auth", "Group").objects.create(name="Capitals")
    old.get_model("discord", "RoleMapping").objects.create(group_id=group.pk, role_id=R_CAPS, role_name="Capitals")

    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(after)
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())

    mapping = RoleMapping.objects.get()
    assert mapping.server_id is None and mapping.group_id == group.pk and list(RoleMapping.objects.main()) == [mapping]
    # The main server still allows a role only once per group...
    with pytest.raises(IntegrityError):
        RoleMapping.objects.create(group_id=group.pk, role_id=R_CAPS)
    # ...and an extra server may map the same group and role id for itself, once.
    server = ExtraServer.objects.create(guild_id=SIG)
    RoleMapping.objects.create(group_id=group.pk, role_id=R_CAPS, server=server)
    with pytest.raises(IntegrityError):
        RoleMapping.objects.create(group_id=group.pk, role_id=R_CAPS, server=server)


# --- joining -------------------------------------------------------------------------------------------------------


def test_members_of_an_allowed_group_join_with_roles_and_nickname(sig, discord, api_client):
    pilot, vetted, server = sig
    assert link(api_client, pilot).status_code == 200
    # Not in the group: the server isn't offered at all.
    assert "servers" not in api_client.call("get", f"{BASE}/me").json()
    add_member(pilot, vetted, "admin")
    offered = api_client.call("get", f"{BASE}/me").json()["servers"]
    assert [(s["name"], s["may_join"], s["membership"]) for s in offered] == [("Black Ops SIG", True, None)]

    resp = join(api_client, pilot, server)
    assert resp.status_code == 200, resp.content
    assert resp.json()["joined_server"] == "Black Ops SIG"
    assert discord.sig_members[ME] == {"roles": [R_SIG], "nick": "Pilot One"}
    m = ServerMembership.objects.get()
    assert m.server == server and not m.was_on_server and m.roles == [R_SIG]
    # The token was used once and not kept anywhere.
    assert "user-token" not in json.dumps(list(ServerMembership.objects.values()), default=str)
    assert "user-token" not in json.dumps(list(DiscordAccount.objects.values()), default=str)
    assert api_client.call("get", f"{BASE}/me").json()["servers"][0]["membership"]["roles"] == ["sig-member"]


def test_joining_needs_a_linked_account_first(sig, api_client):
    pilot, vetted, server = sig
    add_member(pilot, vetted, "admin")
    resp = join(api_client, pilot, server)
    assert resp.status_code == 400 and "Link your Discord account first" in resp.json()["detail"]


def test_joining_refuses_someone_not_in_an_allowed_group(sig, discord, api_client):
    pilot, vetted, server = sig
    link(api_client, pilot)
    resp = join(api_client, pilot, server)
    assert resp.status_code == 403 and ME not in discord.sig_members
    # Left the group between pressing Join and coming back from Discord: refused too.
    add_member(pilot, vetted, "admin")
    url = api_client.call("post", f"{BASE}/servers/{server.pk}/join").json()["url"]
    remove_member(pilot, vetted, "admin")
    from urllib.parse import unquote

    state = unquote(re.search(r"state=([^&]+)", url).group(1))
    resp = api_client.call("post", f"{BASE}/link/finish", {"code": "good-code", "state": state})
    assert resp.status_code == 403 and ME not in discord.sig_members and not ServerMembership.objects.exists()


def test_joining_refuses_another_discord_account(sig, discord, api_client):
    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    discord.oauth_user = OTHER  # signed in to Discord as somebody else this time
    resp = join(api_client, pilot, server)
    assert resp.status_code == 409 and "another account" in resp.json()["detail"]
    assert OTHER not in discord.sig_members and ME not in discord.sig_members and not ServerMembership.objects.exists()


def test_a_forged_or_replayed_join_state_is_refused(sig, discord, api_client):
    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    api_client.call("post", f"{BASE}/servers/{server.pk}/join")
    resp = api_client.call("post", f"{BASE}/link/finish", {"code": "good-code", "state": "srv-forged"})
    assert resp.status_code == 400 and "expired" in resp.json()["detail"]
    assert ME not in discord.sig_members


# --- losing access -------------------------------------------------------------------------------------------------


def test_losing_the_group_takes_the_roles_away(sig, discord, api_client, django_capture_on_commit_callbacks):
    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    discord.sig_members[ME]["roles"].append(R_SIG_HAND)
    with django_capture_on_commit_callbacks(execute=True):
        remove_member(pilot, vetted, "admin")
    assert discord.sig_members[ME]["roles"] == [R_SIG_HAND]  # on the server still, hand-given role kept
    assert ServerMembership.objects.get().roles == []
    # Back in the group: the role comes back without joining again.
    with django_capture_on_commit_callbacks(execute=True):
        add_member(pilot, vetted, "admin")
    assert sorted(discord.sig_members[ME]["roles"]) == sorted([R_SIG, R_SIG_HAND])


def test_losing_the_group_kicks_when_the_server_is_set_to(sig, discord, api_client, django_capture_on_commit_callbacks):
    pilot, vetted, server = sig
    server.kick_without_access = True
    server.save()
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    with django_capture_on_commit_callbacks(execute=True):
        remove_member(pilot, vetted, "admin")
    assert ME not in discord.sig_members and not ServerMembership.objects.exists()
    assert ME in discord.members and DiscordAccount.objects.filter(user=pilot).exists()  # the main server is untouched


def test_losing_discord_access_takes_the_roles_away(sig, discord, api_client):
    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    pilot.user_permissions.clear()
    pilot.state.permissions.clear()
    services.sync_user(fresh(pilot))
    assert discord.sig_members[ME]["roles"] == []


def test_someone_who_was_there_before_is_never_kicked(sig, discord, api_client, django_capture_on_commit_callbacks):
    pilot, vetted, server = sig
    server.kick_without_access = True
    server.save()
    discord.sig_members[ME] = {"roles": [R_SIG_HAND], "nick": "Old name"}
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    assert join(api_client, pilot, server).status_code == 200
    assert ServerMembership.objects.get().was_on_server
    assert sorted(discord.sig_members[ME]["roles"]) == sorted([R_SIG, R_SIG_HAND])
    with django_capture_on_commit_callbacks(execute=True):
        remove_member(pilot, vetted, "admin")
    assert discord.sig_members[ME]["roles"] == [R_SIG_HAND]
    # Unlinking doesn't kick them either, even when an administrator asks for a kick.
    admin = make_user(90000071, "Admin")
    admin.is_superuser = True
    admin.save()
    api_client.force_login(admin)
    assert api_client.call("delete", f"{BASE}/admin/members/{pilot.pk}?kick=true").status_code == 200
    assert discord.sig_members[ME]["roles"] == [R_SIG_HAND]


def test_people_who_didnt_join_from_here_are_never_touched(sig, discord, api_client):
    pilot, vetted, server = sig
    server.kick_without_access = True
    server.save()
    discord.sig_members[OTHER] = {"roles": [R_SIG], "nick": "Someone"}
    link(api_client, pilot)
    services.sync_all()
    assert discord.sig_members[OTHER] == {"roles": [R_SIG], "nick": "Someone"}
    assert not any(OTHER in path for _, path in discord.calls)


def test_the_six_hourly_sync_covers_extra_servers(sig, discord, api_client):
    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    pilot.groups.remove(vetted)  # missed by the listeners
    assert services.sync_all() == {"synced": 1, "failed": 0}
    assert discord.sig_members[ME]["roles"] == []
    assert ExtraServer.objects.get().last_full_sync is not None


def test_a_paused_server_is_left_alone(sig, discord, api_client):
    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    ExtraServer.objects.filter(pk=server.pk).update(enabled=False)
    pilot.groups.remove(vetted)
    services.sync_all()
    assert discord.sig_members[ME]["roles"] == [R_SIG]
    api_client.force_login(pilot)
    assert api_client.call("post", f"{BASE}/servers/{server.pk}/join").status_code == 404


# --- unlinking -----------------------------------------------------------------------------------------------------


def test_unlinking_ends_every_extra_server(sig, discord, api_client):
    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    discord.sig_members[ME]["roles"].append(R_SIG_HAND)
    assert api_client.call("post", f"{BASE}/unlink").json()["account"] is None
    assert discord.sig_members[ME]["roles"] == [R_SIG_HAND] and not ServerMembership.objects.exists()


def test_unlinking_kicks_from_an_extra_server_set_to_kick(sig, discord, api_client):
    pilot, vetted, server = sig
    server.kick_without_access = True
    server.save()
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    assert api_client.call("post", f"{BASE}/unlink").status_code == 200
    assert ME not in discord.sig_members and ME in discord.members  # the main server only loses the roles


def test_unlinking_keeps_the_link_when_an_extra_server_cant_be_reached(sig, discord, api_client):
    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    discord.rate_limit_next = True
    resp = api_client.call("post", f"{BASE}/unlink")
    assert resp.status_code == 502 and "stays linked" in resp.json()["detail"]
    assert DiscordAccount.objects.filter(user=pilot).exists() and ServerMembership.objects.exists()


# --- the main server is as it was ----------------------------------------------------------------------------------


def test_the_main_server_ignores_extra_servers(sig, discord, api_client, admin_user, django_capture_on_commit_callbacks):
    pilot, vetted, server = sig
    caps = Group.objects.get(name="Capitals")
    add_member(pilot, caps, "admin")
    add_member(pilot, vetted, "admin")
    link(api_client, pilot)
    # The SIG role isn't given on the main server, and the main server's roles aren't given on the SIG server.
    assert discord.members[ME]["roles"] == [R_CAPS]
    join(api_client, pilot, server)
    assert discord.sig_members[ME]["roles"] == [R_SIG]
    me = api_client.call("get", f"{BASE}/me").json()
    assert me["roles"] == ["Capitals"] and me["roles_due"] == ["Capitals"]

    api_client.force_login(admin_user)
    data = api_client.call("get", f"{BASE}/admin").json()
    assert [m["role_id"] for m in data["mappings"]] == [R_CAPS]
    assert [s["guild_id"] for s in data["servers"]] == [SIG] and data["servers"][0]["mappings"][0]["role_id"] == R_SIG
    # Saving the main server's mappings leaves the SIG server's alone.
    with django_capture_on_commit_callbacks(execute=True):
        assert api_client.call("put", f"{BASE}/admin/mappings", {"mappings": []}).status_code == 200
    assert RoleMapping.objects.filter(server=server).count() == 1 and not RoleMapping.objects.main().exists()
    assert discord.members[ME]["roles"] == [] and discord.sig_members[ME]["roles"] == [R_SIG]
    # The main server's check doesn't complain about the SIG server's roles.
    assert services.server_check()["problems"] == []


def test_a_site_without_extra_servers_looks_as_before(setup, discord, api_client, admin_user):
    pilot, caps = setup
    link(api_client, pilot)
    assert "servers" not in api_client.call("get", f"{BASE}/me").json()
    services.sync_all()
    assert not any(SIG in path for _, path in discord.calls)


# --- setting servers up --------------------------------------------------------------------------------------------


def test_setting_up_an_extra_server(setup, discord, api_client, admin_user):
    api_client.force_login(admin_user)
    vetted = Group.objects.create(name="Black Ops Vetted")
    resp = api_client.call("post", f"{BASE}/admin/servers", {"guild_id": SIG, "allowed_groups": [vetted.pk], "kick_without_access": True})
    assert resp.status_code == 200, resp.content
    server = resp.json()["servers"][0]
    assert server["name"] == "Black Ops SIG" and server["allowed_groups"] == [{"id": vetted.pk, "name": "Black Ops Vetted"}]
    assert f"guild_id={SIG}" in server["invite_url"]
    assert api_client.call("post", f"{BASE}/admin/servers", {"guild_id": SIG}).status_code == 400  # already there
    assert api_client.call("post", f"{BASE}/admin/servers", {"guild_id": GUILD}).status_code == 400  # the main server

    check = api_client.call("post", f"{BASE}/admin/servers/{server['id']}/check").json()
    assert check["guild"]["name"] == "Black Ops SIG" and check["problems"] == []
    roles = {r["name"]: r["assignable"] for r in check["roles"]}
    assert roles["sig-member"] and not roles["SIG lead"]

    resp = api_client.call("put", f"{BASE}/admin/servers/{server['id']}/mappings", {"mappings": [
        {"kind": "group", "target_id": vetted.pk, "role_id": R_SIG_HIGH, "role_name": "SIG lead"}]})
    assert resp.status_code == 200 and RoleMapping.objects.get(server_id=server["id"]).role_id == R_SIG_HIGH
    check = api_client.call("post", f"{BASE}/admin/servers/{server['id']}/check").json()
    assert any("SIG lead is above the bot" in p for p in check["problems"])
    assert api_client.call("get", f"{BASE}/admin/servers/{server['id']}/members").json() == []

    assert api_client.call("delete", f"{BASE}/admin/servers/{server['id']}").status_code == 200
    assert not ExtraServer.objects.exists() and not RoleMapping.objects.filter(server__isnull=False).exists()


def test_an_admin_group_on_who_may_join_needs_manage_access(setup, discord, api_client, admin_user):
    admins = Group.objects.create(name="Admins")
    admins.permissions.add(Permission.objects.get(codename="manage_access", content_type__app_label="site"))
    manager = make_user(90000070, "Discord Manager")
    manager.user_permissions.add(Permission.objects.get(codename="manage_discord"))
    api_client.force_login(fresh(manager))
    resp = api_client.call("post", f"{BASE}/admin/servers", {"guild_id": SIG, "allowed_groups": [admins.pk]})
    assert resp.status_code == 403 and "administrator" in resp.json()["detail"]
    assert not ExtraServer.objects.exists()
    api_client.force_login(admin_user)
    assert api_client.call("post", f"{BASE}/admin/servers", {"guild_id": SIG, "allowed_groups": [admins.pk]}).status_code == 200
    # The manager can still change the server's other settings while the group stays on it.
    api_client.force_login(fresh(manager))
    server = ExtraServer.objects.get()
    resp = api_client.call("put", f"{BASE}/admin/servers/{server.pk}", {"guild_id": SIG, "allowed_groups": [admins.pk], "kick_without_access": True})
    assert resp.status_code == 200 and ExtraServer.objects.get().kick_without_access


def test_admins_see_who_joined_and_can_remove_them(sig, discord, api_client, admin_user):
    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    api_client.force_login(admin_user)
    rows = api_client.call("get", f"{BASE}/admin/servers/{server.pk}/members").json()
    assert [(r["user"]["name"], r["role_names"], r["may_join"]) for r in rows] == [("Pilot One", ["sig-member"], True)]
    assert api_client.call("post", f"{BASE}/admin/servers/{server.pk}/members/{pilot.pk}/sync").json()["error"] == ""
    assert api_client.call("delete", f"{BASE}/admin/servers/{server.pk}/members/{pilot.pk}?kick=true").status_code == 200
    assert ME not in discord.sig_members and not ServerMembership.objects.exists()
    assert DiscordAccount.objects.filter(user=pilot).exists()  # their main link stays


def test_a_merged_account_takes_its_extra_servers_along(sig, discord, api_client, corp, django_capture_on_commit_callbacks):
    from conduit.accounts.models import Character
    from conduit.accounts.services import move_characters

    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    main = make_user(90000060, "Real Main", corporation=corp)  # not in the Vetted group
    admin = make_user(90000061, "Admin")
    admin.is_superuser = True
    admin.save()
    with django_capture_on_commit_callbacks(execute=True):
        move_characters(admin, pilot, main, list(Character.objects.filter(user=pilot).values_list("pk", flat=True)))
    assert ServerMembership.objects.get().account.user_id == main.pk
    assert discord.sig_members[ME]["roles"] == []  # the main account may not be on the SIG server


def test_other_plugins_can_offer_the_join_button(sig, discord, api_client):
    """SIGs' "You're in" asks which servers open to its stage groups the member may join."""
    from conduit_discord.servers import joinable_servers

    pilot, vetted, server = sig
    other = Group.objects.create(name="Someone else's SIG")
    assert joinable_servers(pilot, groups=[vetted.pk]) == []  # not in the group yet
    add_member(pilot, vetted, "admin")
    assert [(s["name"], s["joined"], s["linked"]) for s in joinable_servers(pilot, groups=[vetted.pk])] == [("Black Ops SIG", False, False)]
    assert joinable_servers(pilot, groups=[other.pk]) == []
    link(api_client, pilot)
    join(api_client, pilot, server)
    assert joinable_servers(pilot, groups=[None, vetted.pk])[0]["joined"]


def test_a_server_sync_discord_couldnt_take_is_tried_again(sig, discord, api_client, monkeypatch):
    from conduit_discord import tasks

    pilot, vetted, server = sig
    link(api_client, pilot)
    add_member(pilot, vetted, "admin")
    join(api_client, pilot, server)
    monkeypatch.setattr(discord_api, "_client", lambda: httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(503, json={"message": "unavailable"}))))
    asked = []

    class Again(Exception):
        pass

    monkeypatch.setattr(tasks.sync_server, "retry", lambda countdown=None, **k: asked.append(countdown) or Again())
    tasks.sync_server.push_request(is_eager=False, retries=1)
    try:
        with pytest.raises(Again):
            tasks.sync_server.run(server.pk)
    finally:
        tasks.sync_server.pop_request()
    assert asked == [120]
    assert servers.sync_server(server) == {"synced": 0, "failed": 1, "again": 1}
