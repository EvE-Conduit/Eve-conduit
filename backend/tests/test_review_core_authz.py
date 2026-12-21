"""Regression tests for the pre-launch review of core authorization (2026-12-21)."""

import pytest
from django.contrib.auth.models import Group, Permission

from conduit.access import groups
from conduit.access.models import GroupProfile, GroupRequest, State

from .conftest import make_user


def make_group(name, leaders=(), **profile):
    group = Group.objects.create(name=name)
    GroupProfile.objects.create(group=group, **profile)
    group.profile.leaders.set(leaders)
    return group


def grant(user, *codenames):
    user.user_permissions.add(*Permission.objects.filter(codename__in=codenames))
    return type(user).objects.get(pk=user.pk)


def make_guest(user):
    """The user's main left: they fall back to the public state."""
    guest, _ = State.objects.get_or_create(name="Guest", defaults={"priority": -2000, "public": True})
    user.state = guest
    user.save(update_fields=["state"])
    return type(user).objects.get(pk=user.pk)


# --- leaders who are no longer members ---------------------------------------------------------


@pytest.mark.django_db
def test_leader_who_left_stops_leading(api_client):
    leader = make_user(90000201, "Leader")
    member = make_user(90000202, "Member")
    asker = make_user(90000203, "Asker")
    g = make_group("Capitals", leaders=[leader], join_mode="request")
    member.groups.add(g)
    req = GroupRequest.objects.create(user=asker, group=g)

    api_client.force_login(leader)
    assert api_client.call("get", f"/api/groups/{g.pk}/members").status_code == 200

    leader = make_guest(leader)
    assert not g.profile.is_leader(leader)
    assert groups.led_group_ids(leader) == set()
    assert list(groups.led_groups(leader)) == []
    assert leader not in g.profile.leader_users()
    assert api_client.call("get", "/api/groups/led").json() == []
    assert api_client.call("get", "/api/groups/requests").json() == []
    assert api_client.call("get", f"/api/groups/{g.pk}/members").status_code == 403
    assert api_client.call("get", f"/api/groups/{g.pk}/candidates?q=Pi").status_code == 403
    assert api_client.call("delete", f"/api/groups/{g.pk}/members/{member.pk}").status_code == 403
    assert api_client.call("post", f"/api/groups/requests/{req.pk}/approve", {}).status_code == 403
    assert member.groups.filter(pk=g.pk).exists()
    assert not asker.groups.filter(pk=g.pk).exists()


@pytest.mark.django_db
def test_leader_group_members_who_left_stop_leading():
    officers = Group.objects.create(name="Officers")
    officer = make_user(90000204, "Officer")
    officer.groups.add(officers)
    g = make_group("Logistics")
    g.profile.leader_groups.set([officers])
    assert g.profile.is_leader(officer)
    officer = make_guest(officer)
    assert not g.profile.is_leader(officer)
    assert groups.led_group_ids(officer) == set()


# --- approving a request checks what adding directly checks --------------------------------------


@pytest.mark.django_db
def test_approving_rechecks_requirements(api_client):
    leader = make_user(90000211, "Leader")
    asker = make_user(90000212, "Asker")
    g = make_group("Veterans", leaders=[leader], join_mode="request")
    req = GroupRequest.objects.create(user=asker, group=g)
    # Requirements tightened (or the asker stopped meeting them) after they asked.
    g.profile.requirements = {"match": "all", "rules": [{"type": "account_age", "params": {"days": 30}}]}
    g.profile.save()

    api_client.force_login(leader)
    resp = api_client.call("post", f"/api/groups/requests/{req.pk}/approve", {})
    assert resp.status_code == 400 and "requirements" in resp.json()["detail"]
    assert not asker.groups.filter(pk=g.pk).exists()

    # People who manage access may still let them in, as when they add someone directly.
    admin = grant(make_user(90000213, "Officer"), "manage_access")
    api_client.force_login(admin)
    assert api_client.call("post", f"/api/groups/requests/{req.pk}/approve", {}).status_code == 200
    assert asker.groups.filter(pk=g.pk).exists()


@pytest.mark.django_db
def test_approving_into_a_group_that_became_smart_is_refused(api_client):
    leader = make_user(90000221, "Leader")
    asker = make_user(90000222, "Asker")
    g = make_group("Fleet", leaders=[leader], join_mode="request")
    req = GroupRequest.objects.create(user=asker, group=g)
    g.profile.auto = True
    g.profile.rules = {"match": "all", "rules": [{"type": "character_count", "params": {"op": "gte", "count": 5}}]}
    g.profile.save()

    api_client.force_login(leader)
    resp = api_client.call("post", f"/api/groups/requests/{req.pk}/approve", {})
    assert resp.status_code == 400 and "rules" in resp.json()["detail"]
    assert not asker.groups.filter(pk=g.pk).exists()


# --- input that used to end in a server error ----------------------------------------------------


@pytest.mark.django_db
def test_member_audit_counterparty_needs_a_real_id(api_client):
    viewer = grant(make_user(90000231, "Auditor"), "use_member_audit", "view_all_characters")
    api_client.force_login(viewer)
    assert api_client.call("get", "/api/member-audit/counterparty?entity=0").status_code == 400
    assert api_client.call("get", "/api/member-audit/counterparty?entity=-5").status_code == 400
    assert api_client.call("get", "/api/member-audit/counterparty?entity=90000231").status_code == 200


@pytest.mark.django_db
def test_member_audit_ignores_non_finite_amounts(api_client):
    viewer = grant(make_user(90000232, "Auditor"), "use_member_audit", "view_all_characters")
    api_client.force_login(viewer)
    for value in ("inf", "1e400", "nan"):
        assert api_client.call("get", f"/api/member-audit/wallet?min_amount={value}").status_code == 200
        assert api_client.call("get", f"/api/member-audit/contracts?min_value={value}").status_code == 200


@pytest.mark.django_db
def test_id_lists_ignore_non_ascii_digits(api_client):
    admin = grant(make_user(90000241, "Officer"), "manage_access", "manage_api")
    api_client.force_login(admin)
    resp = api_client.call("get", f"/api/admin/users/lookup?ids=%C2%B2,{admin.pk}")
    assert resp.status_code == 200 and [u["id"] for u in resp.json()] == [admin.pk]
    assert api_client.call("get", "/api/admin/rules/options?type=skill&ids=%C2%B2").status_code == 200
    assert api_client.call("get", "/api/admin/api/requests?status=%C2%B2").status_code == 400
