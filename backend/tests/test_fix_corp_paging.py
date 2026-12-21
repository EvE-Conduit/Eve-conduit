"""Audit fixes: corporation lists are paged in the database with no hidden cap, and ``limit`` is bounded
(CORE-09); the SDE download has a size cap and stays on HTTPS (DATA-05)."""

from datetime import timedelta

import httpx
import pytest
from django.contrib.auth.models import Group, Permission
from django.utils import timezone

from conduit.access.models import GroupProfile
from conduit.corp.models import CorpContract, CorpIndustryJob, CorpJournalEntry, CorpMarketOrder, CorpTransaction
from conduit.sde import importer

from .conftest import make_user


@pytest.fixture
def director(api_client, corp):
    viewer = make_user(90000040, "Director", corporation=corp)
    group = Group.objects.create(name="Directors")
    GroupProfile.objects.create(group=group)
    for code in ("view_own_corporation", "view_corporation_wallets", "view_corporation_industry",
                 "view_corporation_contracts", "view_corporation_market"):
        perm = Permission.objects.filter(content_type__app_label="corp", codename=code).first()
        if perm:
            group.permissions.add(perm)
    viewer.groups.add(group)
    api_client.force_login(viewer)
    return viewer


@pytest.mark.django_db
def test_journal_pages_reach_every_entry(api_client, corp, director):
    now = timezone.now()
    CorpJournalEntry.objects.bulk_create(
        [CorpJournalEntry(corporation=corp, division=1, ref_id=i, date=now - timedelta(minutes=i), ref_type="bounty_prizes", amount=1)
         for i in range(5200)])
    r = api_client.call("get", f"/api/corporations/{corp.pk}/wallets/journal?limit=500&offset=5100")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 5200  # nothing cut off at 5000
    assert len(body["items"]) == 100
    assert body["items"][-1]["id"] == "1:5199"  # the oldest entry is reachable
    assert api_client.call("get", f"/api/corporations/{corp.pk}/wallets/journal?limit=100000").status_code == 422


@pytest.mark.django_db
def test_other_corp_lists_count_in_the_database(api_client, corp, director):
    now = timezone.now()
    CorpTransaction.objects.bulk_create([
        CorpTransaction(corporation=corp, division=1, transaction_id=i, date=now - timedelta(minutes=i), type_id=34,
                        quantity=1, unit_price=1, is_buy=False, client_id=1, location_id=60003760, journal_ref_id=i)
        for i in range(60)])
    CorpIndustryJob.objects.bulk_create([
        CorpIndustryJob(corporation=corp, job_id=i, installer_id=1, facility_id=1, location_id=60003760, activity_id=1,
                        blueprint_type_id=34, runs=1, status="active", start_date=now - timedelta(hours=1),
                        end_date=now + timedelta(hours=i + 1))
        for i in range(60)])
    CorpContract.objects.bulk_create([
        CorpContract(corporation=corp, contract_id=i, issuer_id=1, assignee_id=0, acceptor_id=0,
                     type="item_exchange", status="outstanding", availability="public", date_issued=now,
                     date_expired=now + timedelta(days=1))
        for i in range(60)])
    CorpMarketOrder.objects.bulk_create([
        CorpMarketOrder(corporation=corp, order_id=i, type_id=34, region_id=10000002, location_id=60003760, price=1,
                        volume_total=1, volume_remain=1, is_buy_order=False, issued=now, duration=90,
                        state="active", issued_by=1, wallet_division=1)
        for i in range(60)])
    # Contracts and orders share one timestamp: the id behind it keeps the pages stable.
    for path in ("wallets/transactions", "industry", "contracts", "market"):
        first = api_client.call("get", f"/api/corporations/{corp.pk}/{path}?limit=50")
        second = api_client.call("get", f"/api/corporations/{corp.pk}/{path}?limit=50&offset=50")
        assert first.status_code == 200 and second.status_code == 200, (path, first.content[:300])
        assert first.json()["count"] == 60, path
        ids = [r.get("id", r.get("job_id")) for r in first.json()["items"] + second.json()["items"]]
        assert len(ids) == 60 and len(set(ids)) == 60, path  # stable order: no row twice, none missing


# --- DATA-05 (SDE) ---------------------------------------------------------------------------------------


def _transport(routes):
    def handler(request):
        return routes[str(request.url)](request)
    return httpx.MockTransport(handler)


def _patch_client(monkeypatch, routes):
    real = importer._client

    def client(timeout):
        c = real(timeout)
        c._transport = _transport(routes)
        return c
    monkeypatch.setattr(importer, "_client", client)


def test_sde_download_has_a_size_cap(monkeypatch, tmp_path):
    monkeypatch.setattr(importer, "MAX_ARCHIVE_BYTES", 1000)
    url = f"{importer.BASE_URL}/eve-online-static-data-1-jsonl.zip"
    _patch_client(monkeypatch, {url: lambda r: httpx.Response(200, content=b"z" * 5000)})
    with pytest.raises(importer.DownloadTooLarge):
        importer.download(1, tmp_path / "sde.zip")


def test_sde_download_refuses_a_redirect_off_https(monkeypatch, tmp_path):
    url = f"{importer.BASE_URL}/eve-online-static-data-1-jsonl.zip"
    _patch_client(monkeypatch, {url: lambda r: httpx.Response(302, headers={"location": "http://plain.example/sde.zip"}),
                                "http://plain.example/sde.zip": lambda r: pytest.fail("followed to plain HTTP")})
    with pytest.raises(httpx.UnsupportedProtocol):
        importer.download(1, tmp_path / "sde.zip")


def test_sde_download_still_works(monkeypatch, tmp_path):
    url = f"{importer.BASE_URL}/eve-online-static-data-1-jsonl.zip"
    _patch_client(monkeypatch, {url: lambda r: httpx.Response(200, content=b"PK zip")})
    assert importer.download(1, tmp_path / "sde.zip").read_bytes() == b"PK zip"
    _patch_client(monkeypatch, {importer.LATEST_URL: lambda r: httpx.Response(200, content=b'{"_key": "sde", "buildNumber": 7}\n')})
    assert importer.latest_build()["buildNumber"] == 7
