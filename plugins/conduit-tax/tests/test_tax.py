"""Corp tax: attributing journal entries to members, the extra tax, closing months, payments and reminders."""

from datetime import UTC, datetime, time, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from conduit.access.rules import RULE_TYPES
from conduit.accounts.models import Character
from conduit.audit.models import AuditEvent
from conduit.corp.models import CorpJournalEntry, CorporationInfo, CorpSyncStatus
from conduit.eve.models import EveName
from conduit.notify.models import Notification
from conduit.plugins.services import set_enabled, sync_installed
from conduit_tax import services
from conduit_tax.models import Invoice, LedgerMonth, Payment, Settlement, TaxSettings
from tests.conftest import make_user

CONCORD = 1000125
_ref = iter(range(1, 10**6))


@pytest.fixture
def last_month():
    return (timezone.now().date().replace(day=1) - timedelta(days=1)).replace(day=1)


def journal(corp, when, ref_type, amount, first, second, reason=""):
    return CorpJournalEntry.objects.create(
        corporation=corp, division=1, ref_id=next(_ref), date=when, ref_type=ref_type, amount=Decimal(amount),
        first_party_id=first, second_party_id=second, reason=reason,
    )


@pytest.fixture
def taxed(db, corp, last_month):
    """Pilot One (with an alt) and an unregistered ratter, all taxed by the corporation last month."""
    sync_installed()
    set_enabled("tax", True)
    TaxSettings.objects.update_or_create(pk=1, defaults={"rate": 50})
    CorporationInfo.objects.create(corporation=corp, tax_rate=0.1)
    CorpSyncStatus.objects.create(corporation=corp, section="wallets", last_success=timezone.now())  # synced since last month ended
    pilot = make_user(90000001, "Pilot One", corporation=corp)
    Character.objects.create(id=90000002, name="Pilot Alt", owner_hash="alt", user=pilot, corporation=corp)
    # On the account since before the month: what they earned in it is the member's.
    Character.objects.filter(user=pilot).update(added_at=datetime.combine(last_month - timedelta(days=40), time(), tzinfo=UTC))
    EveName.objects.create(id=91000777, name="Stranger", category="character")
    day = datetime.combine(last_month + timedelta(days=3), time(12), tzinfo=UTC)
    journal(corp, day, "bounty_prizes", 1_000_000, CONCORD, 90000001)
    journal(corp, day, "ess_escrow_transfer", 400_000, CONCORD, 90000002)
    journal(corp, day, "agent_mission_reward", 9_999_999, CONCORD, 90000001)  # not counted by default
    journal(corp, day, "bounty_prizes", 500_000, CONCORD, 91000777)
    return pilot


def ledger_admin(admin_user):
    from django.contrib.auth.models import Permission

    admin_user.is_superuser = False
    admin_user.save()
    admin_user.user_permissions.add(*Permission.objects.filter(content_type__app_label="tax"))
    # The ledger follows the corporation sheet's permissions: this one may see every corporation's wallets.
    admin_user.user_permissions.add(*Permission.objects.filter(codename__in=["view_all_corporations", "view_corporation_wallets"]))
    return type(admin_user).objects.get(pk=admin_user.pk)


def close(last_month, admin_user):
    services.close_month(last_month, admin_user)
    return Invoice.objects.get()


def test_ledger_groups_alts_under_their_member(taxed, last_month):
    data = services.ledger(last_month)
    pilot, stranger = data["members"]
    assert pilot["name"] == "Pilot One" and pilot["collected"] == 1_400_000
    assert [c["name"] for c in pilot["characters"]] == ["Pilot One", "Pilot Alt"]
    assert pilot["earned"] == pytest.approx(14_000_000)  # at the corporation's 10 % tax rate
    assert pilot["tax"] == 700_000  # 50 % of what the corporation took
    assert not stranger["registered"] and stranger["name"] == "Stranger" and stranger["tax"] == 0
    assert data["totals"]["tax"] == 700_000 and data["totals"]["unregistered_collected"] == 500_000
    assert [k["label"] for k in data["kinds"]] == ["Bounties", "ESS payouts"]
    assert data["can_close"]


def test_chosen_ref_types_and_corporations_count(taxed, last_month):
    TaxSettings.objects.filter(pk=1).update(ref_types=["agent_mission_reward"])
    assert services.ledger(last_month)["totals"]["collected"] == 9_999_999
    TaxSettings.objects.filter(pk=1).update(corporations=[12345])
    assert services.ledger(last_month)["members"] == []


def test_entries_without_a_player_are_ignored(taxed, corp, last_month):
    journal(corp, datetime.combine(last_month, time(1), tzinfo=UTC), "bounty_prizes", 5, CONCORD, corp.pk)
    assert services.ledger(last_month)["totals"]["collected"] == 1_900_000


def test_members_only_see_their_own(taxed, last_month, api_client):
    api_client.force_login(taxed)
    me = api_client.call("get", f"/api/p/tax/me?month={last_month:%Y-%m}").json()
    assert [m["name"] for m in me["ledger"]["members"]] == ["Pilot One"]
    assert api_client.call("get", f"/api/p/tax/ledger?month={last_month:%Y-%m}").status_code == 403


def test_closing_bills_members(taxed, last_month, api_client, admin_user):
    api_client.force_login(ledger_admin(admin_user))
    TaxSettings.objects.filter(pk=1).update(payment_instructions="Give to Holding Corp")
    resp = api_client.call("post", f"/api/p/tax/months/{last_month:%Y-%m}/close")
    assert resp.status_code == 200 and resp.json()["closed"]
    inv = Invoice.objects.get(user=taxed)
    assert inv.amount == 700_000 and inv.collected == 1_400_000 and not inv.paid
    assert Invoice.objects.count() == 1  # nobody to bill for the unregistered ratter
    note = Notification.objects.get(user=taxed)
    assert note.title.startswith("Corp tax for") and f"TAX {last_month:%Y-%m}" in note.body

    TaxSettings.objects.filter(pk=1).update(rate=1)
    assert services.ledger(last_month)["members"][0]["tax"] == 700_000  # the rate it was closed with

    assert api_client.call("post", f"/api/p/tax/months/{last_month:%Y-%m}/close").status_code == 400
    assert api_client.call("post", f"/api/p/tax/invoices/{inv.pk}", {"paid": True}).json()["paid"]
    assert "already paid" in api_client.call("post", f"/api/p/tax/months/{last_month:%Y-%m}/reopen").json()["detail"]
    api_client.call("post", f"/api/p/tax/invoices/{inv.pk}", {"paid": False})
    assert api_client.call("post", f"/api/p/tax/months/{last_month:%Y-%m}/reopen").status_code == 200
    assert not LedgerMonth.objects.exists() and not Invoice.objects.exists()


def test_small_bills_are_not_sent(taxed, last_month, admin_user):
    TaxSettings.objects.filter(pk=1).update(minimum=1_000_000)
    services.close_month(last_month, admin_user)
    assert not Invoice.objects.exists()


def test_this_month_cannot_be_closed(taxed, admin_user):
    with pytest.raises(services.LedgerError, match="once it's over"):
        services.close_month(services.parse_month(None), admin_user)


def test_payments_from_the_wallet_settle_bills(taxed, corp, last_month, admin_user):
    inv = close(last_month, admin_user)
    now = timezone.now()
    journal(corp, now, "player_donation", 300_000, 90000002, corp.pk, reason=f"tax {last_month:%Y-%m}")
    journal(corp, now, "player_donation", 999_999_999, 90000001, corp.pk, reason="thanks for the fleet")  # wrong reason
    assert services.match_payments() == 1
    inv.refresh_from_db()
    assert not inv.paid  # 300k doesn't cover 700k yet
    journal(corp, now, "player_donation", 500_000, 90000001, corp.pk, reason="TAX")
    services.match_payments()
    inv.refresh_from_db()
    assert inv.paid and inv.marked_by is None and services.invoice_out(inv)["paid_from_wallet"]
    assert sum(p.remaining for p in Payment.objects.all()) == 100_000
    assert services.match_payments() == 0  # the same entries aren't counted twice


def test_payments_made_before_closing_count(taxed, corp, last_month, admin_user):
    journal(corp, timezone.now(), "player_donation", 700_000, 90000001, corp.pk, reason="TAX")
    services.match_payments()
    assert close(last_month, admin_user).paid


def test_reminders(taxed, last_month, admin_user):
    inv = close(last_month, admin_user)
    assert services.send_reminders() == 0  # not a week old yet
    LedgerMonth.objects.update(closed_at=timezone.now() - timedelta(days=8))
    assert services.send_reminders() == 1
    assert Notification.objects.filter(user=taxed, title__startswith="Reminder").count() == 1
    assert services.send_reminders() == 0  # not again for a week
    Invoice.objects.filter(pk=inv.pk).update(paid=True)
    Invoice.objects.update(reminded_at=timezone.now() - timedelta(days=8))
    assert services.send_reminders() == 0


def test_paid_up_rule(taxed, last_month, admin_user):
    rule = RULE_TYPES["tax_paid_up"]
    assert rule.evaluate(taxed, {"days": 14})  # never billed
    inv = close(last_month, admin_user)
    assert rule.evaluate(taxed, {"days": 14})  # still has time to pay
    LedgerMonth.objects.update(closed_at=timezone.now() - timedelta(days=20))
    assert not rule.evaluate(taxed, {"days": 14})
    Invoice.objects.filter(pk=inv.pk).update(paid=True)
    assert rule.evaluate(taxed, {"days": 14})


def test_settings(taxed, api_client, admin_user):
    api_client.force_login(ledger_admin(admin_user))
    data = api_client.call("get", "/api/p/tax/settings").json()
    assert data["rate"] == 50 and data["ref_types"] == ["bounty_prizes", "ess_escrow_transfer"]
    assert [c["name"] for c in data["available_corporations"]] == ["Test Corp"]
    resp = api_client.call("put", "/api/p/tax/settings", {"rate": 25, "ref_types": ["bounty_prizes"], "payment_reason": " RAT "})
    assert resp.status_code == 200 and resp.json()["payment_reason"] == "RAT"
    assert api_client.call("put", "/api/p/tax/settings", {"rate": 25, "ref_types": ["market_transaction"]}).status_code == 400


def test_csv_export(taxed, last_month, api_client, admin_user):
    api_client.force_login(ledger_admin(admin_user))
    body = api_client.call("get", f"/api/p/tax/ledger.csv?month={last_month:%Y-%m}").content.decode()
    assert "Pilot Alt" in body and "Stranger" in body


def test_wallets_permission_is_needed(taxed, last_month, api_client):
    """The ledger shows what members earned, so it needs the corporation sheet's wallet permission too."""
    from django.contrib.auth.models import Permission

    officer = make_user(90000050, "Tax Officer", corporation=taxed.main_character.corporation)
    officer.user_permissions.add(*Permission.objects.filter(codename__in=["view_ledger", "manage_ledger", "view_own_corporation"]))
    api_client.force_login(type(officer).objects.get(pk=officer.pk))
    assert api_client.call("get", f"/api/p/tax/ledger?month={last_month:%Y-%m}").json()["members"] == []
    officer.user_permissions.add(Permission.objects.get(codename="view_corporation_wallets"))
    api_client.force_login(type(officer).objects.get(pk=officer.pk))
    assert len(api_client.call("get", f"/api/p/tax/ledger?month={last_month:%Y-%m}").json()["members"]) == 2


def test_plugin_off_means_no_api(taxed, api_client):
    set_enabled("tax", False)
    api_client.force_login(taxed)
    assert api_client.call("get", "/api/p/tax/me").status_code == 404


def test_far_off_months_are_refused(taxed, api_client):
    api_client.force_login(taxed)
    assert api_client.call("get", "/api/p/tax/me?month=9999-12").status_code == 400


def test_unmarking_a_wallet_settled_bill_gives_the_payment_back(taxed, corp, last_month, admin_user):
    officer = ledger_admin(admin_user)
    journal(corp, timezone.now(), "player_donation", 1_000_000, 90000001, corp.pk, reason="TAX")
    services.match_payments()
    inv = close(last_month, officer)
    assert inv.paid and Payment.objects.get().remaining == 300_000
    services.set_paid(inv.pk, False, officer)
    assert Payment.objects.get().remaining == 1_000_000 and not Settlement.objects.exists()
    services.set_paid(inv.pk, False, officer)  # unmarking again gives nothing more back
    assert Payment.objects.get().remaining == 1_000_000
    # Reopening and closing the month again settles the bill from the same donation, once.
    services.reopen_month(last_month)
    inv = close(last_month, officer)
    assert inv.paid and Payment.objects.get().remaining == 300_000
    assert services.settle(taxed.pk) == [] and Payment.objects.get().remaining == 300_000


def test_settling_takes_each_payment_once(taxed, corp, last_month, admin_user):
    inv = close(last_month, ledger_admin(admin_user))
    now = timezone.now()
    journal(corp, now, "player_donation", 400_000, 90000001, corp.pk, reason="TAX")
    journal(corp, now, "player_donation", 400_000, 90000002, corp.pk, reason="TAX")
    services.match_payments()
    inv.refresh_from_db()
    assert inv.paid
    assert sorted(s.amount for s in Settlement.objects.filter(invoice=inv)) == [300_000, 400_000]
    assert sum(p.remaining for p in Payment.objects.all()) == 100_000
    services.settle(taxed.pk)
    assert sum(p.remaining for p in Payment.objects.all()) == 100_000


def test_nobody_marks_their_own_bill(taxed, last_month, admin_user):
    from django.contrib.auth.models import Permission

    inv = close(last_month, admin_user)
    taxed.user_permissions.add(*Permission.objects.filter(content_type__app_label="tax"))
    with pytest.raises(services.LedgerError, match="your own"):
        services.set_paid(inv.pk, True, taxed)
    inv.refresh_from_db()
    assert not inv.paid


def test_the_payment_word_must_be_a_word_of_its_own(taxed, corp, last_month, admin_user):
    assert services.is_payment_reason(f"tax {last_month:%Y-%m}", "TAX")
    assert services.is_payment_reason("Sept corp Tax, Pilot Alt", "TAX")
    assert services.is_payment_reason(f"TAX{last_month:%Y-%m}", "TAX")
    assert not services.is_payment_reason("syntax error", "TAX")
    assert not services.is_payment_reason("taxi fare", "TAX")
    now = timezone.now()
    journal(corp, now, "player_donation", 700_000, 90000001, corp.pk, reason="for the taxi")
    assert services.match_payments() == 0 and not Payment.objects.exists()


def test_the_minimum_must_be_a_real_number(taxed, api_client, admin_user):
    api_client.force_login(ledger_admin(admin_user))
    for bad in (float("nan"), float("inf"), 1e30, -1):
        resp = api_client.call("put", "/api/p/tax/settings", {"rate": 25, "minimum": bad, "ref_types": ["bounty_prizes"]})
        assert resp.status_code == 400, bad
    assert TaxSettings.load().minimum == 0


def test_a_month_waits_for_the_wallets_to_sync_past_its_end(taxed, corp, last_month, admin_user, monkeypatch):
    """Bills are fixed at closing: entries from the month's last hours that arrive with the next sync would be on
    nobody's bill. So closing waits for that sync, for two days at most."""
    end = services._at(services.month_end(last_month))
    CorpSyncStatus.objects.update(last_success=end - timedelta(minutes=20))  # last synced just before midnight
    monkeypatch.setattr(timezone, "now", lambda: end + timedelta(minutes=5))
    with pytest.raises(services.LedgerError, match="Test Corp haven't synced since"):
        services.close_month(last_month, admin_user)
    assert not LedgerMonth.objects.exists()
    # A corporation that stopped syncing doesn't hold the month up for ever.
    monkeypatch.setattr(timezone, "now", lambda: end + services.SYNC_GRACE + timedelta(minutes=1))
    services.close_month(last_month, admin_user)
    services.reopen_month(last_month)
    # Synced after the month ended: straight away.
    CorpSyncStatus.objects.update(last_success=end + timedelta(minutes=3))
    monkeypatch.setattr(timezone, "now", lambda: end + timedelta(minutes=5))
    services.close_month(last_month, admin_user)
    assert Invoice.objects.get().amount == 700_000


def test_characters_taken_off_an_account_are_pointed_out(taxed, last_month, admin_user):
    """An alt removed before the month is closed is "unregistered" and on nobody's bill. Whoever closes the month is
    told which characters that happened to and whose they were; nobody is billed from the audit log."""
    assert services.ledger(last_month)["removed_characters"] == []
    Character.objects.filter(pk=90000002).delete()  # the member unlinked their alt...
    AuditEvent.objects.create(action="character.removed", summary="Pilot One removed character Pilot Alt", actor_type="user",  # ...as the core records it
                              actor_id=taxed.pk, actor_name="Pilot One", target_type="character", details={"character_id": 90000002, "name": "Pilot Alt"})
    AuditEvent.objects.create(action="character.removed", summary="removed long ago", actor_type="user", actor_id=taxed.pk,
                              at=services._at(last_month) - timedelta(days=1), details={"character_id": 91000777})  # before the month: not this
    data = services.ledger(last_month)
    (gone,) = data["removed_characters"]
    assert (gone["character_id"], gone["collected"], gone["previous_owner"], gone["sold"]) == (90000002, 400_000.0, {"id": taxed.pk, "name": "Pilot One"}, False)
    assert services.ledger(last_month, user=taxed)["removed_characters"] == []  # not on members' own pages
    services.close_month(last_month, admin_user)
    assert Invoice.objects.get().amount == 500_000  # the main only: the warning doesn't bill anyone
    assert len(services.ledger(last_month)["removed_characters"]) == 1  # and stays on the closed month


def test_a_new_owner_isnt_billed_for_what_the_character_earned_before(taxed, corp, last_month, admin_user, api_client):
    """A character bought (or added) in the middle of a month: its new owner pays only on what it earned since they
    added it. What came before is on nobody's bill, and whoever closes the month is told."""
    buyer = make_user(90000500, "Buyer Main", corporation=corp)
    Character.objects.filter(pk=90000500).update(added_at=datetime.combine(last_month - timedelta(days=40), time(), tzinfo=UTC))
    added = datetime.combine(last_month + timedelta(days=10), time(12), tzinfo=UTC)
    Character.objects.create(id=91000777, name="Stranger", owner_hash="new-owner-hash", user=buyer, corporation=corp, added_at=added)
    journal(corp, added + timedelta(hours=1), "bounty_prizes", 300_000, CONCORD, 91000777)  # the buyer's own ratting
    data = services.ledger(last_month)
    mine = next(m for m in data["members"] if m["user_id"] == buyer.pk)
    assert mine["collected"] == 300_000 and mine["tax"] == 150_000
    before = next(m for m in data["members"] if m["key"] == "c91000777")
    assert not before["registered"] and before["collected"] == 500_000 and before["tax"] == 0
    (r,) = data["removed_characters"]
    assert (r["character_id"], r["collected"], r["removed_at"], r["owner"]) == (91000777, 500_000.0, None, {"id": buyer.pk, "name": "Buyer Main"})
    assert r["added_at"] == added.isoformat()
    # The buyer's own page shows only their part.
    api_client.force_login(buyer)
    me = api_client.call("get", f"/api/p/tax/me?month={last_month:%Y-%m}").json()["ledger"]
    assert [m["collected"] for m in me["members"]] == [300_000]
    services.close_month(last_month, ledger_admin(admin_user))
    inv = Invoice.objects.get(user=buyer)
    assert inv.amount == 150_000 and inv.collected == 300_000


def test_npc_agents_are_never_the_earner():
    """Agents have ids from 3,000,000 to 3,999,999: a mission entry between an agent and the corporation has no pilot."""
    from types import SimpleNamespace

    corp_id = 98000001
    assert services.earner(SimpleNamespace(corporation_id=corp_id, first_party_id=3018681, second_party_id=corp_id)) is None
    assert services.earner(SimpleNamespace(corporation_id=corp_id, first_party_id=3999999, second_party_id=90000001)) == 90000001
    assert services.earner(SimpleNamespace(corporation_id=corp_id, first_party_id=90000001, second_party_id=3018681)) == 90000001


def test_a_bill_isnt_shown_to_someone_who_cant_see_all_it_covers(taxed, corp, last_month, api_client, admin_user):
    """A bill adds up every corporation's tax. To a viewer who may see only some of them, its total would give away
    what the member earned in the others."""
    from django.contrib.auth.models import Permission

    from conduit.eve.models import EveCorporation

    elsewhere = EveCorporation.objects.create(id=98000002, name="Other Corp", ticker="OTHER")
    CorpSyncStatus.objects.create(corporation=elsewhere, section="wallets", last_success=timezone.now())
    day = datetime.combine(last_month + timedelta(days=5), time(12), tzinfo=UTC)
    journal(elsewhere, day, "bounty_prizes", 6_000_000, CONCORD, 90000002)  # the alt rats in another corporation
    services.close_month(last_month, admin_user)
    assert Invoice.objects.get().amount == 3_700_000

    officer = make_user(90000050, "Tax Officer", corporation=corp)
    officer.user_permissions.add(*Permission.objects.filter(codename__in=["view_ledger", "view_own_corporation", "view_corporation_wallets"]))
    api_client.force_login(type(officer).objects.get(pk=officer.pk))
    data = api_client.call("get", f"/api/p/tax/ledger?month={last_month:%Y-%m}").json()
    pilot = next(m for m in data["members"] if m["user_id"] == taxed.pk)
    assert pilot["collected"] == 1_400_000 and pilot["partial"]
    assert pilot["invoice"] is None and pilot["tax"] == 700_000  # their own corporation's share, not the 3.7M bill
    assert data["totals"]["tax"] == 700_000 and data["totals"]["paid"] == 0
    assert b"3700000" not in api_client.call("get", f"/api/p/tax/ledger.csv?month={last_month:%Y-%m}").content

    # Someone who sees every corporation sees the bill.
    api_client.force_login(ledger_admin(admin_user))
    data = api_client.call("get", f"/api/p/tax/ledger?month={last_month:%Y-%m}").json()
    pilot = next(m for m in data["members"] if m["user_id"] == taxed.pk)
    assert pilot["invoice"]["amount"] == 3_700_000 and not pilot["partial"]
