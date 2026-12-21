"""Recruitment: applying, the review queue, notes and messages, sheet access and accepting into groups."""

from datetime import timedelta

import pytest
from django.core.cache import cache
from django.contrib.auth.models import Group, Permission
from django.utils import timezone

from conduit.access.models import GroupProfile
from conduit.accounts.models import Character
from conduit.events import bus
from conduit.notify.models import Notification
from conduit.plugins.services import set_enabled, sync_installed
from conduit.sheet.access import can_view
from conduit_recruitment import services
from conduit_recruitment.models import Application, Form
from tests.conftest import make_user

QUESTIONS = [
    {"id": "why", "label": "Why do you want to join?", "kind": "long", "required": True},
    {"id": "tz", "label": "Time zone", "kind": "choice", "choices": ["EU", "US", "AU"], "required": True},
    {"id": "alts", "label": "Do you have alts?", "kind": "yesno"},
]


@pytest.fixture
def setup(db):
    sync_installed()
    set_enabled("recruit", True)
    members = Group.objects.create(name="Members")
    form = Form.objects.create(name="Join Conduit Industries", questions=QUESTIONS)
    form.accept_groups.add(members)
    recruiter = make_user(90000050, "Recruiter Rae")
    recruiter.user_permissions.add(*Permission.objects.filter(content_type__app_label="recruit"))
    # Putting a group on a form needs a say over who is in it: the recruiter leads Members.
    GroupProfile.objects.get_or_create(group=members)[0].leaders.add(recruiter)
    applicant = make_user(90000060, "Hopeful Pilot", member=False)  # applicants are guests; Recruitment is open to them
    return form, recruiter, applicant, members


def answers(**extra):
    return {"why": "Good people", "tz": "EU", "alts": True, **extra}


def test_apply_notifies_recruiters_and_announces(setup, api_client, monkeypatch):
    form, recruiter, applicant, _ = setup
    emitted = []
    monkeypatch.setattr(bus, "emit", lambda name, **kw: emitted.append(name))
    api_client.force_login(applicant)
    me = api_client.call("get", "/api/p/recruit/me").json()
    assert [f["name"] for f in me["forms"]] == ["Join Conduit Industries"] and me["current"] is None

    bad = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": {"tz": "EU"}})
    assert bad.status_code == 400 and "Why do you want to join" in bad.json()["detail"]
    bad = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers(tz="Mars")})
    assert "Pick one of the choices" in bad.json()["detail"]

    ok = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()})
    assert ok.status_code == 200 and ok.json()["status"] == "new"
    assert "characters" not in ok.json()  # applicants don't get the recruiter's view
    assert Notification.objects.filter(user=recruiter, title="New application from Hopeful Pilot").exists()
    assert "recruit.application_submitted" in emitted
    again = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()})
    assert "already have an application" in again.json()["detail"]


def test_recruiters_see_the_queue_and_sheets_only_while_open(setup, api_client):
    form, recruiter, applicant, _ = setup
    stranger = make_user(90000070, "Stranger")
    char = applicant.main_character
    assert not can_view(recruiter, char)
    app = services.apply(applicant, form, answers())
    assert can_view(recruiter, char) and not can_view(stranger, char)

    api_client.force_login(recruiter)
    queue = api_client.call("get", "/api/p/recruit/applications").json()
    assert queue["counts"]["new"] == 1 and queue["items"][0]["user"]["name"] == "Hopeful Pilot"
    detail = api_client.call("get", f"/api/p/recruit/applications/{app.pk}").json()
    assert detail["characters"][0]["name"] == "Hopeful Pilot" and detail["questions"][1]["answer"] == "EU"
    assert api_client.call("get", f"/api/characters/{char.pk}").status_code == 200

    api_client.call("post", f"/api/p/recruit/applications/{app.pk}/decide", {"accept": False, "message": "Not right now"})
    assert not can_view(recruiter, char)
    api_client.force_login(stranger)
    assert api_client.call("get", "/api/p/recruit/applications").status_code == 403
    assert api_client.call("get", f"/api/p/recruit/applications/{app.pk}").status_code == 404


def test_internal_notes_stay_internal(setup, api_client):
    form, recruiter, applicant, _ = setup
    app = services.apply(applicant, form, answers())
    api_client.force_login(recruiter)
    api_client.call("post", f"/api/p/recruit/applications/{app.pk}/claim")
    api_client.call("post", f"/api/p/recruit/applications/{app.pk}/comments", {"text": "Checked killboard, fine", "internal": True})
    api_client.call("post", f"/api/p/recruit/applications/{app.pk}/comments", {"text": "When can you do a voice chat?"})
    assert Notification.objects.filter(user=applicant, title="A recruiter wrote to you").count() == 1

    api_client.force_login(applicant)
    seen = api_client.call("get", "/api/p/recruit/me").json()["current"]
    assert seen["status"] == "review" and seen["reviewer"] == "Recruiter Rae"
    assert [c["text"] for c in seen["comments"]] == ["When can you do a voice chat?"]
    api_client.call("post", f"/api/p/recruit/applications/{app.pk}/comments", {"text": "Tonight works", "internal": True})
    assert Notification.objects.filter(user=recruiter, title="Hopeful Pilot wrote on their application").exists()
    assert not app.comments.get(text="Tonight works").internal  # applicants can't write internal notes


def test_accepting_adds_the_groups(setup, api_client):
    form, recruiter, applicant, members = setup
    app = services.apply(applicant, form, answers())
    api_client.force_login(recruiter)
    out = api_client.call("post", f"/api/p/recruit/applications/{app.pk}/decide", {"accept": True, "message": "Welcome!"}).json()
    assert out["status"] == "accepted"
    assert applicant.groups.filter(pk=members.pk).exists()
    assert Notification.objects.get(user=applicant, title__startswith="Welcome aboard").body == "Welcome!"
    assert api_client.call("post", f"/api/p/recruit/applications/{app.pk}/decide", {"accept": False}).status_code == 400


def test_a_second_decision_on_a_stale_copy_fails(setup):
    """Two recruiters (or the applicant withdrawing) acting at once each hold a copy loaded while it was open; only
    the first gets through."""
    form, recruiter, applicant, members = setup
    app = services.apply(applicant, form, answers())
    first, second, mine = (Application.objects.get(pk=app.pk) for _ in range(3))
    services.decide(first, recruiter, True)
    with pytest.raises(services.RecruitError, match="already closed"):
        services.decide(second, recruiter, False)
    with pytest.raises(services.RecruitError, match="already closed"):
        services.withdraw(applicant, mine)
    with pytest.raises(services.RecruitError, match="closed"):
        services.claim(Application.objects.get(pk=app.pk), recruiter)
    assert Application.objects.get(pk=app.pk).status == Application.Status.ACCEPTED

    other = services.apply(make_user(90000081, "Second Hopeful", member=False), form, answers())
    stale = Application.objects.get(pk=other.pk)
    services.withdraw(other.user, Application.objects.get(pk=other.pk))
    with pytest.raises(services.RecruitError, match="already closed"):
        services.decide(stale, recruiter, True)
    assert not other.user.groups.filter(pk=members.pk).exists()


def test_withdraw_and_reapply(setup, api_client):
    form, _, applicant, _ = setup
    api_client.force_login(applicant)
    app = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()}).json()
    assert api_client.call("post", f"/api/p/recruit/applications/{app['id']}/withdraw").json()["status"] == "withdrawn"
    me = api_client.call("get", "/api/p/recruit/me").json()
    assert me["current"] is None and me["past"][0]["status"] == "withdrawn"
    # Not straight away: every application tells the recruiters (and may ping Discord).
    again = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()})
    assert again.status_code == 429 and "apply again in" in again.json()["detail"]
    Application.objects.update(decided_at=timezone.now() - services.REAPPLY_AFTER - timedelta(minutes=1))
    assert api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()}).status_code == 200


def test_rejected_applicants_wait_before_applying_again(setup, api_client):
    form, recruiter, applicant, _ = setup
    app = services.apply(applicant, form, answers())
    services.decide(app, recruiter, False)
    with pytest.raises(services.RecruitError, match="apply again in"):
        services.apply(applicant, form, answers())
    assert Notification.objects.filter(user=recruiter, title__startswith="New application").count() == 1


def test_applicants_cant_flood_the_recruiters_with_messages(setup, api_client):
    form, recruiter, applicant, _ = setup
    app = services.apply(applicant, form, answers())
    api_client.force_login(applicant)
    for i in range(services.MAX_MESSAGES):
        assert api_client.call("post", f"/api/p/recruit/applications/{app.pk}/comments", {"text": f"hello {i}"}).status_code == 200
    before = Notification.objects.count()
    resp = api_client.call("post", f"/api/p/recruit/applications/{app.pk}/comments", {"text": "one more"})
    assert resp.status_code == 429 and Notification.objects.count() == before
    # Recruiters aren't held back, and a while later the applicant can write again.
    api_client.force_login(recruiter)
    assert api_client.call("post", f"/api/p/recruit/applications/{app.pk}/comments", {"text": "noted"}).status_code == 200
    app.comments.update(created_at=timezone.now() - services.MESSAGES_PER - timedelta(minutes=1))
    api_client.force_login(applicant)
    assert api_client.call("post", f"/api/p/recruit/applications/{app.pk}/comments", {"text": "thanks"}).status_code == 200


def test_form_groups_follow_the_groups_own_rules(setup, api_client):
    """Accepting mustn't get anyone into a group the core's own "add member" would refuse them."""
    from conduit.access.models import State

    form, recruiter, applicant, members = setup
    capitals = Group.objects.create(name="Capital pilots")
    smart = Group.objects.create(name="Smart")
    GroupProfile.objects.create(group=smart, auto=True).leaders.add(recruiter)
    api_client.force_login(recruiter)
    body = {"name": "Sneaky", "questions": QUESTIONS, "accept_groups": [members.pk, capitals.pk]}
    # Not a group the form manager has a say over.
    resp = api_client.call("put", f"/api/p/recruit/forms/{form.pk}", body)
    assert resp.status_code == 403 and "Capital pilots" in resp.json()["detail"]
    # A smart group's members come from its rules, whoever asks.
    resp = api_client.call("put", f"/api/p/recruit/forms/{form.pk}", {**body, "accept_groups": [smart.pk]})
    assert resp.status_code == 400 and "smart group" in resp.json()["detail"]
    # Groups someone else put on the form stay when a form manager changes something else.
    profile = GroupProfile.objects.create(group=capitals)
    profile.allowed_states.add(State.objects.get(name="Test Member"))
    form.accept_groups.add(capitals)
    assert api_client.call("put", f"/api/p/recruit/forms/{form.pk}", {**body, "name": "Renamed"}).status_code == 200
    # Accepting a guest: Members takes them, Capital pilots only takes members, so that one is left out and said so.
    app = services.apply(applicant, form, answers())
    out = api_client.call("post", f"/api/p/recruit/applications/{app.pk}/decide", {"accept": True}).json()
    assert out["status"] == "accepted"
    assert set(applicant.groups.values_list("name", flat=True)) == {"Members"}
    assert out["groups_skipped"] == [{"group": "Capital pilots", "reason": "their state isn't allowed in this group"}]
    note = [c for c in out["comments"] if c["internal"] and "Capital pilots" in c["text"]]
    assert note
    api_client.force_login(applicant)
    mine = api_client.call("get", f"/api/p/recruit/applications/{app.pk}").json()
    assert "groups_skipped" not in mine and not [c for c in mine["comments"] if "Capital pilots" in c["text"]]


def test_accepting_keeps_the_groups_own_requirements(setup, api_client):
    """A recruiter (who doesn't manage access) can't put someone into a group whose requirements they don't meet:
    the group is skipped and said so, like a leader adding them would be refused."""
    form, recruiter, applicant, members = setup
    profile = GroupProfile.objects.get(group=members)
    profile.requirements = {"match": "all", "rules": [{"type": "total_sp", "params": {"sp": 100_000_000, "scope": "main"}}]}
    profile.save()
    app = services.apply(applicant, form, answers())
    api_client.force_login(recruiter)
    out = api_client.call("post", f"/api/p/recruit/applications/{app.pk}/decide", {"accept": True}).json()
    assert out["status"] == "accepted"
    assert not applicant.groups.filter(pk=members.pk).exists()
    assert out["groups_skipped"][0]["group"] == "Members"
    assert "don't meet the group's requirements" in out["groups_skipped"][0]["reason"]


def test_queue_search_does_not_say_who_owns_an_alt(setup, api_client):
    """Characters are only shown while an application is open, so the search matches other characters' names only then."""
    form, recruiter, applicant, members = setup
    Character.objects.create(id=90000061, name="Their Cyno Alt", owner_hash="h-ca", user=applicant)
    app = services.apply(applicant, form, answers())
    api_client.force_login(recruiter)

    def found(q, status="open"):
        return [i["id"] for i in api_client.call("get", f"/api/p/recruit/applications?status={status}&q={q}").json()["items"]]

    assert found("Cyno") == [app.pk]
    services.decide(app, recruiter, False)
    assert found("Cyno", "rejected") == []
    assert found("Hopeful", "rejected") == [app.pk]


def test_recruiters_dont_claim_their_own_application(setup, api_client):
    form, recruiter, _, _ = setup
    app = services.apply(recruiter, form, answers())
    api_client.force_login(recruiter)
    assert api_client.call("post", f"/api/p/recruit/applications/{app.pk}/claim").status_code == 403
    assert Application.objects.get(pk=app.pk).reviewer is None


def test_forms_are_checked(setup, api_client):
    _, recruiter, _, members = setup
    api_client.force_login(recruiter)
    bad = api_client.call("post", "/api/p/recruit/forms", {"name": "X", "questions": [{"label": "Pick", "kind": "choice", "choices": ["only"]}]})
    assert "at least two choices" in bad.json()["detail"]
    ok = api_client.call("post", "/api/p/recruit/forms", {"name": "Blues", "questions": [{"label": "Who sent you?"}], "accept_groups": [members.pk]}).json()
    assert ok["questions"][0]["id"] and ok["accept_groups"] == [{"id": members.pk, "name": "Members"}]
    form = Form.objects.get(name="Join Conduit Industries")
    services.apply(make_user(90000080, "Another"), form, answers())
    assert "close it instead" in api_client.call("delete", f"/api/p/recruit/forms/{form.pk}").json()["detail"]
    assert api_client.call("delete", f"/api/p/recruit/forms/{ok['id']}").json()["ok"]
    assert Application.objects.count() == 1


@pytest.fixture
def discord_on(db, monkeypatch):
    """The Discord plugin on and set up; ``on_server`` holds the Discord ids the bot finds on the server."""
    from conduit_discord import discord_api
    from conduit_discord.models import DiscordSettings

    set_enabled("discord", True)
    DiscordSettings.objects.update_or_create(pk=1, defaults={"client_id": "1", "client_secret": "s", "bot_token": "t", "guild_id": "9"})
    on_server: set[str] = set()
    monkeypatch.setattr(discord_api, "member", lambda token, guild, uid: {"user": {"id": uid}} if uid in on_server else None)
    return on_server


def require_discord(api_client, recruiter, on=True):
    recruiter.user_permissions.add(Permission.objects.get(codename="manage_forms"))
    api_client.force_login(recruiter)
    resp = api_client.call("put", "/api/p/recruit/settings", {"require_discord": on})
    assert resp.status_code == 200, resp.content
    return resp.json()


def test_require_discord_is_off_by_default(setup, discord_on, api_client):
    form, _, applicant, _ = setup
    api_client.force_login(applicant)
    assert api_client.call("get", "/api/p/recruit/me").json()["discord"] is None
    assert api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()}).status_code == 200


def test_applying_needs_discord_linked_and_on_the_server(setup, discord_on, api_client):
    from conduit_discord.models import DiscordAccount

    form, recruiter, applicant, _ = setup
    out = require_discord(api_client, recruiter)
    assert out == {"require_discord": True, "discord_plugin": {"installed": True, "enabled": True, "configured": True}}
    api_client.force_login(applicant)
    me = api_client.call("get", "/api/p/recruit/me").json()
    assert me["discord"] == {"linked": False, "username": None, "on_server": False, "error": "", "ok": False}
    resp = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()})
    assert resp.status_code == 403 and "Link your Discord" in resp.json()["detail"]

    DiscordAccount.objects.create(user=applicant, discord_id="555", username="hopeful")
    resp = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()})
    assert resp.status_code == 403 and "Join our Discord server" in resp.json()["detail"]

    discord_on.add("555")
    # The page keeps Discord's answer for a few seconds (reloading it mustn't make the bot call Discord each time)...
    assert not api_client.call("get", "/api/p/recruit/me").json()["discord"]["ok"]
    cache.clear()
    assert api_client.call("get", "/api/p/recruit/me").json()["discord"]["ok"]
    # ...but applying always asks Discord.
    assert api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()}).status_code == 200


def test_not_checked_while_the_discord_plugin_is_off(setup, discord_on, api_client):
    form, recruiter, applicant, _ = setup
    require_discord(api_client, recruiter)
    set_enabled("discord", False)
    api_client.force_login(recruiter)
    plugin = api_client.call("get", "/api/p/recruit/settings").json()["discord_plugin"]
    assert plugin == {"installed": True, "enabled": False, "configured": False}
    api_client.force_login(applicant)
    assert api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()}).status_code == 200


def test_cant_turn_on_without_the_discord_plugin_installed(setup, api_client, monkeypatch):
    from conduit.plugins import registry

    _, recruiter, _, _ = setup
    installed = {k: v for k, v in registry.installed().items() if k != "discord"}
    monkeypatch.setattr(registry, "installed", lambda: installed)
    recruiter.user_permissions.add(Permission.objects.get(codename="manage_forms"))
    api_client.force_login(recruiter)
    resp = api_client.call("put", "/api/p/recruit/settings", {"require_discord": True})
    assert resp.status_code == 400 and "Install the Discord plugin" in resp.json()["detail"]


def test_only_form_managers_change_settings(setup, api_client):
    _, _, applicant, _ = setup
    api_client.force_login(applicant)
    assert api_client.call("get", "/api/p/recruit/settings").status_code == 403
    assert api_client.call("put", "/api/p/recruit/settings", {"require_discord": True}).status_code == 403


def test_discord_outage_blocks_with_a_retry_message(setup, discord_on, api_client, monkeypatch):
    from conduit_discord import discord_api
    from conduit_discord.models import DiscordAccount

    def down(*a):
        raise discord_api.DiscordError(502, "Bad gateway")

    form, recruiter, applicant, _ = setup
    require_discord(api_client, recruiter)
    DiscordAccount.objects.create(user=applicant, discord_id="555", username="hopeful")
    monkeypatch.setattr(discord_api, "member", down)
    api_client.force_login(applicant)
    resp = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers()})
    assert resp.status_code == 503 and "try again" in resp.json()["detail"]


def _admin_group():
    admins = Group.objects.create(name="Admins")
    admins.permissions.add(Permission.objects.get(content_type__app_label="site", codename="manage_access"))
    return admins


def test_only_administrators_can_make_recruits_administrators(setup, api_client):
    """A form that accepts into a group with administrator permissions would let a recruiter make their own alt an admin."""
    form, recruiter, applicant, members = setup
    admins = _admin_group()
    api_client.force_login(recruiter)  # manages forms and reviews, but doesn't manage access
    body = {"name": "Sneaky", "questions": QUESTIONS, "accept_groups": [members.pk, admins.pk]}
    resp = api_client.call("post", "/api/p/recruit/forms", body)
    assert resp.status_code == 403 and "administrator" in resp.json()["detail"]
    assert api_client.call("put", f"/api/p/recruit/forms/{form.pk}", body).status_code == 403
    # Set up earlier by someone else: accepting into it is still refused, and nothing changes.
    form.accept_groups.add(admins)
    app = services.apply(applicant, form, answers())
    resp = api_client.call("post", f"/api/p/recruit/applications/{app.pk}/decide", {"accept": True})
    assert resp.status_code == 403
    applicant.refresh_from_db()
    assert not applicant.groups.exists() and Application.objects.get(pk=app.pk).is_open
    assert not applicant.has_perm("site.manage_access")
    # An administrator may.
    boss = make_user(90000080, "Boss")
    boss.user_permissions.add(*Permission.objects.filter(content_type__app_label="recruit"),
                              Permission.objects.get(content_type__app_label="site", codename="manage_access"))
    api_client.force_login(type(boss).objects.get(pk=boss.pk))
    assert api_client.call("post", f"/api/p/recruit/applications/{app.pk}/decide", {"accept": True}).status_code == 200
    assert set(applicant.groups.values_list("name", flat=True)) == {"Members", "Admins"}


def test_closed_applications_take_no_more_messages_and_hide_live_data(setup, api_client):
    form, recruiter, applicant, _ = setup
    app = services.apply(applicant, form, answers())
    api_client.force_login(recruiter)
    assert api_client.call("get", f"/api/p/recruit/applications/{app.pk}").json()["characters"]
    api_client.force_login(applicant)
    assert api_client.call("post", f"/api/p/recruit/applications/{app.pk}/withdraw").status_code == 200
    before = Notification.objects.count()
    resp = api_client.call("post", f"/api/p/recruit/applications/{app.pk}/comments", {"text": "ping"})
    assert resp.status_code == 400 and "closed" in resp.json()["detail"] and Notification.objects.count() == before
    # Recruiters keep the application, but not a live view of the person's wallet and characters.
    api_client.force_login(recruiter)
    assert api_client.call("get", f"/api/p/recruit/applications/{app.pk}").json()["characters"] == []


def test_applicants_name_a_member_who_referred_them(setup, api_client):
    form, recruiter, applicant, _ = setup
    scout = make_user(90000090, "Scout Sam")
    # Alts aren't searched: that would tell the applicant who owns them.
    Character.objects.create(id=90000091, name="Sam's Alt", owner_hash="hash-90000091", user=scout)
    make_user(90000092, "Sam Guest", member=False)  # guests can't be referrers
    api_client.force_login(applicant)
    hits = api_client.call("get", "/api/p/recruit/referrers?q=sam").json()
    assert [h["name"] for h in hits] == ["Scout Sam"]
    assert api_client.call("get", "/api/p/recruit/referrers?q=sa").json() == []
    # Only for someone who could name a referrer now: not with every form closed, not while an application is open.
    Form.objects.update(open=False)
    assert api_client.call("get", "/api/p/recruit/referrers?q=sam").json() == []
    Form.objects.update(open=True)

    bad = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers(), "referrer_id": applicant.pk})
    assert bad.status_code == 400 and "referred you" in bad.json()["detail"]
    ok = api_client.call("post", "/api/p/recruit/applications", {"form_id": form.pk, "answers": answers(), "referrer_id": scout.pk})
    assert ok.json()["referrer"]["name"] == "Scout Sam"
    app = Application.objects.get(pk=ok.json()["id"])
    assert api_client.call("get", "/api/p/recruit/referrers?q=sam").json() == []

    api_client.force_login(scout)
    stats = api_client.call("get", "/api/p/recruit/referrals").json()
    assert (stats["referred"], stats["recruited"], stats["in_progress"]) == (1, 0, 1)
    services.decide(app, recruiter, True)
    stats = api_client.call("get", "/api/p/recruit/referrals").json()
    assert (stats["referred"], stats["recruited"], stats["in_progress"]) == (1, 1, 0)
    assert stats["referrals"][0]["user"]["name"] == "Hopeful Pilot" and stats["referrals"][0]["status"] == "accepted"


def test_alerts_can_ping_discord():
    assert bus.EVENT_TYPES["recruit.application_submitted"].alert and bus.EVENT_TYPES["recruit.application_submitted"].manage == "recruit.manage_forms"
    assert not bus.EVENT_TYPES["recruit.application_decided"].alert


@pytest.mark.django_db
def test_managers_set_discord_pings(user, api_client):
    from conduit.events.models import EventPing

    user.user_permissions.add(Permission.objects.get(content_type__app_label="recruit", codename="review_applications"))
    user = type(user).objects.get(pk=user.pk)
    api_client.force_login(user)
    assert api_client.call("put", "/api/pings/recruit.application_submitted", {"ping": True}).status_code == 403
    user.user_permissions.add(Permission.objects.get(content_type__app_label="recruit", codename="manage_forms"))
    user = type(user).objects.get(pk=user.pk)  # drop the permission cache
    api_client.force_login(user)
    resp = api_client.call("put", "/api/pings/recruit.application_submitted", {"ping": True, "roles": ["123"]})
    assert resp.status_code == 200 and resp.json()["ping"] is True
    assert EventPing.objects.get(event="recruit.application_submitted").roles == ["123"]
