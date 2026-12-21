"""SIGs: asking from a SIG's own link, automatic checks, votes and vouches, privacy, stage groups, leaving the
coalition (and the safety brake), requirements and the public page."""

from datetime import UTC, datetime, timedelta

import pytest
from conduit.access.models import GroupProfile
from conduit.accounts.models import Character
from conduit.audit.models import AuditEvent
from conduit.eve.models import EveAlliance, EveCorporation
from conduit.events import bus
from conduit.notify.models import Notification
from conduit.plugins.services import set_enabled, sync_installed
from conduit.sheet.access import can_view
from conduit_sigs import requirements as reqs
from conduit_sigs import services
from conduit_sigs.models import (
    CorpAllianceHistory,
    Membership,
    Program,
    RemovalBatch,
    Request,
)
from django.contrib.auth.models import Group, Permission
from django.utils import timezone
from tests.conftest import make_user

QUESTIONS = [
    {"id": "why", "label": "Why do you want to join?", "kind": "long", "required": True},
    {"id": "tz", "label": "Time zone", "kind": "choice", "choices": ["EU", "US", "AU"], "required": True},
]


def perms(user, *codenames):
    user.user_permissions.add(*Permission.objects.filter(content_type__app_label="sigs", codename__in=codenames))
    return type(user).objects.get(pk=user.pk)  # drop the permission cache


def answers(**extra):
    return {"why": "I like black ops", "tz": "EU", **extra}


@pytest.fixture
def world(db):
    sync_installed()
    set_enabled("sigs", True)
    ours = EveAlliance.objects.create(id=99000001, name="Our Alliance", ticker="OURS")
    friends = EveAlliance.objects.create(id=99000002, name="Friendly Alliance", ticker="FRND")
    strangers = EveAlliance.objects.create(id=99000003, name="Hostile Alliance", ticker="HOST")
    corp_ours = EveCorporation.objects.create(id=98000001, name="Our Corp", ticker="OC", alliance=ours)
    corp_friends = EveCorporation.objects.create(id=98000002, name="Friend Corp", ticker="FC", alliance=friends)
    corp_strangers = EveCorporation.objects.create(id=98000003, name="Hostile Corp", ticker="HC", alliance=strangers)
    groups = {n: Group.objects.create(name=n) for n in ("Blops Candidate", "Blops Probation", "Blops Vetted", "Blops Vetters")}
    program = Program.objects.create(
        name="Black Ops SIG", slug="blops", description="**Bridges** and bombers.", questions=QUESTIONS,
        candidate_group=groups["Blops Candidate"], vetted_group=groups["Blops Vetted"], vetter_group=groups["Blops Vetters"],
        approvals_needed=2, veto=True,
    )
    program.allowed_alliances.add(ours, friends)
    vetters = []
    for i, name in enumerate(("Vetter Vera", "Vetter Victor")):
        v = make_user(90001000 + i, name, corporation=corp_ours)
        v.groups.add(groups["Blops Vetters"])
        vetters.append(perms(v, "vet"))
    # A coalition pilot from another alliance, signed in as a guest: Request is given to them by hand here.
    candidate = perms(make_user(90002000, "Friendly Pilot", corporation=corp_friends, member=False), "request")
    return {"program": program, "groups": groups, "vetters": vetters, "candidate": candidate, "ours": ours, "friends": friends,
            "strangers": strangers, "corp_ours": corp_ours, "corp_friends": corp_friends, "corp_strangers": corp_strangers}


def capture(monkeypatch):
    emitted = []
    original = bus.emit

    def emit(name, **kw):
        emitted.append((name, kw))
        return original(name, **kw)

    monkeypatch.setattr(bus, "emit", emit)
    return emitted


def approve(req, vetters):
    for v in vetters:
        services.vote(Request.objects.get(pk=req.pk), v, "approve")
    return Request.objects.get(pk=req.pk)


# --- asking ----------------------------------------------------------------------------------------------------


def test_asking_from_the_link(world, api_client, monkeypatch):
    emitted = capture(monkeypatch)
    cand = world["candidate"]
    api_client.force_login(cand)
    state = api_client.call("get", "/api/p/sigs/join/blops").json()
    assert state["state"] == "form" and state["program"]["name"] == "Black Ops SIG"
    bad = api_client.call("post", "/api/p/sigs/join/blops", {"answers": {"tz": "EU"}})
    assert bad.status_code == 400 and "Why do you want" in bad.json()["detail"]
    ok = api_client.call("post", "/api/p/sigs/join/blops", {"answers": answers()})
    assert ok.status_code == 200 and ok.json()["status"] == "voting"
    out = ok.json()
    for hidden in ("votes", "vouches", "tally", "checks", "characters", "user", "opened_by"):
        assert hidden not in out
    assert cand.groups.filter(name="Blops Candidate").exists()
    assert Notification.objects.filter(user=world["vetters"][0], title="New Black Ops SIG request: Friendly Pilot").exists()
    assert "sigs.requested" in [n for n, _ in emitted]
    again = api_client.call("post", "/api/p/sigs/join/blops", {"answers": answers()})
    assert again.status_code == 400 and "already asked" in again.json()["detail"]
    state = api_client.call("get", "/api/p/sigs/join/blops").json()
    assert state["state"] == "requested" and state["request"]["status"] == "voting"


def test_join_route_states(world, api_client):
    cand = world["candidate"]
    api_client.force_login(cand)
    assert api_client.call("get", "/api/p/sigs/join/nope").status_code == 404
    Program.objects.filter(slug="blops").update(link_enabled=False)
    assert api_client.call("get", "/api/p/sigs/join/blops").status_code == 404
    Program.objects.filter(slug="blops").update(link_enabled=True)
    # Not in the coalition: a message, no form.
    outsider = perms(make_user(90002001, "Hostile Pilot", corporation=world["corp_strangers"], member=False), "request")
    api_client.force_login(outsider)
    state = api_client.call("get", "/api/p/sigs/join/blops").json()
    assert state["state"] == "not_eligible" and "coalition" in state["reason"]
    assert api_client.call("post", "/api/p/sigs/join/blops", {"answers": answers()}).status_code == 403
    # Without sigs.request (given to no state by default).
    nobody = make_user(90002002, "No Perm", corporation=world["corp_friends"], member=False)
    api_client.force_login(nobody)
    assert api_client.call("get", "/api/p/sigs/join/blops").json()["state"] == "not_eligible"
    # Vetted: "You're in".
    req = services.ask(cand, world["program"], answers())
    approve(req, world["vetters"])
    api_client.force_login(cand)
    state = api_client.call("get", "/api/p/sigs/join/blops").json()
    assert state["state"] == "member" and state["membership"]["stage"] == "vetted"


def test_approving_moves_the_stage_groups_and_keeps_vetters_secret(world, api_client, monkeypatch):
    emitted = capture(monkeypatch)
    cand, (vera, victor) = world["candidate"], world["vetters"]
    req = services.ask(cand, world["program"], answers())
    api_client.force_login(vera)
    out = api_client.call("post", f"/api/p/sigs/requests/{req.pk}/vote", {"choice": "approve", "note": "Flew with them"}).json()
    assert out["status"] == "voting" and out["tally"]["approve"] == 1
    api_client.call("post", f"/api/p/sigs/requests/{req.pk}/messages", {"text": "Internal: looks fine", "internal": True})
    api_client.call("post", f"/api/p/sigs/requests/{req.pk}/messages", {"text": "Can you do a voice chat?"})
    assert Notification.objects.filter(user=cand, title="The Black Ops SIG vetters wrote to you").exists()
    api_client.force_login(victor)
    out = api_client.call("post", f"/api/p/sigs/requests/{req.pk}/vote", {"choice": "approve"}).json()
    assert out["status"] == "approved"
    names = set(cand.groups.values_list("name", flat=True))
    assert "Blops Vetted" in names and "Blops Candidate" not in names
    assert Membership.objects.get(user=cand).stage == "vetted"
    assert "sigs.decided" in [n for n, _ in emitted]
    decided = next(kw for n, kw in emitted if n == "sigs.decided")
    assert "Vera" not in str(decided) and "Victor" not in str(decided)

    api_client.force_login(cand)
    mine = api_client.call("get", f"/api/p/sigs/requests/{req.pk}").json()
    text = str(mine)
    assert "Vetter Vera" not in text and "Vetter Victor" not in text and "Flew with them" not in text
    assert "Internal: looks fine" not in text
    assert [m["author"] for m in mine["messages"] if m["text"] == "Can you do a voice chat?"] == ["Vetters"]
    notes = Notification.objects.filter(user=cand)
    assert not any("Vera" in n.title + n.body or "Victor" in n.title + n.body for n in notes)


def test_a_single_veto_rejects(world):
    cand, (vera, victor) = world["candidate"], world["vetters"]
    req = services.ask(cand, world["program"], answers())
    services.vote(req, vera, "approve")
    services.vote(Request.objects.get(pk=req.pk), victor, "reject", "Known awoxer")
    req.refresh_from_db()
    assert req.status == "rejected"
    assert not cand.groups.filter(name__startswith="Blops").exists()
    with pytest.raises(services.SigError, match="ask again in"):
        services.ask(cand, world["program"], answers())


def test_vouches_required(world):
    program = world["program"]
    program.vouches_required = 1
    program.save()
    member = make_user(90003000, "Old Member", corporation=world["corp_ours"])
    Membership.objects.create(program=program, user=member, stage="vetted", since=timezone.now())
    req = approve(services.ask(world["candidate"], program, answers()), world["vetters"])
    assert req.status == "voting"  # enough approvals, no vouch yet
    stranger = make_user(90003001, "Not In It", corporation=world["corp_ours"])
    with pytest.raises(services.SigError, match="Only vetted members"):
        services.vouch(req, stranger)
    services.vouch(req, member, "Known them for years")
    assert Request.objects.get(pk=req.pk).status == "approved"


def test_vetters_only_see_their_programs(world, api_client):
    other_vetters = Group.objects.create(name="Capital Vetters")
    other = Program.objects.create(name="Capital SIG", slug="caps", candidate_group=Group.objects.create(name="C1"),
                                   vetted_group=Group.objects.create(name="C2"), vetter_group=other_vetters)
    cap_vetter = perms(make_user(90004000, "Cap Vetter", corporation=world["corp_ours"]), "vet")
    cap_vetter.groups.add(other_vetters)
    req = services.ask(world["candidate"], world["program"], answers())
    api_client.force_login(cap_vetter)
    assert api_client.call("get", f"/api/p/sigs/requests/{req.pk}").status_code == 404
    assert api_client.call("post", f"/api/p/sigs/requests/{req.pk}/vote", {"choice": "approve"}).status_code == 404
    queue = api_client.call("get", "/api/p/sigs/queue").json()
    assert queue["items"] == [] and [p["name"] for p in queue["programs"]] == ["Capital SIG"]
    assert not can_view(cap_vetter, world["candidate"].main_character)
    # In the vetter group but without sigs.vet: nothing.
    lurker = make_user(90004001, "Lurker", corporation=world["corp_ours"])
    lurker.groups.add(world["groups"]["Blops Vetters"])
    api_client.force_login(lurker)
    assert api_client.call("get", "/api/p/sigs/queue").status_code == 403
    assert api_client.call("get", f"/api/p/sigs/requests/{req.pk}").status_code == 404
    assert other.pk


def test_sheets_open_to_the_programs_vetters_only_while_open(world):
    cand, vera = world["candidate"], world["vetters"][0]
    char = cand.main_character
    assert not can_view(vera, char)
    req = services.ask(cand, world["program"], answers())
    assert can_view(vera, char)
    services.withdraw(cand, req)
    assert not can_view(vera, char)


def test_no_voting_on_your_own_or_a_shared_account(world, api_client):
    vera, victor = world["vetters"]
    perms(vera, "request")
    vera = type(vera).objects.get(pk=vera.pk)
    req = services.ask(vera, world["program"], answers())
    api_client.force_login(vera)
    assert api_client.call("post", f"/api/p/sigs/requests/{req.pk}/vote", {"choice": "approve"}).status_code == 403
    # Victor once held a character that's now on the candidate's account.
    cand = world["candidate"]
    alt = Character.objects.create(id=90002099, name="Shared Alt", owner_hash="h", user=cand)
    AuditEvent.objects.create(action="character.added", summary="x", actor_type="user", actor_id=victor.pk,
                              actor_name="Victor", target_type="character", target_id=str(alt.pk))
    req2 = services.ask(cand, world["program"], answers())
    with pytest.raises(services.SigError, match="shared a character"):
        services.vote(req2, victor, "approve")


# --- checks ------------------------------------------------------------------------------------------------------


def test_checks_panel_and_evidence(world, api_client):
    from conduit_blacklist.models import Entry

    set_enabled("blacklist", True)
    set_enabled("spycheck", True)
    Entry.objects.create(kind="alliance", eve_id=world["friends"].pk, name="Friendly Alliance", reason="Spies everywhere", severity="watch")
    req = services.ask(world["candidate"], world["program"], answers())
    api_client.force_login(world["vetters"][0])
    out = api_client.call("get", f"/api/p/sigs/requests/{req.pk}").json()
    checks = out["checks"]
    assert checks["blacklist"]["matches"] == 1 and "items" not in checks["blacklist"]
    # A guest isn't scanned by Spy Check: "not scanned", not clean.
    assert checks["spycheck"] == {"available": True, "scanned": False, "findings": None}
    assert checks["account"]["characters"] == 1
    assert not AuditEvent.objects.filter(action="sigs.check_evidence_viewed").exists()
    ev = api_client.call("get", f"/api/p/sigs/requests/{req.pk}/checks/blacklist").json()
    assert ev["items"][0]["entry"] == "Friendly Alliance" and ev["items"][0]["reason"] is None  # no blacklist permission
    assert AuditEvent.objects.filter(action="sigs.check_evidence_viewed").count() == 1


# --- leaving the coalition ---------------------------------------------------------------------------------------


def _vetted(world, user):
    return approve(services.ask(user, world["program"], answers()), world["vetters"])


def test_leaving_by_alliance_change(world, monkeypatch):
    emitted = capture(monkeypatch)
    cand = world["candidate"]
    _vetted(world, cand)
    Character.objects.filter(pk=cand.main_character_id).update(alliance=world["strangers"], corporation=world["corp_strangers"])
    assert services.check_coalition() == {"removed": 1, "held": 0}
    m = Membership.objects.get(user=cand)
    assert m.stage == "ended" and m.end_reason == "left_coalition"
    assert not cand.groups.filter(name__startswith="Blops").exists()
    assert ("group.left", "Blops Vetted") in [(n, kw.get("group")) for n, kw in emitted]
    assert Notification.objects.filter(user=cand, title="You're no longer in Black Ops SIG").exists()
    assert Notification.objects.filter(user=world["vetters"][0], title="Friendly Pilot left Black Ops SIG").exists()
    assert AuditEvent.objects.filter(action="sigs.left_coalition").exists()
    # Coming back doesn't put them back, and a new request shows the vetters why the last one ended.
    Character.objects.filter(pk=cand.main_character_id).update(alliance=world["friends"], corporation=world["corp_friends"])
    services.check_coalition()
    assert not services.is_vetted(cand, world["program"].pk)
    req = services.ask(type(cand).objects.get(pk=cand.pk), world["program"], answers())
    hist = services.request_out(req, world["vetters"][0], detail=True)["history"]
    assert hist[0]["status"] == "approved"
    assert Membership.objects.get(user=cand).end_reason == "left_coalition"


def test_leaving_by_main_change_is_caught_at_once(world, django_capture_on_commit_callbacks):
    cand = world["candidate"]
    req = services.ask(cand, world["program"], answers())
    outside = Character.objects.create(id=90002050, name="Hostile Alt", owner_hash="h2", user=cand,
                                       corporation=world["corp_strangers"], alliance=world["strangers"])
    cand.main_character = outside
    cand.save()
    with django_capture_on_commit_callbacks(execute=True):
        bus.emit("character.main_changed", user_id=cand.pk, character_id=outside.pk)
    req.refresh_from_db()
    assert req.status == "expired" and req.end_reason == "left_coalition"
    assert not cand.groups.filter(name="Blops Candidate").exists()


def test_leaving_by_corp_moving_alliance(world, django_capture_on_commit_callbacks):
    cand = world["candidate"]
    _vetted(world, cand)
    # The whole corporation drops out of the coalition alliance.
    EveCorporation.objects.filter(pk=world["corp_friends"].pk).update(alliance=world["strangers"])
    Character.objects.filter(corporation=world["corp_friends"]).update(alliance=world["strangers"])
    with django_capture_on_commit_callbacks(execute=True):
        bus.emit("character.moved", user_id=cand.pk, from_user_id=None, character_id=cand.main_character_id)
    assert Membership.objects.get(user=cand).end_reason == "left_coalition"


def test_alliance_only_program(world):
    program = world["program"]
    program.allowed_alliances.set([world["ours"]])
    ours = perms(make_user(90005000, "Our Pilot", corporation=world["corp_ours"]), "request")
    assert services.in_coalition(program, ours)
    assert not services.in_coalition(program, world["candidate"])
    with pytest.raises(services.SigError, match="only open to the coalition"):
        services.ask(world["candidate"], program, answers())
    services.ask(ours, program, answers())


def test_safety_brake_holds_and_is_confirmed(world, api_client):
    program = world["program"]
    people = []
    for i in range(6):
        u = make_user(90006000 + i, f"Friend {i}", corporation=world["corp_friends"])
        u.groups.add(world["groups"]["Blops Vetted"])
        Membership.objects.create(program=program, user=u, stage="vetted", since=timezone.now())
        people.append(u)
    for i in range(4):
        u = make_user(90006100 + i, f"Ours {i}", corporation=world["corp_ours"])
        Membership.objects.create(program=program, user=u, stage="vetted", since=timezone.now())
    Character.objects.filter(corporation=world["corp_friends"]).update(alliance=world["strangers"])
    manager = perms(make_user(90006200, "Director", corporation=world["corp_ours"]), "manage_programs")
    assert services.check_coalition() == {"removed": 0, "held": 6}
    assert Membership.objects.filter(stage="ended").count() == 0
    batch = RemovalBatch.objects.get()
    assert batch.pending and len(batch.people) == 6 and batch.population == 10
    assert Notification.objects.filter(user=manager, title__contains="6 people would be taken out").exists()
    # The next run with the same people keeps the same batch.
    services.check_coalition()
    assert RemovalBatch.objects.count() == 1
    api_client.force_login(manager)
    assert api_client.call("get", "/api/p/sigs/programs").json()["programs"][0]["pending_batch"]["id"] == batch.pk
    assert api_client.call("post", f"/api/p/sigs/batches/{batch.pk}/confirm").json() == {"removed": 6}
    assert Membership.objects.filter(stage="ended", end_reason="left_coalition").count() == 6
    assert not people[0].groups.filter(name="Blops Vetted").exists()
    assert api_client.call("post", f"/api/p/sigs/batches/{batch.pk}/confirm").status_code == 400


def test_state_changes_wait_for_the_brake(world, django_capture_on_commit_callbacks):
    """A corp dropping out of the alliance changes each member's state one by one (the core's affiliation update):
    reacting to each of those would take them all out past the safety brake."""
    program = world["program"]
    people = []
    for i in range(6):
        u = make_user(90006300 + i, f"Friend {i}", corporation=world["corp_friends"])
        u.groups.add(world["groups"]["Blops Vetted"])
        Membership.objects.create(program=program, user=u, stage="vetted", since=timezone.now())
        people.append(u)
    for i in range(4):
        u = make_user(90006400 + i, f"Ours {i}", corporation=world["corp_ours"])
        Membership.objects.create(program=program, user=u, stage="vetted", since=timezone.now())
    Character.objects.filter(corporation=world["corp_friends"]).update(alliance=world["strangers"])
    with django_capture_on_commit_callbacks(execute=True):
        for u in people:
            bus.emit("user.state_changed", user_id=u.pk, user=u.display_name, old_state="Member", new_state=None)
    assert Membership.objects.filter(stage="ended").count() == 0
    assert people[0].groups.filter(name="Blops Vetted").exists()
    assert services.check_coalition() == {"removed": 0, "held": 6}


def test_a_held_batch_is_dropped_when_they_come_back(world):
    program = world["program"]
    for i in range(5):
        u = make_user(90007000 + i, f"Friend {i}", corporation=world["corp_friends"])
        Membership.objects.create(program=program, user=u, stage="vetted", since=timezone.now())
    Character.objects.filter(corporation=world["corp_friends"]).update(alliance=world["strangers"])
    services.check_coalition()
    assert services.pending_batch(program) is not None
    Character.objects.filter(corporation=world["corp_friends"]).update(alliance=world["friends"])
    services.check_coalition()
    assert services.pending_batch(program) is None and RemovalBatch.objects.get().dropped_at is not None
    program.brake_percent = 0
    program.save()
    Character.objects.filter(corporation=world["corp_friends"]).update(alliance=world["strangers"])
    assert services.check_coalition()["removed"] == 5


# --- probation and re-vetting ----------------------------------------------------------------------------------


def test_probation_then_vetted_then_revet(world):
    program, cand = world["program"], world["candidate"]
    program.probation_group = world["groups"]["Blops Probation"]
    program.probation_days, program.revet_days, program.revet_grace_days = 7, 30, 5
    program.save()
    _vetted(world, cand)
    assert set(cand.groups.values_list("name", flat=True)) == {"Blops Probation"}
    m = Membership.objects.get(user=cand)
    Membership.objects.filter(pk=m.pk).update(probation_until=timezone.now() - timedelta(minutes=1))
    assert services.tick()["probation_ended"] == 1
    assert set(cand.groups.values_list("name", flat=True)) == {"Blops Vetted"}
    Membership.objects.filter(pk=m.pk).update(revet_at=timezone.now() - timedelta(minutes=1))
    assert services.tick()["revets_opened"] == 1
    revet = Request.objects.get(kind="revet")
    assert revet.is_open and not cand.groups.filter(name="Blops Candidate").exists()
    Request.objects.filter(pk=revet.pk).update(due_at=timezone.now() - timedelta(minutes=1))
    assert services.tick()["revets_expired"] == 1
    assert Membership.objects.get(pk=m.pk).end_reason == "revet_expired"
    assert not cand.groups.filter(name="Blops Vetted").exists()


# --- programs ----------------------------------------------------------------------------------------------------


def _manager(world):
    m = perms(make_user(90008000, "Director Dee", corporation=world["corp_ours"]), "manage_programs")
    for g in world["groups"].values():
        GroupProfile.objects.get_or_create(group=g)[0].leaders.add(m)
    return m


def _body(world, **extra):
    g = world["groups"]
    return {"name": "Recon SIG", "slug": "recon", "questions": QUESTIONS, "candidate_group": g["Blops Candidate"].pk,
            "vetted_group": g["Blops Vetted"].pk, "vetter_group": g["Blops Vetters"].pk,
            "allowed_alliances": [world["ours"].pk], **extra}


def test_managers_set_programs_up(world, api_client):
    api_client.force_login(_manager(world))
    resp = api_client.call("post", "/api/p/sigs/programs", _body(world, slug="Bad Slug!"))
    assert resp.status_code == 400 and "link name" in resp.json()["detail"]
    assert api_client.call("post", "/api/p/sigs/programs", _body(world, slug="blops")).status_code == 400
    out = api_client.call("post", "/api/p/sigs/programs", _body(world)).json()
    assert out["slug"] == "recon" and out["allowed_alliances"][0]["name"] == "Our Alliance"
    link = api_client.call("put", f"/api/p/sigs/programs/{out['id']}/link", {"enabled": False, "slug": "recon2"}).json()
    assert link["slug"] == "recon2" and link["link_enabled"] is False
    member = make_user(90008001, "Member", corporation=world["corp_ours"])
    api_client.force_login(member)
    assert api_client.call("get", "/api/p/sigs/programs").status_code == 403


def test_only_administrators_put_admin_groups_on_a_program(world, api_client):
    admins = Group.objects.create(name="Admins")
    admins.permissions.add(Permission.objects.get(content_type__app_label="site", codename="manage_access"))
    manager = _manager(world)
    GroupProfile.objects.create(group=admins).leaders.add(manager)
    api_client.force_login(manager)
    resp = api_client.call("post", "/api/p/sigs/programs", _body(world, vetted_group=admins.pk))
    assert resp.status_code == 403 and "administrator" in resp.json()["detail"]


def test_a_stage_group_anyone_may_join_is_refused(world, api_client):
    """Otherwise people could join the Vetted group themselves and skip vetting (and reach the SIG server)."""
    manager = _manager(world)
    profile = GroupProfile.objects.get(group=world["groups"]["Blops Vetted"])
    profile.join_mode = GroupProfile.JoinMode.OPEN
    profile.save()
    api_client.force_login(manager)
    resp = api_client.call("post", "/api/p/sigs/programs", _body(world))
    assert resp.status_code == 400 and "skip vetting" in resp.json()["detail"]
    profile.join_mode = GroupProfile.JoinMode.CLOSED
    profile.save()
    assert api_client.call("post", "/api/p/sigs/programs", _body(world)).status_code == 200


def test_requirements_whitelist(world, api_client):
    manager = _manager(world)
    api_client.force_login(manager)
    group_rule = {"match": "all", "rules": [{"type": "group_member", "params": {"groups": [world["groups"]["Blops Vetters"].pk]}}]}
    resp = api_client.call("post", "/api/p/sigs/programs", _body(world, requirements=group_rule))
    assert resp.status_code == 403 and "manages access" in resp.json()["detail"]
    types = {t["key"] for t in api_client.call("get", "/api/p/sigs/rule-types").json()}
    assert "group_member" not in types and {"sigs_days_in_alliance", "sigs_character_age", "skill"} <= types
    age_rule = {"match": "all", "rules": [{"type": "sigs_character_age", "params": {"days": 365, "scope": "main"}}]}
    assert api_client.call("post", "/api/p/sigs/programs", _body(world, requirements=age_rule)).status_code == 200
    # Someone who manages access may use any rule type.
    boss = make_user(90008002, "Boss", corporation=world["corp_ours"])
    boss.is_superuser = True
    boss.save()
    api_client.force_login(boss)
    assert api_client.call("post", "/api/p/sigs/programs", _body(world, slug="other", requirements=group_rule)).status_code == 200
    # The manager can still change other things on it; changing the rules to another restricted one is refused.
    p = Program.objects.get(slug="other")
    api_client.force_login(manager)
    assert api_client.call("put", f"/api/p/sigs/programs/{p.pk}", _body(world, slug="other", name="Renamed", requirements=p.requirements)).status_code == 200
    state_rule = {"match": "all", "rules": [{"type": "state", "params": {"states": []}}]}
    assert api_client.call("put", f"/api/p/sigs/programs/{p.pk}", _body(world, slug="other", requirements=state_rule)).status_code in (400, 403)


def test_requirements_refuse_on_the_server(world, api_client):
    from conduit.sheet.overview.models import CharacterInfo

    program, cand = world["program"], world["candidate"]
    program.requirements = {"match": "all", "rules": [{"type": "sigs_character_age", "params": {"days": 365, "scope": "main"}, "negate": False}]}
    program.save()
    CharacterInfo.objects.create(character=cand.main_character, birthday=timezone.now() - timedelta(days=34))
    api_client.force_login(cand)
    state = api_client.call("get", "/api/p/sigs/join/blops").json()
    assert state["state"] == "form" and state["requirements_met"] is False
    assert state["checklist"][0]["value"] == "34 of 365 days" and state["checklist"][0]["ok"] is False
    resp = api_client.call("post", "/api/p/sigs/join/blops", {"answers": answers()})
    assert resp.status_code == 403 and "requirements" in resp.json()["detail"]
    CharacterInfo.objects.filter(character=cand.main_character).update(birthday=timezone.now() - timedelta(days=400))
    assert api_client.call("post", "/api/p/sigs/join/blops", {"answers": answers()}).status_code == 200


def test_failing_requirements_only_flag(world, api_client):
    program, cand = world["program"], world["candidate"]
    _vetted(world, cand)
    program.requirements = {"match": "all", "rules": [{"type": "sigs_character_age", "params": {"days": 365, "scope": "main"}, "negate": False}]}
    program.save()
    assert services.check_requirements() == 1
    m = Membership.objects.get(user=cand)
    assert m.stage == "vetted" and m.requirements_failing
    assert cand.groups.filter(name="Blops Vetted").exists()
    api_client.force_login(world["vetters"][0])
    flags = api_client.call("get", "/api/p/sigs/queue").json()["flags"]
    assert flags[0]["user"]["name"] == "Friendly Pilot"


# --- days in alliance --------------------------------------------------------------------------------------------


def _at(days_ago: int) -> datetime:
    return timezone.now() - timedelta(days=days_ago)


def _iso(days_ago: int) -> str:
    return _at(days_ago).astimezone(UTC).isoformat()


def _history(char, *stints):
    from conduit.sheet.overview.models import CorporationHistory

    for i, (days_ago, corp) in enumerate(stints):
        CorporationHistory.objects.create(character=char, record_id=i, corporation_id=corp, start_date=_at(days_ago))


def _alliances(corp, *rows):
    CorpAllianceHistory.objects.create(corporation_id=corp, history=[[_iso(d), a] for d, a in rows], fetched_at=timezone.now())


def test_days_in_alliance_counts_hops_between_coalition_alliances(world):
    cand = world["candidate"]
    char = cand.main_character
    A, B, C = 99000001, 99000002, 99000003
    # 200 days ago in corp 1 (in A since 300 days), 50 days ago moved to corp 2 (in B since forever).
    _history(char, (200, 98100001), (50, 98100002))
    _alliances(98100001, (300, A))
    _alliances(98100002, (1000, B))
    assert reqs.days_in_alliances(char, {A, B}) == 200
    # Only counting B: the stint in A is outside it.
    assert reqs.days_in_alliances(char, {B}) == 50
    assert reqs.days_in_alliances(char, {C}) == 0


def test_days_in_alliance_a_gap_resets_the_count(world):
    char = world["candidate"].main_character
    A = 99000001
    _history(char, (400, 98100001), (100, 1000166), (80, 98100002))  # an NPC corp in between
    _alliances(98100001, (500, A))
    _alliances(98100002, (500, A))
    assert reqs.days_in_alliances(char, {A}) == 80


def test_days_in_alliance_when_the_corp_moves_alliance(world):
    char = world["candidate"].main_character
    A, B, X = 99000001, 99000002, 99000009
    _history(char, (300, 98100001))
    # The corporation was in X, then A 120 days ago, then B 30 days ago; then left alliances 10 days ago.
    _alliances(98100001, (1000, X), (120, A), (30, B))
    assert reqs.days_in_alliances(char, {A, B}) == 120
    CorpAllianceHistory.objects.filter(corporation_id=98100001).delete()
    _alliances(98100001, (1000, X), (120, A), (30, B), (10, None))
    assert reqs.days_in_alliances(char, {A, B}) == 0


def test_days_in_alliance_unknown_until_fetched(world):
    char = world["candidate"].main_character
    _history(char, (100, 98100001))
    assert reqs.days_in_alliances(char, {99000001}) is None
    rule = {"type": "sigs_days_in_alliance", "params": {"alliances": [99000001], "days": 30, "scope": "main"}}
    assert "Not known yet" in reqs.value_text(rule, world["candidate"])


def test_warming_fetches_through_the_esi_client(world, monkeypatch):
    class Resp:
        def __init__(self, data):
            self.data = data

    calls = []

    class FakeEsi:
        def get(self, path, **kw):
            calls.append(path)
            return Resp([{"alliance_id": 99000002, "record_id": 1, "start_date": _iso(400)}])

    monkeypatch.setattr("conduit.esi.client.esi", lambda: FakeEsi())
    char = world["candidate"].main_character
    _history(char, (200, 98100005))
    reqs.warm_alliance_history(world["candidate"])
    assert "/corporations/98100005/alliancehistory/" in calls
    assert reqs.days_in_alliances(char, {99000002}) == 200
    calls.clear()
    reqs.warm_alliance_history(world["candidate"])  # fresh for a day
    assert "/corporations/98100005/alliancehistory/" not in calls


# --- the public page ---------------------------------------------------------------------------------------------


def test_public_page(world, client):
    services.ask(world["candidate"], world["program"], answers())
    resp = client.get("/api/public/p/sigs/program/blops")
    assert resp.status_code == 200
    out = resp.json()
    assert set(out) == {"name", "slug", "description", "alliances", "corporations", "invite_only", "taking_requests",
                        "requirements", "site", "join", "sign_in"}
    assert out["sign_in"] == "/sso/login?next=/p/sigs/join/blops"
    assert [a["name"] for a in out["alliances"]] == ["Friendly Alliance", "Our Alliance"]
    text = str(out)
    for secret in ("Vetter", "Friendly Pilot", "Blops Vetters", "Blops Candidate"):
        assert secret not in text
    assert client.get("/api/public/p/sigs/program/unknown").status_code == 404
    Program.objects.filter(slug="blops").update(link_enabled=False)
    assert client.get("/api/public/p/sigs/program/blops").status_code == 404


def test_public_requirements_toggle(world, client):
    program = world["program"]
    program.requirements = {"match": "all", "rules": [{"type": "sigs_character_age", "params": {"days": 365, "scope": "main"}, "negate": False}]}
    program.save()
    assert "365 days" in client.get("/api/public/p/sigs/program/blops").json()["requirements"]
    Program.objects.filter(pk=program.pk).update(show_requirements_public=False)
    assert client.get("/api/public/p/sigs/program/blops").json()["requirements"] is None


def test_hidden_requirements_stay_hidden_from_people_who_may_not_ask(world, api_client):
    program = world["program"]
    program.requirements = {"match": "all", "rules": [{"type": "sigs_character_age", "params": {"days": 365, "scope": "main"}, "negate": False}]}
    program.show_requirements_public = False
    program.save()
    # Anyone with an EVE character can sign in: a pilot outside the coalition mustn't learn them from the join page.
    hostile = perms(make_user(90008000, "Hostile Pilot", corporation=world["corp_strangers"], member=False), "request")
    api_client.force_login(hostile)
    out = api_client.call("get", "/api/p/sigs/join/blops").json()
    assert out["state"] == "not_eligible" and out["program"]["requirements"] is None
    assert "365" not in str(out)
    # Someone who may ask sees them, as their checklist.
    api_client.force_login(world["candidate"])
    out = api_client.call("get", "/api/p/sigs/join/blops").json()
    assert out["state"] == "form" and "365 days" in out["program"]["requirements"]


def test_public_lookups_are_rate_limited(world, client):
    from conduit_sigs import public_api

    for _ in range(public_api.LOOKUP_LIMIT):
        client.get("/api/public/p/sigs/program/nope")
    assert client.get("/api/public/p/sigs/program/blops").status_code == 429


# --- invite only, events, rule -------------------------------------------------------------------------------------


def test_invite_only(world, api_client):
    program, cand, vera = world["program"], world["candidate"], world["vetters"][0]
    program.invite_only = True
    program.save()
    with pytest.raises(services.SigError, match="invite only"):
        services.ask(cand, program, answers())
    api_client.force_login(vera)
    people = api_client.call("get", f"/api/p/sigs/programs/{program.pk}/people?q=friendly").json()
    assert people[0]["name"] == "Friendly Pilot"
    out = api_client.call("post", f"/api/p/sigs/programs/{program.pk}/invite", {"user_id": cand.pk}).json()
    assert out["invited"] is True
    assert Notification.objects.filter(user=cand, title="You've been invited to Black Ops SIG").exists()
    api_client.force_login(cand)
    mine = api_client.call("get", f"/api/p/sigs/requests/{out['id']}").json()
    assert mine["needs_answers"] is True and "opened_by" not in mine
    assert api_client.call("put", f"/api/p/sigs/requests/{out['id']}/answers", {"answers": answers()}).json()["needs_answers"] is False


def test_an_invite_opens_no_sheets_until_the_candidate_takes_part(world, api_client):
    """A vetter could otherwise read anyone's sheets in the coalition (our own members' too) by opening a request
    for them."""
    program, vera = world["program"], world["vetters"][0]
    member = make_user(90008100, "Our Director", corporation=world["corp_ours"])
    char = member.main_character
    req = services.invite(program, member, vera)
    assert req.is_open and not can_view(vera, char)
    services.save_answers(req, member, answers())
    assert can_view(vera, char)
    assert req.messages.filter(author=member, event=services.TOOK_PART).count() == 1
    services.save_answers(req, member, answers())
    assert req.messages.filter(author=member).count() == 1
    # Writing to the vetters counts too.
    other = make_user(90008101, "Our Pilot", corporation=world["corp_ours"])
    req2 = services.invite(program, other, vera)
    assert not can_view(vera, other.main_character)
    services.message(req2, other, "Happy to be vetted", False)
    assert can_view(vera, other.main_character)
    # A request they asked for themselves opens them at once, as before.
    services.ask(world["candidate"], program, answers())
    assert can_view(vera, world["candidate"].main_character)


def test_group_rule_and_events_registered(world):
    from conduit.access import rules

    cand = world["candidate"]
    rule = {"match": "all", "rules": [{"type": "sigs_vetted", "params": {"program": str(world["program"].pk), "probation": False}}]}
    assert not rules.evaluate_ruleset(cand, rule)
    _vetted(world, cand)
    assert rules.evaluate_ruleset(cand, rule)
    for name in ("sigs.requested", "sigs.decided", "sigs.revet_due"):
        assert bus.EVENT_TYPES[name].private
    assert bus.EVENT_TYPES["sigs.requested"].alert and bus.EVENT_TYPES["sigs.requested"].manage == "sigs.manage_programs"


# --- privacy of invites, group requirements, blacklist history, search ---------------------------------------------


def test_an_invite_shares_nothing_until_they_take_part(world, api_client):
    """A vetter (here one from another coalition alliance) inviting someone learns their main's name and corporation,
    nothing more: no alts, checks, requirements or earlier requests, and the person isn't put in the Candidate group
    or voted on until they take part."""
    program, vera = world["program"], world["vetters"][0]
    vera.groups.clear()
    foreign = perms(make_user(90001500, "Foreign Vetter", corporation=world["corp_friends"], member=False), "vet")
    foreign.groups.add(world["groups"]["Blops Vetters"])
    member = make_user(90008100, "Our Director", corporation=world["corp_ours"])
    Character.objects.create(id=90008101, name="Secret Cyno Alt", owner_hash="h-alt", user=member,
                             corporation=world["corp_ours"], alliance=world["ours"])
    api_client.force_login(foreign)
    out = api_client.call("post", f"/api/p/sigs/programs/{program.pk}/invite", {"user_id": member.pk}).json()
    assert out["took_part"] is False
    assert out["user"]["name"] == "Our Director" and out["user"]["corporation"] == "Our Corp"
    for hidden in ("characters", "checks", "checks_at", "requirements", "history"):
        assert hidden not in out
    assert "Secret Cyno Alt" not in str(out)
    req = Request.objects.get(pk=out["id"])
    assert req.checks == {} and req.checks_at is None
    assert not member.groups.filter(name="Blops Candidate").exists()
    assert "takes part" in out["vote_refusal"]
    assert api_client.call("post", f"/api/p/sigs/requests/{req.pk}/vote", {"choice": "approve"}).status_code == 403
    assert api_client.call("post", f"/api/p/sigs/requests/{req.pk}/checks").status_code == 400
    assert api_client.call("get", f"/api/p/sigs/requests/{req.pk}/checks/blacklist").status_code == 404
    # The vetters' queue search finds them by their main only.
    assert [i["id"] for i in api_client.call("get", "/api/p/sigs/queue?q=Our%20Director").json()["items"]] == [req.pk]
    assert api_client.call("get", "/api/p/sigs/queue?q=Cyno").json()["items"] == []
    # They answer: now they're a candidate, the checks run and the vetters see the request in full.
    services.save_answers(Request.objects.get(pk=req.pk), member, answers())
    assert member.groups.filter(name="Blops Candidate").exists()
    full = api_client.call("get", f"/api/p/sigs/requests/{req.pk}").json()
    assert full["took_part"] is True and full["checks"]["account"]["characters"] == 2
    assert "Secret Cyno Alt" in {c["name"] for c in full["characters"]}
    assert "vote_refusal" in full and not full["vote_refusal"]
    assert [i["id"] for i in api_client.call("get", "/api/p/sigs/queue?q=Cyno").json()["items"]] == [req.pk]


def test_finding_people_stays_inside_the_coalition(world, api_client):
    program, vera = world["program"], world["vetters"][0]
    make_user(90009000, "Hostile Pilot", corporation=world["corp_strangers"])
    make_user(90009001, "Pilot Friendly", corporation=world["corp_friends"], member=False)
    api_client.force_login(vera)
    names = [p["name"] for p in api_client.call("get", f"/api/p/sigs/programs/{program.pk}/people?q=pilot").json()]
    assert "Hostile Pilot" not in names and {"Friendly Pilot", "Pilot Friendly"} <= set(names)


def test_queue_search_does_not_say_who_owns_an_alt(world, api_client):
    """Characters are shown only while a request is open, so the search matches other characters' names only then."""
    cand = world["candidate"]
    Character.objects.create(id=90002001, name="Their Cyno Alt", owner_hash="h-ca", user=cand)
    req = services.ask(cand, world["program"], answers())
    api_client.force_login(world["vetters"][0])
    assert [i["id"] for i in api_client.call("get", "/api/p/sigs/queue?status=open&q=Cyno").json()["items"]] == [req.pk]
    services.withdraw(cand, req)
    assert api_client.call("get", "/api/p/sigs/queue?status=withdrawn&q=Cyno").json()["items"] == []
    assert [i["id"] for i in api_client.call("get", "/api/p/sigs/queue?status=withdrawn&q=Friendly").json()["items"]] == [req.pk]


def test_stage_groups_keep_their_requirements(world):
    """Approving doesn't put someone in a stage group whose own requirements they don't meet: it's skipped and the
    vetters are told, like the other refusals."""
    profile, _ = GroupProfile.objects.get_or_create(group=world["groups"]["Blops Vetted"])
    profile.requirements = {"match": "all", "rules": [{"type": "total_sp", "params": {"sp": 100_000_000, "scope": "main"}}]}
    profile.save()
    cand = world["candidate"]
    req = approve(services.ask(cand, world["program"], answers()), world["vetters"])
    assert req.status == Request.Status.APPROVED
    assert not cand.groups.filter(name="Blops Vetted").exists()
    assert req.messages.filter(internal=True, text__contains="don't meet the group's requirements").exists()


def test_blacklist_check_remembers_an_unlinked_alt(world, monkeypatch):
    """An alt that matched the blacklist when it was linked and was unlinked before asking still shows, as long as
    the match isn't dealt with."""
    from conduit_blacklist import services as bl
    from conduit_blacklist import tasks as bl_tasks
    from conduit_blacklist.models import Entry, Match

    monkeypatch.setattr(bl_tasks.check_entry, "delay", lambda *a, **k: None)
    set_enabled("blacklist", True)
    cand = world["candidate"]
    alt = Character.objects.create(id=90002001, name="Known Spy", owner_hash="h-spy", user=cand)
    Entry.objects.create(kind="character", eve_id=alt.pk, name=alt.name, severity="banned", reason="awoxed us")
    assert len(bl.check_user(cand.pk, "linked")) == 1
    alt.delete()
    req = services.ask(cand, world["program"], answers())
    assert req.checks["blacklist"]["matches"] == 1 and req.checks["blacklist"]["banned"] == 1
    assert req.checks["blacklist"]["items"][0]["character"] == "Known Spy"
    Match.objects.update(resolved_at=timezone.now())
    services.rerun_checks(req, world["vetters"][0])
    assert req.checks["blacklist"]["matches"] == 0
