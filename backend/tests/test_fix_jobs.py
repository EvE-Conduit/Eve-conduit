"""Audit fixes: plugin jobs while switched off (DATA-01), update downloads (DATA-02, DATA-05) and one sync of a
section at a time (DATA-06)."""

from datetime import timedelta

import httpx
import pytest
from celery import shared_task
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.utils import timezone

from conduit.celery import run_plugin_periodic
from conduit.plugins import registry
from conduit.plugins.base import Plugin
from conduit.plugins.services import set_enabled, sync_installed
from conduit.updates import services
from conduit.updates.models import UpdateState

from .conftest import make_user

CALLS = []


@shared_task(name="tests.fix.periodic_job")
def periodic_job(*args, **kwargs):
    CALLS.append((args, kwargs))
    return "ran"


# --- DATA-01 ---------------------------------------------------------------------------------------------


class FakePlugin(Plugin):
    id = "fakejobs"
    name = "Fake jobs"
    periodic_tasks = {"tick": {"task": "tests.fix.periodic_job", "schedule": 60.0, "args": (1,), "kwargs": {"x": 2}}}


def test_beat_runs_plugin_jobs_through_the_enabled_check(monkeypatch):
    monkeypatch.setattr(registry, "installed", lambda: {"fakejobs": FakePlugin()})
    entry = registry.beat_schedule()["fakejobs:tick"]
    assert entry["task"] == registry.PERIODIC_RUNNER == run_plugin_periodic.name
    assert entry["schedule"] == 60.0
    assert entry["args"] == ("fakejobs", "tests.fix.periodic_job", [1], {"x": 2}, {})


@pytest.mark.django_db
def test_a_switched_off_plugins_job_is_skipped(monkeypatch):
    monkeypatch.setattr("conduit.plugins.services.enabled_ids", lambda: set())
    CALLS.clear()
    assert run_plugin_periodic("fakejobs", "tests.fix.periodic_job", [1], {"x": 2}) == "disabled"
    assert CALLS == []


@pytest.mark.django_db
def test_an_enabled_plugins_job_runs(monkeypatch):
    monkeypatch.setattr("conduit.plugins.services.enabled_ids", lambda: {"fakejobs"})
    CALLS.clear()
    assert run_plugin_periodic("fakejobs", "tests.fix.periodic_job", [1], {"x": 2}) == "started"
    assert CALLS == [((1,), {"x": 2})]


@pytest.mark.django_db
def test_structures_fuel_check_stops_when_the_plugin_is_off(corp):
    """The audit's case: Structures switched off, beat's fuel check sends no more pings."""
    from conduit.corp.models import Structure
    from conduit.notify.models import Notification

    entry = registry.beat_schedule().get("structures:check")
    if entry is None:
        pytest.skip("conduit-structures is not installed")
    sync_installed()
    viewer = make_user(90000001, "Fuel Fred", corporation=corp)
    viewer.user_permissions.add(Permission.objects.get(content_type__app_label="corp", codename="view_own_corporation"))
    Structure.objects.create(corporation=corp, structure_id=1, name="Citadel 1", type_id=35832, system_id=30000142,
                             state="shield_vulnerable", fuel_expires=timezone.now() + timedelta(hours=100),
                             services=[{"name": "Clone Bay", "state": "online"}])
    set_enabled("structures", False)
    assert run_plugin_periodic(*entry["args"]) == "disabled"
    assert not Notification.objects.filter(user=viewer, title__contains="fuel").exists()
    set_enabled("structures", True)
    assert run_plugin_periodic(*entry["args"]) == "started"
    assert Notification.objects.filter(user=viewer, title__contains="fuel").exists()


# --- DATA-02 ---------------------------------------------------------------------------------------------


@pytest.fixture
def update_state(db, settings, tmp_path):
    settings.CONDUIT_INSTALL_KIND = "baremetal"
    settings.CONDUIT_UPDATES_DIR = str(tmp_path)
    s = UpdateState.load()
    s.releases = [{"version": "99.0.0", "assets": {n: {"url": f"https://github.com/x/{n}", "size": 1} for n in
                                                    ("eve-conduit-99.0.0.tar.gz", "SHA256SUMS", "SHA256SUMS.sig")}}]
    s.save()
    return s


def test_a_dead_download_can_be_started_again_after_a_while(update_state, monkeypatch):
    from conduit.updates import tasks

    monkeypatch.setattr(tasks.download_release, "delay", lambda *a, **k: None)  # the worker died
    services.start_download("99.0.0")
    with pytest.raises(services.UpdateError, match="already running"):
        services.start_download("99.0.0")  # still fresh: really running
    UpdateState.objects.filter(pk=1).update(download_started_at=timezone.now() - services.STALE_DOWNLOAD - timedelta(minutes=1))
    out = services.state_out(UpdateState.load())
    assert out["download"]["state"] == "failed" and "Start it again" in out["download"]["error"]
    services.start_download("99.0.0")
    assert UpdateState.load().download_state == UpdateState.Download.DOWNLOADING


def test_a_download_from_before_the_timestamp_counts_as_dead(update_state, monkeypatch):
    from conduit.updates import tasks

    monkeypatch.setattr(tasks.download_release, "delay", lambda *a, **k: None)
    UpdateState.objects.filter(pk=1).update(download_state=UpdateState.Download.DOWNLOADING, download_started_at=None)
    services.start_download("99.0.0")
    assert UpdateState.load().download_started_at is not None


def test_an_unexpected_error_marks_the_download_failed(update_state, monkeypatch):
    from conduit.updates import tasks

    monkeypatch.setattr(tasks.download_release, "delay", lambda *a, **k: None)
    services.start_download("99.0.0")

    def boom(*a, **k):
        raise RuntimeError("disk full")
    monkeypatch.setattr(services, "_get_small", boom)
    services.download("99.0.0")  # doesn't raise
    state = UpdateState.load()
    assert state.download_state == UpdateState.Download.FAILED and "disk full" in state.download_error
    services.start_download("99.0.0")  # and can be tried again at once


def test_a_superseded_download_leaves_the_new_one_alone(update_state, monkeypatch):
    from conduit.updates import tasks

    monkeypatch.setattr(tasks.download_release, "delay", lambda *a, **k: None)
    services.start_download("99.0.0")

    def restarted(*a, **k):  # meanwhile it was given up as stale and started again
        UpdateState.objects.filter(pk=1).update(download_started_at=timezone.now() + timedelta(seconds=5))
        raise RuntimeError("old worker woke up")
    monkeypatch.setattr(services, "_get_small", restarted)
    services.download("99.0.0")
    assert UpdateState.load().download_state == UpdateState.Download.DOWNLOADING


# --- DATA-05 (updates) -------------------------------------------------------------------------------------


class FakeStream:
    """httpx.stream stand-in: answers from ``routes`` (url -> Response) and records the urls asked for."""

    def __init__(self, routes, asked):
        self.routes, self.asked = routes, asked

    def __call__(self, method, url, **kwargs):
        assert kwargs.get("follow_redirects") is False
        self.asked.append(url)
        resp = self.routes[url]
        resp.iter_bytes = lambda size: [resp.content[i:i + size] for i in range(0, len(resp.content), size)]

        class Ctx:
            def __enter__(self):
                return resp

            def __exit__(self, *a):
                return False
        return Ctx()


def _resp(url, status=200, **kw):
    return httpx.Response(status, request=httpx.Request("GET", url), **kw)


def test_redirect_hops_are_checked_against_the_allow_list(monkeypatch):
    start = "https://github.com/x/SHA256SUMS"
    asked = []
    monkeypatch.setattr(services.httpx, "stream", FakeStream({
        start: _resp(start, 302, headers={"location": "https://evil.example/SHA256SUMS"}),
    }, asked))
    with pytest.raises(services.UpdateError, match="refusing to download from evil.example"):
        services._get_small(start)
    assert asked == [start]  # never connected to the other host


def test_allowed_redirects_are_followed(monkeypatch):
    start = "https://github.com/x/SHA256SUMS"
    cdn = "https://objects.githubusercontent.com/abc"
    monkeypatch.setattr(services.httpx, "stream", FakeStream({
        start: _resp(start, 302, headers={"location": cdn}), cdn: _resp(cdn, content=b"sums"),
    }, []))
    assert services._get_small(start) == b"sums"


def test_checksum_list_has_a_size_cap(monkeypatch):
    url = "https://github.com/x/SHA256SUMS"
    monkeypatch.setattr(services.httpx, "stream", FakeStream({url: _resp(url, content=b"x" * (services.MAX_SMALL_BYTES + 1))}, []))
    with pytest.raises(services.UpdateError, match="too large"):
        services._get_small(url)


def test_release_file_has_a_size_cap(update_state, monkeypatch):
    from conduit.updates import tasks

    monkeypatch.setattr(tasks.download_release, "delay", lambda *a, **k: None)
    monkeypatch.setattr(services, "MAX_RELEASE_BYTES", 1000)
    routes = {f"https://github.com/x/{n}": _resp(f"https://github.com/x/{n}", content=b"y" * 10)
              for n in ("SHA256SUMS", "SHA256SUMS.sig")}
    big = "https://github.com/x/eve-conduit-99.0.0.tar.gz"
    routes[big] = _resp(big, content=b"z" * 5000)
    monkeypatch.setattr(services.httpx, "stream", FakeStream(routes, []))
    services.start_download("99.0.0")
    services.download("99.0.0")
    state = UpdateState.load()
    assert state.download_state == UpdateState.Download.FAILED and "too large" in state.download_error
    assert not list(services.updates_dir().glob("*.partial"))


# --- DATA-06 ---------------------------------------------------------------------------------------------


@pytest.mark.django_db
def test_a_character_section_syncs_once_at_a_time(user, monkeypatch):
    from conduit.sheet import tasks

    key = next(k for k, s in tasks.registry.SECTIONS.items() if not s.virtual)
    character = user.main_character
    cache.add(tasks.SYNC_LOCK.format(owner=character.pk, section=key), "other-worker", 60)
    ran = []
    monkeypatch.setattr(tasks, "_sync_section", lambda *a: ran.append(a) or "ok")
    assert tasks.sync_section(character.pk, key) == "busy"
    assert ran == []
    cache.clear()
    assert tasks.sync_section(character.pk, key) == "ok"
    assert cache.get(tasks.SYNC_LOCK.format(owner=character.pk, section=key)) is None  # released


@pytest.mark.django_db
def test_a_corporation_section_syncs_once_at_a_time(corp, monkeypatch):
    from conduit.corp import tasks

    key = next(iter(tasks.registry.SECTIONS))
    cache.add(tasks.SYNC_LOCK.format(owner=corp.pk, section=key), "other-worker", 60)
    ran = []
    monkeypatch.setattr(tasks, "_sync_section", lambda *a: ran.append(a) or "ok")
    assert tasks.sync_section(corp.pk, key) == "busy"
    assert ran == []
    cache.clear()
    assert tasks.sync_section(corp.pk, key) == "ok"
    assert cache.get(tasks.SYNC_LOCK.format(owner=corp.pk, section=key)) is None
