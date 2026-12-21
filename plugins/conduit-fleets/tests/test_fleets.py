"""Fleets: tracking the in-game fleet, FAT links, manual FATs, attendance and the group rule. ESI is faked."""

from datetime import timedelta

import pytest
from django.contrib.auth.models import Permission
from django.utils import timezone

from conduit.access import rules
from conduit.accounts.models import Character
from conduit.esi.exceptions import EsiError
from conduit.eve.models import EveName
from conduit.plugins.services import set_enabled, sync_installed
from conduit_fleets import services
from conduit_fleets.models import Fat, Fleet
from tests.conftest import make_user

FLEET_ID = 1234567


class FakeEsi:
    def __init__(self):
        self.members = []
        self.role = "fleet_commander"
        self.fail = None
        self.motd = ""
        self.puts = []
        self.put_fail = None

    def put(self, path, body, *, character=None):
        assert path == f"/fleets/{FLEET_ID}"
        if self.put_fail:
            raise EsiError(self.put_fail, "nope")
        self.puts.append(body["motd"])
        self.motd = body["motd"]

    def get(self, path, *, character=None, params=None, cache_response=True):
        if self.fail:
            raise EsiError(self.fail, "nope")

        class R:
            pass

        r = R()
        if path.endswith("/fleet"):
            r.data = {"fleet_id": FLEET_ID, "role": self.role, "squad_id": 1, "wing_id": 1}
        elif path == f"/fleets/{FLEET_ID}/members":
            r.data = self.members
        elif path == f"/fleets/{FLEET_ID}":
            r.data = {"motd": self.motd, "is_free_move": False, "is_registered": False, "is_voice_enabled": False}
        else:
            raise AssertionError(path)
        return r


@pytest.fixture
def esi(monkeypatch):
    fake = FakeEsi()
    monkeypatch.setattr("conduit.esi.client.esi", lambda: fake)
    monkeypatch.setattr(services, "ensure_eve_names", lambda ids: None)
    return fake


@pytest.fixture
def people(db, corp):
    sync_installed()
    set_enabled("fleets", True)
    fc = make_user(90000001, "FC Bob", corporation=corp, scopes="publicData esi-fleets.read_fleet.v1 esi-fleets.write_fleet.v1")
    fc.user_permissions.add(Permission.objects.get(codename="run_fleets"))
    pilot = make_user(90000002, "Pilot One", corporation=corp)
    alt = Character.objects.create(id=90000003, name="Pilot Alt", owner_hash="alt", user=pilot, corporation=corp)
    return {"fc": fc, "pilot": pilot, "alt": alt}


def start(api_client, fc, **body):
    api_client.force_login(fc)
    resp = api_client.call("post", "/api/p/fleets", {"name": "Sunday roam", **body})
    assert resp.status_code == 200, resp.content
    return resp.json()


def test_tracking_gives_everyone_in_fleet_a_fat(people, esi, api_client):
    EveName.objects.create(id=777, name="Blue Friend", category="character")
    esi.members = [{"character_id": 90000002, "ship_type_id": 587, "solar_system_id": 30000142},
                   {"character_id": 777, "ship_type_id": 587, "solar_system_id": 30000142}]
    fleet = start(api_client, people["fc"], track_character=90000001)
    assert fleet["tracking"] and fleet["pilots"] == 2 and "warning" not in fleet
    assert {f["character"]["name"] for f in fleet["fats"]} == {"Pilot One", "Blue Friend"}
    # Next minute: the alt joined; nobody is counted twice.
    esi.members.append({"character_id": 90000003, "ship_type_id": 587, "solar_system_id": 30000142})
    assert services.track_all() == 1 and Fat.objects.count() == 3
    # The in-game fleet is gone: tracking stops and says why.
    esi.fail = 404
    services.track_all()
    f = Fleet.objects.get()
    assert not f.tracking and "ended" in f.tracking_error


def test_tracking_needs_the_fleet_boss(people, esi, api_client):
    esi.role = "squad_member"
    fleet = start(api_client, people["fc"], track_character=90000001)
    assert not fleet["tracking"] and "fleet boss" in fleet["warning"]
    # A character without the fleet scope can't track.
    resp = api_client.call("post", f"/api/p/fleets/{fleet['id']}/track", {"character": 90000002})
    assert resp.status_code == 400


def test_fat_link(people, api_client):
    fleet = start(api_client, people["fc"], link_minutes=30)
    code = fleet["link"]["code"]
    api_client.force_login(people["pilot"])
    info = api_client.call("get", f"/api/p/fleets/fat/{code}").json()
    assert info["open"] and {c["name"] for c in info["characters"]} == {"Pilot One", "Pilot Alt"}
    assert "link" not in info  # pilots don't see the FC's controls
    assert api_client.call("post", f"/api/p/fleets/fat/{code}", {"characters": [90000002, 90000003, 90000001]}).json() == {"added": 2}
    # Someone else's character (the FC's) wasn't added; registering again adds nothing.
    assert api_client.call("post", f"/api/p/fleets/fat/{code}", {"characters": [90000002]}).json() == {"added": 0}
    Fleet.objects.update(link_expires_at=timezone.now() - timedelta(minutes=1))
    assert api_client.call("post", f"/api/p/fleets/fat/{code}", {"characters": [90000002]}).status_code == 400
    # The pilot can see the fleet but not its link or controls.
    detail = api_client.call("get", f"/api/p/fleets/{fleet['id']}").json()
    assert detail["attended"] and detail["link"] is None and not detail["can_edit"]


def test_a_fat_link_without_a_closing_time_closes_after_twelve_hours(people, api_client):
    fleet = start(api_client, people["fc"])
    code = fleet["link"]["code"]
    api_client.force_login(people["pilot"])
    assert api_client.call("get", f"/api/p/fleets/fat/{code}").json()["open"]
    Fleet.objects.update(started_at=timezone.now() - timedelta(hours=13))
    assert not api_client.call("get", f"/api/p/fleets/fat/{code}").json()["open"]
    assert api_client.call("post", f"/api/p/fleets/fat/{code}", {"characters": [90000002]}).status_code == 400
    # A new FAT round opens it again for another twelve hours.
    Fleet.objects.update(round_started_at=timezone.now() - timedelta(hours=1))
    assert api_client.call("post", f"/api/p/fleets/fat/{code}", {"characters": [90000002]}).json() == {"added": 1}


def test_only_fcs_run_fleets(people, api_client):
    api_client.force_login(people["pilot"])
    assert api_client.call("post", "/api/p/fleets", {"name": "Mine"}).status_code == 403
    fleet = start(api_client, people["fc"])
    api_client.force_login(people["pilot"])
    assert api_client.call("post", f"/api/p/fleets/{fleet['id']}/end").status_code == 403
    assert api_client.call("delete", f"/api/p/fleets/{fleet['id']}").status_code == 403


def test_manual_fats_and_ending(people, api_client):
    fleet = start(api_client, people["fc"])
    hits = api_client.call("get", f"/api/p/fleets/{fleet['id']}/candidates?q=pilot").json()
    assert {h["name"] for h in hits} == {"Pilot One", "Pilot Alt"}
    detail = api_client.call("post", f"/api/p/fleets/{fleet['id']}/fats", {"characters": [90000003]}).json()
    assert detail["pilots"] == 1 and detail["fats"][0]["via"] == "manual"
    fat_id = detail["fats"][0]["id"]
    assert api_client.call("delete", f"/api/p/fleets/{fleet['id']}/fats/{fat_id}").json()["pilots"] == 0
    ended = api_client.call("post", f"/api/p/fleets/{fleet['id']}/end").json()
    assert ended["ended_at"] and not ended["link"]["active"]
    assert api_client.call("post", f"/api/p/fleets/{fleet['id']}/end").status_code == 400


def test_fleet_pages_dont_say_who_owns_an_alt(people, api_client):
    """A member reading a fleet is told the owner of a FAT character only for mains and characters whose sheet they may
    open; the people running the fleet see every owner. The FC's character search follows the sheet rules too."""
    fc, pilot, alt = people["fc"], people["pilot"], people["alt"]
    fleet = start(api_client, fc)
    services.record(Fleet.objects.get(pk=fleet["id"]), [(alt.pk, None, None), (pilot.main_character_id, None, None)],
                    Fat.Via.LINK, by=pilot)
    nosy = make_user(90000004, "Nosy Member")
    api_client.force_login(nosy)
    rows = {r["character"]["name"]: r for r in api_client.call("get", f"/api/p/fleets/{fleet['id']}").json()["fats"]}
    assert rows["Pilot Alt"]["member"] is None and rows["Pilot Alt"]["member_hidden"] is True
    assert rows["Pilot One"]["member"]["name"] == "Pilot One"
    # Someone who may read the alt's sheet (here through the corporation permission) is told.
    nosy.user_permissions.add(Permission.objects.get(codename="view_corporation_characters"))
    nosy.main_character.corporation = alt.corporation
    nosy.main_character.save()
    api_client.force_login(type(nosy).objects.get(pk=nosy.pk))
    rows = {r["character"]["name"]: r for r in api_client.call("get", f"/api/p/fleets/{fleet['id']}").json()["fats"]}
    assert rows["Pilot Alt"]["member"]["name"] == "Pilot One"
    # The FC of this fleet sees them all.
    api_client.force_login(fc)
    rows = {r["character"]["name"]: r for r in api_client.call("get", f"/api/p/fleets/{fleet['id']}").json()["fats"]}
    assert rows["Pilot Alt"]["member"]["name"] == "Pilot One"
    # Searching characters to add by hand: the owner only of a main, unless the FC may read the sheet.
    other = make_user(90000005, "Other Pilot")
    Character.objects.create(id=90000006, name="Other Secret", owner_hash="os", user=other)
    hits = {h["name"]: h["member"] for h in api_client.call("get", f"/api/p/fleets/{fleet['id']}/candidates?q=other").json()}
    assert hits == {"Other Pilot": "Other Pilot", "Other Secret": None}


def test_attendance_and_the_group_rule(people, api_client):
    cta = next(t for t in services.fleet_types() if t.name == "CTA")
    roam = next(t for t in services.fleet_types() if t.name == "Roam")
    pilot = people["pilot"]
    for i, (ftype, days_ago) in enumerate([(cta, 2), (cta, 10), (roam, 5), (cta, 60)]):
        f = Fleet.objects.create(name=f"Op {i}", fleet_type=ftype, fc=people["fc"], started_at=timezone.now() - timedelta(days=days_ago))
        services.record(f, [(90000002, None, None), (90000003, None, None)], Fat.Via.LINK)  # main and alt: one fleet
    assert services.fleets_attended(pilot, 30) == 3
    assert services.fleets_attended(pilot, 30, ["CTA"]) == 2

    def rule(**params):
        return rules.evaluate_ruleset(pilot, rules.validate_ruleset({"rules": [{"type": "fleets_attended", "params": params}]}))

    assert rule(count=3, days=30)
    assert not rule(count=4, days=30)
    assert rule(count=3, days=90, types="CTA")
    assert not rule(count=3, days=30, types="CTA, Stratop")
    assert rules.explain_rule({"type": "fleets_attended", "params": {"count": 4, "days": 30, "types": "CTA"}}) == \
        "At least 4 CTA FATs in the last 30 days"

    api_client.force_login(pilot)
    me = api_client.call("get", "/api/p/fleets").json()["me"]
    assert me["counts"] == {"days_30": 3, "days_90": 4, "all": 4}
    assert me["by_type_30"][0] == {"type": "CTA", "count": 2}
    assert api_client.call("get", "/api/p/fleets/stats/members").status_code == 403
    manager = people["fc"]
    manager.user_permissions.add(Permission.objects.get(codename="manage_fleets"))
    api_client.force_login(type(manager).objects.get(pk=manager.pk))
    board = api_client.call("get", "/api/p/fleets/stats/members?days=30").json()["members"]
    assert board[0]["name"] == "Pilot One" and board[0]["fleets"] == 3 and board[0]["characters"] == ["Pilot Alt", "Pilot One"]


def test_managers_cant_track_with_someone_elses_character(people, esi, api_client):
    """Tracking reads ESI with the character's login every minute; only its owner may start that."""
    fc = people["fc"]
    fc.user_permissions.add(Permission.objects.get(codename="manage_fleets"))
    fleet = start(api_client, type(fc).objects.get(pk=fc.pk))
    resp = api_client.call("post", f"/api/p/fleets/{fleet['id']}/track", {"character": 90000002})
    assert resp.status_code == 400 and "your own" in resp.json()["detail"]
    assert not Fleet.objects.get(pk=fleet["id"]).tracking


def test_fats_cant_be_farmed_for_group_rules(people, api_client):
    fc, pilot = people["fc"], people["pilot"]
    # An FC adding their own character by hand to fleets they ran themselves: none of it counts.
    for i in range(3):
        f = Fleet.objects.create(name=f"Solo {i}", fc=fc, created_by=fc)
        services.record(f, [(90000001, None, None)], Fat.Via.MANUAL, by=fc)
    assert services.fleets_attended(fc, 30) == 0
    # Added by someone else, it does; and leadership can require real fleets.
    f = Fleet.objects.create(name="Small gang", fc=fc, created_by=fc)
    services.record(f, [(90000002, None, None)], Fat.Via.MANUAL, by=fc)
    assert services.fleets_attended(pilot, 30) == 1
    assert services.fleets_attended(pilot, 30, min_pilots=2) == 0
    services.record(f, [(90000001, None, None)], Fat.Via.LINK)
    assert services.fleets_attended(pilot, 30, min_pilots=2) == 1

    def rule(**params):
        return rules.evaluate_ruleset(pilot, rules.validate_ruleset({"rules": [{"type": "fleets_attended", "params": params}]}))

    assert rule(count=1, days=30) and not rule(count=1, days=30, min_pilots=3)
    assert rules.explain_rule({"type": "fleets_attended", "params": {"count": 2, "days": 30, "types": "", "min_pilots": 10}}) == \
        "At least 2 FATs in fleets of 10+ pilots in the last 30 days"


def test_only_managers_change_the_type_of_an_ended_fleet(people, api_client):
    fleet = start(api_client, people["fc"])
    cta = next(t for t in services.fleet_types() if t.name == "CTA")
    api_client.call("post", f"/api/p/fleets/{fleet['id']}/end")
    resp = api_client.call("put", f"/api/p/fleets/{fleet['id']}", {"name": "Sunday roam", "fleet_type": cta.pk})
    assert resp.status_code == 403
    # Renaming is still fine.
    assert api_client.call("put", f"/api/p/fleets/{fleet['id']}", {"name": "Sunday roam!"}).status_code == 200


FC_TEXT = '<font size="12" color="#ffffffff">Comms: Mumble, Op channel<br>Doctrine: Ferox</font>'


def test_fat_lines_go_below_the_fcs_motd():
    lines = "<b>--- FATs by EvE Conduit ---</b><br>2 with a FAT: A, B"
    assert services.with_fat_lines("", lines) == lines
    assert services.with_fat_lines("<font></font>", lines) == lines
    once = services.with_fat_lines(FC_TEXT, lines)
    assert once == f"{FC_TEXT}<br><br><br>{lines}"  # two empty lines between
    # Rewriting keeps the same gap, however often it happens.
    assert services.with_fat_lines(services.with_fat_lines(once, lines), lines) == once
    # Next time only our lines change, even after the game client rewrote the MOTD's markup.
    rewritten = once.replace("<br>", "<br/>").replace("<b>", '<font color="#ffffffff"><b>')
    again = services.with_fat_lines(rewritten, "<b>--- FATs by EvE Conduit ---</b><br>3 with a FAT: C, A, B")
    assert again.startswith(FC_TEXT.replace("<br>", "<br/>")) and again.endswith("3 with a FAT: C, A, B") and again.count("FATs by") == 1
    # Switched off: our lines come out, the FC's text stays.
    assert services.with_fat_lines(once, "") == FC_TEXT
    # The client moving our gap inside the FC's closing tag doesn't add to it either.
    moved = FC_TEXT[:-len("</font>")] + "<br><br></font><br>" + lines
    assert services.with_fat_lines(moved, lines) == f"{FC_TEXT}<br><br><br>{lines}"


def test_long_runs_of_breaks_in_the_motd_are_quick():
    """The MOTD comes from the game: thousands of line breaks before (or after) other text mustn't take seconds each
    minute (the old end-anchored regex was quadratic)."""
    import time

    lines = "<b>--- FATs by EvE Conduit ---</b><br>1 pilot so far"
    started = time.monotonic()
    many = "<br>" * 50000 + "x"
    assert services.with_fat_lines(many + "<br>" + lines, lines) == f"{many}<br><br><br>{lines}"
    assert services.with_fat_lines("x" + "<br> " * 50000 + "<br>" + lines, lines) == f"x<br><br><br>{lines}"
    assert time.monotonic() - started < 2


def test_tracking_adds_fat_counts_to_the_motd(people, esi, api_client):
    esi.motd = FC_TEXT
    esi.members = [{"character_id": 90000002, "ship_type_id": 587, "solar_system_id": 30000142}]
    fleet = start(api_client, people["fc"], track_character=90000001, link_minutes=30)
    assert len(esi.puts) == 1 and esi.motd.startswith(FC_TEXT + "<br><br><br><font color=\"#ff00ff00\">")
    assert esi.motd.endswith("Everyone in fleet gets a FAT automatically. 1 pilot so far</font>")
    # Who has a FAT isn't shown, and neither is the FAT link (it can't add anyone to a tracked fleet).
    assert "Pilot One" not in esi.motd and "/p/fleets/fat/" not in esi.motd
    # Nothing new: the MOTD isn't written again.
    services.track_all()
    assert len(esi.puts) == 1
    # The FC changes the MOTD in game, and someone joins: the count goes up, the FC's new text stays.
    esi.motd = esi.motd.replace("Ferox", "Eagle")
    esi.members.append({"character_id": 90000003, "ship_type_id": 587, "solar_system_id": 30000142})
    services.track_all()
    assert "Doctrine: Eagle" in esi.motd and esi.motd.endswith("2 pilots so far</font>") and esi.motd.count("FATs by") == 1
    # A new FAT round starts counting again.
    Fleet.objects.update(round_started_at=timezone.now() - timedelta(hours=1))
    api_client.call("post", f"/api/p/fleets/{fleet['id']}/rounds")
    assert esi.motd.endswith("FAT round 2: 2 pilots so far</font>")
    # Ending the fleet says so in the MOTD, counting each pilot once.
    api_client.call("post", f"/api/p/fleets/{fleet['id']}/end")
    assert esi.motd.startswith(FC_TEXT.replace("Ferox", "Eagle") + "<br><br><br>") and esi.motd.endswith("Fleet ended: 2 pilots got a FAT</font>")


def test_fat_rounds(people, esi, api_client):
    esi.members = [{"character_id": 90000002, "ship_type_id": 587, "solar_system_id": 30000142}]
    fleet = start(api_client, people["fc"], track_character=90000001)
    # Not straight after the last one.
    resp = api_client.call("post", f"/api/p/fleets/{fleet['id']}/rounds")
    assert resp.status_code == 400 and "15 minutes apart" in resp.json()["detail"]
    Fleet.objects.update(started_at=timezone.now() - timedelta(minutes=20))
    detail = api_client.call("post", f"/api/p/fleets/{fleet['id']}/rounds").json()
    # Everyone in the in-game fleet got round 2's FAT straight away; the alt only joins for round 2.
    assert detail["round"] == 2 and detail["fat_count"] == 2 and detail["pilots"] == 1
    esi.members.append({"character_id": 90000003, "ship_type_id": 587, "solar_system_id": 30000142})
    services.track_all()
    detail = api_client.call("get", f"/api/p/fleets/{fleet['id']}").json()
    assert detail["rounds"] == [{"round": 2, "pilots": 2}, {"round": 1, "pilots": 1}] and detail["pilots"] == 2
    assert sum(s["count"] for s in detail["ships"]) in (0, 2)  # one ship per pilot, not per FAT
    # Two FATs for the member (main in both rounds, alt in round 2 counts once with the main), one fleet.
    assert services.fleets_attended(people["pilot"], 30) == 2
    api_client.force_login(people["pilot"])
    me = api_client.call("get", "/api/p/fleets").json()["me"]
    assert me["counts"]["days_30"] == 2 and me["fleets"][0]["fats"] == 2
    assert sorted(me["fleets"][0]["characters"]) == ["Pilot Alt", "Pilot One"]
    listed = api_client.call("get", "/api/p/fleets").json()["fleets"][0]
    assert listed["pilots"] == 2 and listed["round"] == 2


def test_fat_link_on_a_tracked_fleet_only_takes_pilots_in_the_fleet(people, esi, api_client):
    esi.members = [{"character_id": 90000002, "ship_type_id": 587, "solar_system_id": 30000142}]
    fleet = start(api_client, people["fc"], track_character=90000001)
    code = fleet["link"]["code"]
    assert fleet["link"]["tracked_only"]
    api_client.force_login(people["pilot"])
    info = api_client.call("get", f"/api/p/fleets/fat/{code}").json()
    assert info["tracked"] and {c["name"]: (c["registered"], c["allowed"]) for c in info["characters"]} == {
        "Pilot One": (True, True), "Pilot Alt": (False, False)}
    # The alt wasn't in the in-game fleet: it can't be registered, alone or along with the main.
    for ids in ([90000003], [90000002, 90000003]):
        resp = api_client.call("post", f"/api/p/fleets/fat/{code}", {"characters": ids})
        assert resp.status_code == 400 and "Pilot Alt wasn't seen in the in-game fleet" in resp.json()["detail"]
    assert not Fat.objects.filter(character_id=90000003).exists()
    # Seen in round 1 isn't enough for round 2.
    Fleet.objects.update(started_at=timezone.now() - timedelta(minutes=20))
    esi.members = []
    api_client.force_login(people["fc"])
    api_client.call("post", f"/api/p/fleets/{fleet['id']}/rounds")
    api_client.force_login(people["pilot"])
    assert api_client.call("post", f"/api/p/fleets/fat/{code}", {"characters": [90000002]}).status_code == 400


def test_motd_can_be_switched_off(people, esi, api_client):
    esi.motd = FC_TEXT
    fleet = start(api_client, people["fc"], track_character=90000001, motd=False)
    assert esi.puts == [] and not fleet["tracking_info"]["motd"]
    detail = api_client.call("post", f"/api/p/fleets/{fleet['id']}/motd", {"on": True}).json()
    assert detail["tracking_info"]["motd"] and esi.motd.endswith("0 pilots so far</font>")
    api_client.call("post", f"/api/p/fleets/{fleet['id']}/motd", {"on": False})
    assert esi.motd == FC_TEXT


def test_motd_needs_the_scope_and_says_why_it_failed(people, esi, api_client):
    token = Character.objects.get(pk=90000001).token
    token.scopes = "publicData esi-fleets.read_fleet.v1"
    token.save()
    fleet = start(api_client, people["fc"], track_character=90000001)
    assert fleet["tracking"] and esi.puts == [] and "log in with it again" in fleet["tracking_info"]["motd_error"]
    token.scopes += " esi-fleets.write_fleet.v1"
    token.save()
    esi.put_fail = 403
    services.track_all()
    assert "no longer the fleet boss" in Fleet.objects.get().motd_error
    # Not retried every minute while nothing changed.
    esi.put_fail = None
    services.track_all()
    assert esi.puts == []


def test_alerts_can_ping_discord():
    from conduit.events import bus

    assert bus.EVENT_TYPES["fleets.created"].alert and bus.EVENT_TYPES["fleets.created"].manage == "fleets.manage_fleets"
    assert not bus.EVENT_TYPES["fleets.ended"].alert


@pytest.mark.django_db
def test_managers_set_discord_pings(user, api_client):
    from conduit.events.models import EventPing

    user.user_permissions.add(Permission.objects.get(content_type__app_label="fleets", codename="run_fleets"))
    user = type(user).objects.get(pk=user.pk)
    api_client.force_login(user)
    assert api_client.call("put", "/api/pings/fleets.created", {"ping": True}).status_code == 403
    user.user_permissions.add(Permission.objects.get(content_type__app_label="fleets", codename="manage_fleets"))
    user = type(user).objects.get(pk=user.pk)  # drop the permission cache
    api_client.force_login(user)
    resp = api_client.call("put", "/api/pings/fleets.created", {"ping": True, "roles": ["123"]})
    assert resp.status_code == 200 and resp.json()["ping"] is True
    assert EventPing.objects.get(event="fleets.created").roles == ["123"]


def test_one_in_game_fleet_is_tracked_by_one_fleet(people, esi, api_client):
    """Tracking the same in-game fleet from several fleets would give every pilot a FAT per fleet."""
    esi.members = [{"character_id": 90000002, "ship_type_id": 587, "solar_system_id": 30000142}]
    first = start(api_client, people["fc"], track_character=90000001)
    assert first["tracking"]
    second = start(api_client, people["fc"], track_character=90000001)
    assert not second["tracking"] and "already tracked" in second["warning"]
    assert Fat.objects.filter(character_id=90000002).count() == 1
    resp = api_client.call("post", f"/api/p/fleets/{second['id']}/track", {"character": 90000001})
    assert resp.status_code == 400 and "already tracked" in resp.json()["detail"]
    # Once the first fleet has ended, the in-game fleet can be tracked again.
    api_client.call("post", f"/api/p/fleets/{first['id']}/end")
    assert api_client.call("post", f"/api/p/fleets/{second['id']}/track", {"character": 90000001}).status_code == 200


def test_fats_from_your_own_fleets_link_dont_count(people, api_client):
    """An FC registering on their own fleet's FAT link is the same as adding themselves by hand."""
    fc, pilot = people["fc"], people["pilot"]
    fleet = start(api_client, fc)
    code = fleet["link"]["code"]
    assert api_client.call("post", f"/api/p/fleets/fat/{code}", {"characters": [90000001]}).json() == {"added": 1}
    api_client.call("post", f"/api/p/fleets/{fleet['id']}/fats", {"characters": [90000002]})
    api_client.force_login(pilot)
    assert api_client.call("post", f"/api/p/fleets/fat/{code}", {"characters": [90000003]}).json() == {"added": 1}
    assert services.fleets_attended(fc, 30) == 0 and services.fleets_attended(pilot, 30) == 1
    # The leaderboard and its CSV leave them out too.
    assert [(m["name"], m["fats"]) for m in services.leaderboard(30)] == [("Pilot One", 1)]
    # A FAT by hand from the FC for the FC's own character doesn't show either.
    api_client.force_login(fc)
    other = start(api_client, fc)
    api_client.call("post", f"/api/p/fleets/{other['id']}/fats", {"characters": [90000001]})
    assert [(m["name"], m["fats"]) for m in services.leaderboard(30)] == [("Pilot One", 1)]


def test_only_the_tracking_characters_owner_switches_the_motd_on(people, esi, api_client):
    """The MOTD is written with the FC's login: a fleet manager can take the lines out, not put them in."""
    fleet = start(api_client, people["fc"], track_character=90000001, motd=False)
    manager = make_user(90000009, "Manager Mo")
    manager.user_permissions.add(Permission.objects.get(codename="manage_fleets"))
    api_client.force_login(manager)
    resp = api_client.call("post", f"/api/p/fleets/{fleet['id']}/motd", {"on": True})
    assert resp.status_code == 403 and not esi.puts and not Fleet.objects.get(pk=fleet["id"]).motd
    assert api_client.call("post", f"/api/p/fleets/{fleet['id']}/motd", {"on": False}).status_code == 200
    api_client.force_login(people["fc"])
    assert api_client.call("post", f"/api/p/fleets/{fleet['id']}/motd", {"on": True}).status_code == 200 and esi.puts
