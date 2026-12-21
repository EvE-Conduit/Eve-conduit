"""Regression tests for the core findings of the 2026-12-21 audit (access, groups, states)."""

import pytest
from django.contrib.auth.models import Group, Permission

from conduit.access.models import GroupProfile, State
from conduit.accounts.models import User

from tests.conftest import make_user


def make_group(name, **profile):
    group = Group.objects.create(name=name)
    leaders = profile.pop("leaders", [])
    perms = profile.pop("perms", [])
    GroupProfile.objects.create(group=group, **profile)
    group.profile.leaders.set(leaders)
    for p in perms:
        app, code = p.split(".")
        group.permissions.add(Permission.objects.get(content_type__app_label=app, codename=code))
    return group


@pytest.mark.django_db
def test_editing_a_state_keeps_its_members_in_their_groups(admin_user, api_client, corp, django_capture_on_commit_callbacks):
    """CORE-10: moving "Member" from the corporation to its alliance must not drop line members from Member-only groups
    on the way (a recompute between the separate saves used to see half of the change)."""
    from conduit.access.services import recompute_user_state

    member_state = State.objects.create(name="Member", priority=100)
    member_state.member_corporations.add(corp)
    pilot = make_user(90000050, "Line Member", corporation=corp)
    recompute_user_state(pilot)
    fleet = make_group("Capital Pilots")
    fleet.profile.allowed_states.set([member_state])
    pilot.groups.add(fleet)

    api_client.force_login(admin_user)
    payload = {"name": "Member", "priority": 100, "member_corporations": [], "member_alliances": [corp.alliance_id]}
    with django_capture_on_commit_callbacks(execute=True):
        assert api_client.call("put", f"/api/admin/states/{member_state.pk}", payload).status_code == 200
    pilot = User.objects.get(pk=pilot.pk)
    assert pilot.state_id == member_state.pk
    assert pilot.groups.filter(pk=fleet.pk).exists()


@pytest.mark.django_db
def test_a_state_edit_recomputes_once(admin_user, api_client, corp, monkeypatch, django_capture_on_commit_callbacks):
    from conduit.access import services

    calls = []
    real = services.recompute_all_states
    monkeypatch.setattr(services, "recompute_all_states", lambda: (calls.append(1), real())[1])
    s = State.objects.create(name="Member", priority=100)
    calls.clear()
    api_client.force_login(admin_user)
    with django_capture_on_commit_callbacks(execute=True):
        r = api_client.call("put", f"/api/admin/states/{s.pk}", {"name": "Member", "priority": 100,
                                                                 "member_characters": [], "member_corporations": [98000001]})
    assert r.status_code == 200, r.content
    assert len(calls) == 1


@pytest.mark.django_db
def test_a_state_change_outside_an_edit_still_recomputes_at_once(corp):
    """Signals keep working for changes made elsewhere (the external API, the shell)."""
    pilot = make_user(90000051, "Pilot", corporation=corp)
    state = State.objects.create(name="Member", priority=100)
    state.member_corporations.add(corp)
    assert User.objects.get(pk=pilot.pk).state_id == state.pk


@pytest.mark.django_db
def test_a_squad_import_leaves_a_group_that_leads_a_permission_group_alone(client):
    """CORE-07: filling "Director Staff" (which leads Directors) would let the key holder add themselves to Directors."""
    from tests.test_external import call, make_key, on

    on("import")
    _, secret = make_key(["import:seat"])
    attacker = make_user(91000001, "Attacker")
    staff = make_group("Director Staff")
    directors = make_group("Directors", perms=["sheet.view_all_characters"])
    directors.profile.leader_groups.set([staff])
    r = call(client, "post", "/api/v1/import/seat/squads", secret,
             data={"name": "Director Staff", "member_mains": [attacker.main_character_id]})
    assert r.status_code == 409 and "leads to Directors" in r.json()["detail"]
    assert not staff.user_set.exists()


@pytest.mark.django_db
def test_an_open_group_can_not_become_the_way_into_site_permissions(api_client, admin_user):
    """CORE-11: an open group as the leader group of a permission group lets anyone join and then add themselves."""
    from tests.conftest import member_state

    states = [member_state().pk]
    api_client.force_login(admin_user)
    fcs = api_client.call("post", "/api/admin/groups", {"name": "Fleet Commanders", "join_mode": "open",
                                                         "allowed_states": states}).json()
    r = api_client.call("post", "/api/admin/groups", {"name": "Directors", "permissions": ["sheet.view_all_characters"],
                                                       "leader_groups": [fcs["id"]], "allowed_states": states})
    assert r.status_code == 400 and "Fleet Commanders → Directors" in r.json()["detail"]
    assert not Group.objects.filter(name="Directors").exists()
    # The same route made the other way round: a closed leader group opened afterwards.
    staff = api_client.call("post", "/api/admin/groups", {"name": "Staff", "allowed_states": states}).json()
    assert api_client.call("post", "/api/admin/groups", {"name": "Directors", "permissions": ["sheet.view_all_characters"],
                                                          "leader_groups": [staff["id"]], "allowed_states": states}).status_code == 200
    r = api_client.call("put", f"/api/admin/groups/{staff['id']}", {"name": "Staff", "join_mode": "open", "allowed_states": states})
    assert r.status_code == 400
    # And through a smart group's rules.
    r = api_client.call("post", "/api/admin/groups", {
        "name": "Auditors", "permissions": ["sheet.view_all_characters"], "auto": True, "allowed_states": states,
        "rules": {"match": "any", "rules": [{"type": "group_member", "params": {"groups": [fcs["id"]]}}]}})
    assert r.status_code == 400


@pytest.mark.django_db
def test_existing_ways_into_site_permissions_are_flagged_on_health():
    from conduit.site.checks import security_warnings

    fcs = make_group("Fleet Commanders", join_mode="open")
    directors = make_group("Directors", perms=["sheet.view_all_characters"])
    directors.profile.leader_groups.set([fcs])
    [w] = [w for w in security_warnings() if w["id"] == "conduit.W010"]
    assert "Fleet Commanders → Directors" in w["message"]
    fcs.profile.join_mode = GroupProfile.JoinMode.CLOSED
    fcs.profile.save()
    assert not [w for w in security_warnings() if w["id"] == "conduit.W010"]


@pytest.mark.django_db
def test_the_website_api_schema_is_not_public(client):
    """SCAN-02: /api/openapi.json gave anyone the exact version and every admin and module route."""
    assert client.get("/api/openapi.json").status_code == 404
    assert client.get("/api/docs").status_code == 404
    external = client.get("/api/v1/openapi.json")
    assert external.status_code == 200 and external.json()["info"]["version"] == "1"


# --- CORE-01, -02, -03, -04, -06, -08 and PLGB-104 ------------------------------------------------------------------

from conduit.access import groups  # noqa: E402
from conduit.access.models import GroupRequest  # noqa: E402
from conduit.events.models import Webhook  # noqa: E402
from conduit.notify.models import Notification  # noqa: E402


@pytest.fixture
def deliveries(monkeypatch):
    from conduit.events import webhooks

    sent = []
    monkeypatch.setattr(webhooks.deliver, "delay", lambda hook_id, data: sent.append(data))
    return sent


@pytest.mark.django_db
def test_hidden_groups_and_request_messages_stay_off_every_event_webhooks(admin_user, api_client, deliveries,
                                                                          django_capture_on_commit_callbacks):
    """CORE-01: only webhooks that chose these events by name get them."""
    Webhook.objects.create(name="#general", kind="discord", url="https://discord.example/api/webhooks/1/x")
    picked = Webhook.objects.create(name="#leadership", kind="discord", url="https://discord.example/api/webhooks/2/x",
                                    events=["group.joined", "group.request_created"])
    member = make_user(90000002, "Spy Target")
    secret = make_group("Covert Ops Cell", hidden=True, join_mode="closed", leave_mode="request")
    visible = make_group("Industry", join_mode="open")
    api_client.force_login(admin_user)
    with django_capture_on_commit_callbacks(execute=True):
        assert api_client.call("post", f"/api/admin/groups/{secret.pk}/members/{member.pk}").status_code == 200
    api_client.force_login(member)
    with django_capture_on_commit_callbacks(execute=True):
        assert api_client.call("post", f"/api/me/groups/{secret.pk}/leave", {"message": "my RL divorce"}).status_code == 200
        assert api_client.call("post", f"/api/me/groups/{visible.pk}/join").status_code == 200
    events = [(d["event"], d["data"].get("group")) for d in deliveries]
    assert events.count(("group.joined", "Covert Ops Cell")) == 1  # only #leadership, which picked it
    assert events.count(("group.request_created", "Covert Ops Cell")) == 1
    assert events.count(("group.joined", "Industry")) == 2  # an ordinary group still goes to both
    assert picked


@pytest.mark.django_db
def test_member_list_hides_hidden_groups_from_hr(api_client):
    """CORE-02"""
    hr = make_user(90000010, "HR Clerk")
    hr.groups.add(make_group("HR", perms=["site.view_members"]))
    victim = make_user(90000011, "Victim")
    covert = make_group("Covert Ops Cell", hidden=True)
    victim.groups.add(covert, make_group("Industry"))
    api_client.force_login(hr)
    row = next(i for i in api_client.call("get", "/api/admin/members?limit=500").json()["items"] if i["id"] == victim.pk)
    assert row["groups"] == ["Industry"]
    hr.groups.add(covert)  # members of the hidden group see it
    row = next(i for i in api_client.call("get", "/api/admin/members?limit=500").json()["items"] if i["id"] == victim.pk)
    assert "Covert Ops Cell" in row["groups"]


@pytest.mark.django_db
def test_group_requests_can_not_be_looped(api_client, settings):
    """CORE-03: each request notifies leaders and posts to webhooks."""
    settings.CONDUIT_RATE_LIMITS = True
    leader = make_user(90000003, "Leader")
    spammer = make_user(90000004, "Spammer")
    g = make_group("Logistics", join_mode="request", leaders=[leader])
    api_client.force_login(spammer)
    codes = []
    for _ in range(15):
        r = api_client.call("post", f"/api/me/groups/{g.pk}/join", {"message": "spam"})
        codes.append(r.status_code)
        if r.status_code == 200:
            codes.append(api_client.call("post", f"/api/me/group-requests/{r.json()['request_id']}/cancel").status_code)
    assert 429 in codes and codes.count(200) <= 20
    assert Notification.objects.filter(user=leader).count() <= 10


@pytest.mark.django_db
def test_a_withdrawn_request_is_not_approved_afterwards():
    """CORE-04: the leader's stale copy of the request must not win over the member's withdrawal."""
    leader = make_user(90000003, "Leader")
    member = make_user(90000002, "Member")
    g = make_group("Logistics", join_mode="request", leaders=[leader])
    _, req = groups.join(member, g)
    leaders_copy = GroupRequest.objects.select_related("group", "user").get(pk=req.pk)
    groups.cancel(GroupRequest.objects.get(pk=req.pk), member)
    with pytest.raises(groups.GroupError):
        groups.decide(leaders_copy, leader, True)
    assert GroupRequest.objects.get(pk=req.pk).status == "cancelled"
    assert not member.groups.filter(pk=g.pk).exists()


@pytest.mark.django_db
def test_two_leaders_answering_at_once_give_one_answer():
    a = make_user(90000003, "Leader A")
    b = make_user(90000005, "Leader B")
    member = make_user(90000002, "Member")
    g = make_group("Logistics", join_mode="request", leaders=[a, b])
    _, req = groups.join(member, g)
    copy_a = GroupRequest.objects.select_related("group", "user").get(pk=req.pk)
    copy_b = GroupRequest.objects.select_related("group", "user").get(pk=req.pk)
    groups.decide(copy_a, a, True)
    with pytest.raises(groups.GroupError):
        groups.decide(copy_b, b, False)
    req.refresh_from_db()
    assert req.status == "approved" and member.groups.filter(pk=g.pk).exists()
    with pytest.raises(groups.GroupError):  # and a member can't withdraw what was already answered
        groups.cancel(copy_b, member)


@pytest.mark.django_db
def test_a_merged_account_is_no_member(client, admin_user, api_client):
    """CORE-06: a switched-off account keeps no state and isn't listed by the directory API."""
    from tests.test_external import call, make_key, on

    member_state = State.objects.create(name="Member", priority=100)
    a = make_user(90000020, "First Signup")
    b = make_user(90000021, "Second Signup")
    member_state.member_characters.add(a.main_character, b.main_character)
    api_client.force_login(admin_user)
    r = api_client.call("post", f"/api/admin/members/{a.pk}/move-characters", {"target": b.pk, "characters": [90000020]})
    assert r.status_code == 200 and r.json()["emptied"]
    a.refresh_from_db()
    assert not a.is_active and a.state_id is None
    on("directory")
    _, secret = make_key(["directory:read"])
    assert all(u["id"] != a.pk for u in call(client, "get", "/api/v1/users", secret).json()["items"])
    assert call(client, "get", f"/api/v1/users/{a.pk}", secret).status_code == 404
    assert next(s for s in call(client, "get", "/api/v1/states", secret).json() if s["name"] == "Member")["user_count"] == 1
    g = make_group("Industry")
    assert api_client.call("post", f"/api/admin/groups/{g.pk}/members/{a.pk}").status_code == 404


@pytest.mark.django_db
def test_leaders_only_find_people_the_group_allows_by_their_main(api_client):
    """CORE-08: the requirement results are about skills and assets; not for anyone a leader likes to look up."""
    from conduit.accounts.models import Character

    outsider_state = State.objects.create(name="Blue", priority=50)
    member_state = State.objects.create(name="Member", priority=100)
    leader = make_user(90000003, "Leader")
    blue = make_user(90000030, "Blue Neighbour")
    User.objects.filter(pk=blue.pk).update(state=outsider_state)
    member = make_user(90000031, "Blue Member")
    User.objects.filter(pk__in=[member.pk, leader.pk]).update(state=member_state)
    Character.objects.create(id=90000032, name="Blue Alt", user=member, owner_hash="h32")
    g = make_group("Fleet", join_mode="request", leaders=[leader])
    g.profile.allowed_states.set([member_state])
    api_client.force_login(leader)
    found = [u["id"] for u in api_client.call("get", f"/api/groups/{g.pk}/candidates?q=Blue").json()]
    assert found == [member.pk]  # not the outsider
    assert api_client.call("get", f"/api/groups/{g.pk}/candidates?q=Blue Alt").json() == []  # not by an alt's name


@pytest.mark.django_db
def test_deleting_a_group_and_changing_permissions_reach_discord_and_teamspeak(admin_user, api_client,
                                                                               django_capture_on_commit_callbacks):
    """PLGB-104: comms plugins sync on group.left and user.access_changed."""
    from conduit.events import bus

    seen = []

    def listener(event):
        seen.append((event.name, event.payload.get("user_id")))

    bus.on("group.left", "user.access_changed")(listener)
    try:
        member = make_user(90000040, "Member")
        g = make_group("Capitals")
        member.groups.add(g)
        api_client.force_login(admin_user)
        with django_capture_on_commit_callbacks(execute=True):
            r = api_client.call("put", f"/api/admin/groups/{g.pk}", {"name": "Capitals", "permissions": ["sheet.view_all_characters"]})
            assert r.status_code == 200, r.content
        assert ("user.access_changed", member.pk) in seen
        with django_capture_on_commit_callbacks(execute=True):
            assert api_client.call("delete", f"/api/admin/groups/{g.pk}").status_code == 200
        assert ("group.left", member.pk) in seen
    finally:
        bus.off("group.left", listener)
        bus.off("user.access_changed", listener)
