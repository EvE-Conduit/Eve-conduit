"""Admin endpoints for states, groups, members and looking up EVE entities."""

import re
from contextlib import contextmanager

from django.contrib.auth.models import Group, Permission
from django.db import IntegrityError, transaction
from django.db.models import Case, Count, Q, Value, When
from django.shortcuts import get_object_or_404
from ninja import Router, Schema
from ninja.errors import HttpError
from ninja.pagination import paginate
from pydantic import Field

from conduit.accounts.models import Character, User
from conduit.audit.services import record
from conduit.eve.models import EveAlliance, EveCorporation, portrait_url
from conduit.eve.tasks import resolve_entities
from conduit.esi.client import esi
from conduit.esi.exceptions import EsiBackoff, EsiError
from conduit.permissions import require_perm
from conduit.schemas import EntityOut, StateBrief, alliance_out, character_brief, corp_out

from . import groups, rules
from .models import GroupProfile, GroupRequest, State
from .services import ADMIN_PERMISSIONS, recompute_all_states, recompute_deferred, self_service_routes

router = Router(tags=["admin"])
COLOR = r"^#[0-9a-fA-F]{6}$"


# --- states ------------------------------------------------------------------


class StateIn(Schema):
    name: str = Field(min_length=1, max_length=50)
    priority: int
    description: str = Field("", max_length=200)
    color: str = Field("#64748b", pattern=COLOR)
    public: bool = False
    member_characters: list[int] = []
    member_corporations: list[int] = []
    member_alliances: list[int] = []
    permissions: list[str] = []  # "app_label.codename"


class StateOut(Schema):
    id: int
    name: str
    priority: int
    description: str
    color: str
    public: bool
    user_count: int
    member_characters: list[dict]
    member_corporations: list[EntityOut]
    member_alliances: list[EntityOut]
    permissions: list[str]


def _state_out(state: State) -> dict:
    return {
        "id": state.pk,
        "name": state.name,
        "priority": state.priority,
        "description": state.description,
        "color": state.color,
        "public": state.public,
        "user_count": state.users.count(),
        "member_characters": [
            {"id": c.id, "name": c.name, "portrait": portrait_url(c.id, 64)} for c in state.member_characters.all()
        ],
        "member_corporations": [corp_out(c) for c in state.member_corporations.all()],
        "member_alliances": [alliance_out(a) for a in state.member_alliances.all()],
        "permissions": sorted(f"{p.content_type.app_label}.{p.codename}" for p in state.permissions.all()),
    }


def _permissions(names: list[str]) -> list[Permission]:
    perms = []
    for name in names:
        app_label, _, codename = name.partition(".")
        perm = Permission.objects.filter(content_type__app_label=app_label, codename=codename).first()
        if perm is None:
            raise HttpError(400, f"Unknown permission {name}")
        perms.append(perm)
    return perms


def _ensure_entities(payload: StateIn):
    corp_ids = set(payload.member_corporations)
    alliance_ids = set(payload.member_alliances)
    missing_corps = corp_ids - set(EveCorporation.objects.filter(pk__in=corp_ids).values_list("pk", flat=True))
    missing_alliances = alliance_ids - set(EveAlliance.objects.filter(pk__in=alliance_ids).values_list("pk", flat=True))
    if missing_corps or missing_alliances:
        try:
            resolve_entities(missing_corps, missing_alliances)
        except (EsiError, EsiBackoff) as exc:
            raise HttpError(502, f"Could not look up those corporations/alliances: {exc}") from None


@contextmanager
def _keeping_administrators(actor):
    """Undo the state change made inside and answer 403 if it took administrator permissions from someone that
    ``actor`` doesn't hold themselves.

    A state edit can do that without touching any permission: move an administrator's corporation out of the only
    state their admin group allows and the group drops them. Changing or emptying such a group is refused to
    anyone who doesn't hold what it grants; this closes the same door on the states side. Administrators
    (superusers) keep everything whatever their state, so their own edits aren't checked.
    """
    if actor.is_superuser:
        yield
        return
    held = set(actor.get_all_permissions())
    before = {}
    # Only people a state or group gives an administrator permission, not every account on the site.
    codenames = {name.split(".", 1)[1] for name in ADMIN_PERMISSIONS}
    holders = User.objects.filter(is_active=True, is_superuser=False).filter(
        Q(groups__permissions__codename__in=codenames) | Q(state__permissions__codename__in=codenames)).distinct()
    for user in holders:
        beyond = (ADMIN_PERMISSIONS & set(user.get_all_permissions())) - held
        if beyond:
            before[user.pk] = beyond
    with transaction.atomic():
        yield
        if before:
            recompute_all_states()  # what the change does to everyone's state and groups, before it is kept
            for user in User.objects.filter(pk__in=before):
                lost = sorted(before[user.pk] - set(user.get_all_permissions()))
                if lost:
                    raise HttpError(403, f"That would take administrator permissions you don't hold ({', '.join(lost)}) "
                                         f"from {user.display_name}; an administrator who holds them has to do this")


@transaction.atomic
def _save_state(state: State, payload: StateIn) -> State:
    # Only the permissions being set are checked, so a state that already carries them can be edited to drop them.
    granted = sorted(ADMIN_PERMISSIONS & set(payload.permissions))
    if granted:
        raise HttpError(400, f"Administrator permissions ({', '.join(granted)}) can't be granted by a state: states follow "
                             "whichever character a member picks as their main. Use a closed group instead.")
    _ensure_entities(payload)
    for field in ("name", "priority", "description", "color", "public"):
        setattr(state, field, getattr(payload, field))
    perms_before = set(state.permissions.values_list("pk", flat=True)) if state.pk else set()
    with recompute_deferred():  # one recompute once everything below is saved, never on half of it
        try:
            with transaction.atomic():
                state.save()
        except IntegrityError:
            raise HttpError(400, "Another state already uses that name or priority") from None
        state.member_characters.set(Character.objects.filter(pk__in=payload.member_characters))
        state.member_corporations.set(payload.member_corporations)
        state.member_alliances.set(payload.member_alliances)
        state.permissions.set(_permissions(payload.permissions))
    if set(state.permissions.values_list("pk", flat=True)) != perms_before:
        _access_changed(state.users.filter(is_active=True))
    return state


def _access_changed(users):
    """What these users may do changed without their groups or state changing (the permissions of one of those did):
    tell listeners such as Discord and TeamSpeak, which give roles by permission."""
    from conduit.events import bus

    for user_id, name in users.values_list("pk", "main_character__name"):
        bus.emit("user.access_changed", user_id=user_id, user=name or "", summary=f"{name or user_id}: permissions changed")


@router.get("/states", response=list[StateOut])
@require_perm("site.manage_access")
def list_states(request):
    return [_state_out(s) for s in State.objects.all()]


@router.post("/states", response=StateOut)
@require_perm("site.manage_access")
def create_state(request, payload: StateIn):
    with _keeping_administrators(request.user):
        state = _save_state(State(), payload)
    record("state.created", f"created state {state.name}", request=request, target=state, details=payload.dict())
    return _state_out(state)


@router.put("/states/{state_id}", response=StateOut)
@require_perm("site.manage_access")
def update_state(request, state_id: int, payload: StateIn):
    state = get_object_or_404(State, pk=state_id)
    with _keeping_administrators(request.user):
        state = _save_state(state, payload)
    record("state.updated", f"changed state {state.name}", request=request, target=state, details=payload.dict())
    return _state_out(state)


@router.delete("/states/{state_id}")
@require_perm("site.manage_access")
def delete_state(request, state_id: int):
    state = get_object_or_404(State, pk=state_id)
    # A group limited to this state alone would be left with no limit at all, which means open to every state.
    only_here = [p.group.name for p in GroupProfile.objects.filter(allowed_states=state).select_related("group")
                 if p.allowed_states.count() == 1]
    if only_here:
        raise HttpError(400, f"{state.name} is the only state allowed in {', '.join(sorted(only_here)[:10])}: deleting it "
                             "would open those groups to everyone. Change or delete them first.")
    with _keeping_administrators(request.user):
        record("state.deleted", f"deleted state {state.name}", request=request, target=state)
        state.delete()
    transaction.on_commit(recompute_all_states)
    return {"ok": True}


# --- groups ------------------------------------------------------------------


class GroupIn(Schema):
    name: str = Field(min_length=1, max_length=150)
    description: str = Field("", max_length=300)
    color: str = Field("#38bdf8", pattern=COLOR)
    #: Older clients send only ``joinable``; it's used when ``join_mode`` is missing.
    joinable: bool = False
    join_mode: str | None = None
    leave_mode: str | None = None
    hidden: bool = False
    allowed_states: list[int] = []
    permissions: list[str] = []
    leaders: list[int] = []
    leader_groups: list[int] = []
    requirements: dict = {}
    auto: bool = False
    rules: dict = {}
    auto_remove: bool = True
    grace_hours: int = Field(0, ge=0, le=24 * 90)


class GroupOut(Schema):
    id: int
    name: str
    description: str
    color: str
    joinable: bool
    join_mode: str
    leave_mode: str
    hidden: bool
    allowed_states: list[StateBrief]
    permissions: list[str]
    member_count: int
    leaders: list[dict]
    leader_groups: list[dict]
    requirements: dict
    requirements_text: list[str]
    auto: bool
    rules: dict
    rules_text: str
    auto_remove: bool
    grace_hours: int
    last_evaluated: str | None
    pending_requests: int


def _user_brief(u) -> dict:
    return {"id": u.pk, "name": u.display_name, "portrait": portrait_url(u.main_character_id, 64) if u.main_character_id else None}


def _group_out(group: Group) -> dict:
    profile, _ = GroupProfile.objects.get_or_create(group=group)
    return {
        "id": group.pk,
        "name": group.name,
        "description": profile.description,
        "color": profile.color,
        "joinable": profile.joinable,
        "join_mode": profile.join_mode,
        "leave_mode": profile.leave_mode,
        "hidden": profile.hidden,
        "allowed_states": [{"id": s.pk, "name": s.name, "color": s.color} for s in profile.allowed_states.all()],
        "permissions": sorted(f"{p.content_type.app_label}.{p.codename}" for p in group.permissions.all()),
        "member_count": group.user_set.count(),
        "leaders": [_user_brief(u) for u in profile.leaders.select_related("main_character")],
        "leader_groups": [{"id": g.pk, "name": g.name} for g in profile.leader_groups.all()],
        "requirements": profile.requirements or {},
        "requirements_text": [rules.explain_rule(r) for r in (profile.requirements or {}).get("rules", [])],
        "auto": profile.auto,
        "rules": profile.rules or {},
        "rules_text": rules.describe_ruleset(profile.rules),
        "auto_remove": profile.auto_remove,
        "grace_hours": profile.grace_hours,
        "last_evaluated": profile.last_evaluated.isoformat() if profile.last_evaluated else None,
        "pending_requests": GroupRequest.objects.filter(group=group, status=GroupRequest.Status.PENDING).count(),
    }


def _admin_permission_problem(payload: "GroupIn", join_mode: str) -> str | None:
    granted = sorted(ADMIN_PERMISSIONS & set(payload.permissions))
    if not granted:
        return None
    if payload.leaders or payload.leader_groups:
        why = "group leaders could hand them to anyone"
    elif join_mode == "open":
        why = "anyone could join it"
    elif payload.auto:
        why = "its rules would hand them out automatically"
    else:
        return None
    return (f"This group grants administrator permissions ({', '.join(granted)}) and {why}. "
            "Remove those permissions, or make it a closed group without leaders or rules.")


def _admin_permissions_lacking(actor, group: Group, wanted: list[str] = ()) -> list[str]:
    """Administrator permissions ``group`` grants now or would grant (``wanted``) that ``actor`` doesn't hold.

    Changing or deleting such a group, or its members, would hand out or take away power the actor doesn't have
    themselves (managing access, say, turned into managing plugins), so that is left to someone who holds it.
    """
    from .services import admin_permissions_in

    perms = set(ADMIN_PERMISSIONS & set(wanted))
    if group.pk:
        perms |= set(admin_permissions_in(group.permissions.all()))
    return sorted(p for p in perms if not groups.holds_all(actor, [p]))


def _refuse_admin_group_change(actor, group: Group, wanted: list[str] = ()):
    lacking = _admin_permissions_lacking(actor, group, wanted)
    if lacking:
        raise HttpError(403, f"{group.name or 'This group'} grants administrator permissions you don't hold "
                             f"({', '.join(lacking)}); an administrator who holds them has to do this")


@transaction.atomic
def _save_group(group: Group, payload: GroupIn, actor) -> Group:
    join_mode = payload.join_mode or ("open" if payload.joinable else "closed")
    leave_mode = payload.leave_mode or ("open" if payload.joinable else "closed")
    if join_mode not in GroupProfile.JoinMode.values:
        raise HttpError(400, "join_mode must be open, request or closed")
    if leave_mode not in GroupProfile.LeaveMode.values:
        raise HttpError(400, "leave_mode must be open, request or closed")
    try:
        requirements = rules.validate_ruleset(payload.requirements)
        ruleset = rules.validate_ruleset(payload.rules)
    except rules.RuleError as exc:
        raise HttpError(400, str(exc)) from None
    if payload.auto and not ruleset:
        raise HttpError(400, "A smart group needs at least one rule")
    _refuse_admin_group_change(actor, group, payload.permissions)
    problem = _admin_permission_problem(payload, join_mode)
    if problem:
        raise HttpError(400, problem)
    routes_before = set(self_service_routes())
    perms_before = set(group.permissions.values_list("pk", flat=True)) if group.pk else set()
    group.name = payload.name
    try:
        with transaction.atomic():
            group.save()
    except IntegrityError:
        raise HttpError(400, "Another group already uses that name") from None
    if group.pk in payload.leader_groups:
        raise HttpError(400, "A group can't lead itself")
    profile, _ = GroupProfile.objects.get_or_create(group=group)
    for field in ("description", "color", "hidden", "auto", "auto_remove", "grace_hours"):
        setattr(profile, field, getattr(payload, field))
    profile.join_mode, profile.leave_mode = join_mode, leave_mode
    profile.requirements, profile.rules = requirements, ruleset
    profile.save()
    profile.allowed_states.set(State.objects.filter(pk__in=payload.allowed_states))
    profile.leaders.set(User.objects.filter(pk__in=payload.leaders))
    profile.leader_groups.set(Group.objects.filter(pk__in=payload.leader_groups))
    group.permissions.set(_permissions(payload.permissions))
    if set(group.permissions.values_list("pk", flat=True)) != perms_before:
        _access_changed(group.user_set.filter(is_active=True))
    opened = sorted(set(self_service_routes()) - routes_before)
    if opened:
        raise HttpError(400, "Anyone could then join their way into site permissions: " + ", ".join(opened) + ". A group "
                             "that leads (or feeds the rules of) a group giving site permissions must not be open to join.")
    if profile.auto:
        from .tasks import update_smart_groups

        transaction.on_commit(lambda: update_smart_groups.delay())
    return group


@router.get("/groups", response=list[GroupOut])
@require_perm("site.manage_access")
def list_groups(request):
    return [_group_out(g) for g in Group.objects.order_by("name")]


@router.post("/groups", response=GroupOut)
@require_perm("site.manage_access")
def create_group(request, payload: GroupIn):
    group = _save_group(Group(), payload, request.user)
    record("group.created", f"created group {group.name}", request=request, target=group, details=payload.dict())
    return _group_out(group)


@router.put("/groups/{group_id}", response=GroupOut)
@require_perm("site.manage_access")
def update_group(request, group_id: int, payload: GroupIn):
    group = _save_group(get_object_or_404(Group, pk=group_id), payload, request.user)
    record("group.updated", f"changed group {group.name}", request=request, target=group, details=payload.dict())
    return _group_out(group)


@router.delete("/groups/{group_id}")
@require_perm("site.manage_access")
def delete_group(request, group_id: int):
    group = get_object_or_404(Group, pk=group_id)
    _refuse_admin_group_change(request.user, group)
    record("group.deleted", f"deleted group {group.name}", request=request, target=group)
    # Members leave one by one first: each is audited and announced (group.left), so Discord, TeamSpeak and the rest
    # take away what the group gave at once instead of at their next full sync.
    for user in list(group.user_set.all()):
        groups.remove_member(user, group, "state", request=request, note="group deleted")
    group.delete()
    return {"ok": True}


@router.post("/groups/{group_id}/members/{user_id}")
@require_perm("site.manage_access")
def add_member(request, group_id: int, user_id: int):
    group = get_object_or_404(Group, pk=group_id)
    user = get_object_or_404(User, pk=user_id, is_active=True)
    profile = getattr(group, "profile", None)
    if profile and profile.auto:
        raise HttpError(400, "Membership of a smart group is managed by its rules")
    if profile and not profile.allows(user):
        raise HttpError(400, "That user's state is not allowed in this group")
    try:
        groups.add_member(user, group, "admin", request=request)
    except groups.GroupError as exc:
        raise HttpError(exc.status, str(exc)) from None
    return {"ok": True}


@router.delete("/groups/{group_id}/members/{user_id}")
@require_perm("site.manage_access")
def remove_member(request, group_id: int, user_id: int):
    user = get_object_or_404(User, pk=user_id)
    group = get_object_or_404(Group, pk=group_id)
    try:
        groups.remove_member(user, group, "admin", request=request)
    except groups.GroupError as exc:
        raise HttpError(exc.status, str(exc)) from None
    return {"ok": True}


@router.post("/groups/{group_id}/evaluate")
@require_perm("site.manage_access")
def evaluate_group_now(request, group_id: int):
    """Apply a smart group's rules right now instead of waiting for the next run."""
    profile = get_object_or_404(GroupProfile, group_id=group_id)
    if not profile.auto:
        raise HttpError(400, "That isn't a smart group")
    result = groups.evaluate_group(profile)
    record("group.evaluated", f"re-applied the rules of {profile.group.name}", request=request, target=profile.group, details=result)
    return result


# --- rules -------------------------------------------------------------------------


@router.get("/rules/types")
@require_perm("site.manage_access")
def rule_types(request):
    return [t.spec() for t in sorted(rules.RULE_TYPES.values(), key=lambda t: (t.category, t.label))]


class PreviewIn(Schema):
    rules: dict
    allowed_states: list[int] = []


@router.post("/rules/preview")
@require_perm("site.manage_access")
def preview_rules(request, payload: PreviewIn):
    """Who would match these rules right now."""
    try:
        ruleset = rules.validate_ruleset(payload.rules)
    except rules.RuleError as exc:
        raise HttpError(400, str(exc)) from None
    return {**groups.preview(ruleset, payload.allowed_states), "text": rules.describe_ruleset(ruleset)}


SHIP_CATEGORY = 6
_ID = re.compile(r"[0-9]{1,18}")


def _id_list(ids: str) -> list[int]:
    """``"1,2,3"`` as ints: plain ASCII digits that fit a database id ("²" is a digit to Python but not to int())."""
    return [int(i) for i in (part.strip() for part in ids.split(",")[:100]) if _ID.fullmatch(i)]


@router.get("/rules/options")
@require_perm("site.manage_access")
def rule_options(request, type: str, q: str = "", ids: str = ""):
    """Choices for rule parameters: ``type`` is skill, corporation, alliance, ship, ship_group (a ship class) or item.
    Search by ``q`` or look up ``ids``."""
    from conduit.sde.models import ItemType

    wanted = _id_list(ids)
    if type == "skill":
        qs = ItemType.objects.filter(group__category_id=16, published=True)
        qs = qs.filter(pk__in=wanted) if wanted else qs.filter(name__icontains=q.strip()) if q.strip() else qs.none()
        return [{"id": t.pk, "name": t.name, "hint": t.group.name} for t in qs.select_related("group").order_by("name")[:25]]
    if type in ("corporation", "alliance"):
        model = EveCorporation if type == "corporation" else EveAlliance
        qs = model.objects.filter(pk__in=wanted) if wanted else model.objects.filter(Q(name__icontains=q.strip()) | Q(ticker__iexact=q.strip())) if q.strip() else model.objects.none()
        return [{"id": e.pk, "name": e.name, "hint": e.ticker} for e in qs.order_by("name")[:25]]
    if type in ("ship", "item"):
        qs = ItemType.objects.filter(published=True)
        if type == "ship":
            qs = qs.filter(group__category_id=SHIP_CATEGORY)
        qs = qs.filter(pk__in=wanted) if wanted else qs.filter(name__icontains=q.strip()) if len(q.strip()) >= 2 else qs.none()
        return [{"id": t.pk, "name": t.name, "hint": t.group.name} for t in qs.select_related("group").order_by("name")[:25]]
    if type == "ship_group":
        from conduit.sde.models import ItemGroup

        qs = ItemGroup.objects.filter(category_id=SHIP_CATEGORY, published=True)
        qs = qs.filter(pk__in=wanted) if wanted else qs.filter(name__icontains=q.strip()) if q.strip() else qs.none()
        return [{"id": g.pk, "name": g.name, "hint": "ship class"} for g in qs.order_by("name")[:25]]
    raise HttpError(400, "type must be skill, corporation, alliance, ship, ship_group or item")


@router.get("/users/lookup")
@require_perm("site.manage_access")
def user_lookup(request, q: str = "", ids: str = ""):
    """Find users by any of their characters' names (for picking group leaders)."""
    wanted = _id_list(ids)
    qs = User.objects.select_related("main_character")
    if wanted:
        qs = qs.filter(pk__in=wanted)
    elif len(q.strip()) >= 2:
        qs = qs.filter(characters__name__icontains=q.strip()).distinct()
    else:
        return []
    return [_user_brief(u) for u in qs.order_by("main_character__name")[:20]]


# --- permissions, members, EVE lookup ---------------------------------------


class PermissionOut(Schema):
    name: str
    label: str
    app: str
    #: member, hr, director or admin (see access/permission_tiers.py); None when nobody said.
    tier: str | None = None


@router.get("/permissions", response=list[PermissionOut])
@require_perm("site.manage_access")
def list_permissions(request):
    """Permissions worth granting: the site's own and every plugin's, not Django internals, each with the tier it's
    meant for (``permission_tiers``) so the picker can group them."""
    from .permission_tiers import plugin_tiers, tier_of

    hidden = {"admin", "auth", "contenttypes", "sessions"}
    qs = Permission.objects.select_related("content_type").exclude(content_type__app_label__in=hidden)
    declared = plugin_tiers()

    def automatic(p):
        # Django's add/change/delete/view permission for every table: nothing on this site checks them (the back-office
        # needs staff status and lists no plugin tables), so they'd only bury the real ones. A plugin that does use one
        # lists it in Plugin.permission_tiers.
        name = f"{p.content_type.app_label}.{p.codename}"
        return name not in declared and p.codename in {f"{a}_{p.content_type.model}" for a in ("add", "change", "delete", "view")}

    return [
        {"name": f"{p.content_type.app_label}.{p.codename}", "label": p.name, "app": p.content_type.app_label,
         "tier": tier_of(f"{p.content_type.app_label}.{p.codename}", declared)}
        for p in qs.order_by("content_type__app_label", "codename")
        if not automatic(p)
    ]


class MemberOut(Schema):
    id: int
    name: str
    main: dict | None
    state: StateBrief | None
    character_count: int
    groups: list[str]
    is_admin: bool
    last_login: str | None


@router.get("/members", response=list[MemberOut])
@require_perm("site.view_members")
@paginate
def list_members(request, q: str = "", state: int | None = None):
    qs = (
        # Switched-off accounts (e.g. merged into another) can't sign in and aren't members any more.
        User.objects.filter(is_active=True).select_related("main_character__corporation", "main_character__alliance", "state")
        .prefetch_related("groups")
        .annotate(character_count=Count("characters"))
        .order_by("main_character__name")
    )
    if q:
        qs = qs.filter(Q(characters__name__icontains=q) | Q(main_character__corporation__name__icontains=q)).distinct()
    if state:
        qs = qs.filter(state_id=state)
    # Hidden groups only to those who may see them anywhere else: their members, leaders and access managers.
    hidden = set(GroupProfile.objects.filter(hidden=True).values_list("group_id", flat=True))
    if hidden and not request.user.has_perm("site.manage_access"):
        hidden -= set(request.user.groups.values_list("pk", flat=True))
        hidden -= set(GroupProfile.objects.filter(Q(leaders=request.user) | Q(leader_groups__in=request.user.groups.all()))
                      .values_list("group_id", flat=True))
    else:
        hidden = set()
    return [
        {
            "id": u.pk,
            "name": u.display_name,
            "main": character_brief(u.main_character),
            "state": {"id": u.state.pk, "name": u.state.name, "color": u.state.color} if u.state else None,
            "character_count": u.character_count,
            "groups": [g.name for g in u.groups.all() if g.pk not in hidden],
            "is_admin": u.is_superuser,
            "last_login": u.last_login.isoformat() if u.last_login else None,
        }
        for u in qs
    ]


@router.get("/members/{user_id}/characters")
@require_perm("site.manage_access")
def member_characters(request, user_id: int):
    """A member's characters, for moving some of them to another account."""
    user = get_object_or_404(User, pk=user_id)
    return {
        "user": _user_brief(user),
        "characters": [
            {**character_brief(c), "main": c.pk == user.main_character_id}
            for c in user.characters.select_related("corporation", "alliance").order_by("name")
        ],
    }


class MoveIn(Schema):
    target: int
    characters: list[int] = Field(..., min_length=1, max_length=500)
    #: When every character moves (a merge): also move the person's records (SRP requests, skill plans...).
    move_records: bool = False


@router.post("/members/{user_id}/move-characters")
@require_perm("site.manage_access")
def move_member_characters(request, user_id: int, payload: MoveIn):
    """Move characters to another member's account, e.g. someone who signed up twice instead of adding an alt."""
    from conduit.accounts.services import MoveError, move_characters

    source = get_object_or_404(User, pk=user_id)
    target = get_object_or_404(User, pk=payload.target)
    try:
        return move_characters(request.user, source, target, payload.characters, request=request, move_records_too=payload.move_records)
    except MoveError as exc:
        raise HttpError(exc.status, str(exc)) from None


class EntityHit(Schema):
    category: str
    id: int
    name: str


@router.get("/eve/search", response=list[EntityHit])
@require_perm("site.manage_access")
def eve_search(request, q: str):
    """Exact-name lookup of characters, corporations and alliances via ESI."""
    q = q.strip()
    if len(q) < 3:
        return []
    try:
        data = esi().post("/universe/ids", [q]).data or {}
    except (EsiError, EsiBackoff) as exc:
        raise HttpError(502, f"ESI lookup failed: {exc}") from None
    hits = []
    for category in ("characters", "corporations", "alliances"):
        for row in data.get(category, []):
            hits.append({"category": category.rstrip("s"), "id": row["id"], "name": row["name"]})
    return hits


# --- compliance -------------------------------------------------------------------------


def _require_compliance(request):
    if not request.user.has_perm("access.view_compliance"):
        raise HttpError(403, "You don't have permission to do that")


@router.get("/compliance")
def compliance_overview(request, q: str = "", state: int | None = None, corporation: int | None = None,
                        status: str = "", limit: int = 50, offset: int = 0):
    """Every member's stored compliance, with KPIs. ``status``: compliant, noncompliant or unchecked."""
    from django.db.models import Max

    from .models import ComplianceStatus

    _require_compliance(request)
    users = User.objects.filter(is_active=True)
    if state:
        users = users.filter(state_id=state)
    if corporation:
        users = users.filter(characters__corporation_id=corporation).distinct()
    if q:
        users = users.filter(characters__name__icontains=q).distinct()
    base = users
    if status == "compliant":
        users = users.filter(compliance__compliant=True)
    elif status == "noncompliant":
        users = users.filter(compliance__compliant=False)
    elif status == "unchecked":
        users = users.filter(compliance__isnull=True)
    # Problems first, then not yet checked, then fine.
    rank = Case(When(compliance__compliant=False, then=Value(0)), When(compliance__compliant=True, then=Value(2)), default=Value(1))
    users = users.select_related("main_character__corporation", "main_character__alliance", "state", "compliance").order_by(
        rank, "main_character__name"
    )
    total = base.count()
    compliant = base.filter(compliance__compliant=True).count()
    noncompliant = base.filter(compliance__compliant=False).count()

    chars = Character.objects.filter(user__in=base)
    invalid = chars.filter(Q(token__isnull=True) | Q(token__valid=False)).count()
    last = ComplianceStatus.objects.aggregate(at=Max("checked_at"))["at"]

    def row(u):
        c = getattr(u, "compliance", None)
        return {
            "id": u.pk,
            "name": u.display_name,
            "main": character_brief(u.main_character),
            "state": {"id": u.state.pk, "name": u.state.name, "color": u.state.color} if u.state_id else None,
            "compliant": c.compliant if c else None,
            "problems": c.problems if c else [],
            "warnings": c.warnings if c else [],
            "checked_at": c.checked_at.isoformat() if c else None,
            "changed_at": c.changed_at.isoformat() if c else None,
        }

    count = users.count()
    limit, offset = max(1, min(limit, 500)), max(0, offset)
    return {
        "summary": {
            "users": total,
            "compliant": compliant,
            "noncompliant": noncompliant,
            "unchecked": total - compliant - noncompliant,
            "characters": chars.count(),
            "invalid_tokens": invalid,
            "rate": round(compliant / total * 100, 1) if total else None,
            "last_checked": last.isoformat() if last else None,
        },
        "count": count,
        "items": [row(u) for u in users[offset : offset + limit]],
    }


@router.get("/compliance/users/{user_id}")
def compliance_user(request, user_id: int):
    """Live, per-character detail for one user."""
    from .compliance import check_user

    _require_compliance(request)
    user = get_object_or_404(User, pk=user_id)
    return {"id": user.pk, "name": user.display_name, **check_user(user)}


@router.post("/compliance/refresh")
def compliance_refresh(request):
    from .compliance import refresh_all

    _require_compliance(request)
    return {"checked": refresh_all()}


@router.get("/compliance/corporations")
def compliance_corporations(request):
    """Corporations with linked characters, and how many members are registered (when known)."""
    from .compliance import unregistered_members

    _require_compliance(request)
    corps = (
        EveCorporation.objects.filter(characters__isnull=False)
        .annotate(registered=Count("characters", distinct=True))
        .select_related("alliance")
        .order_by("-registered")[:100]
    )
    out = []
    for c in corps:
        missing = unregistered_members(c.pk)
        out.append({
            **corp_out(c),
            "registered": c.registered,
            "member_count": c.member_count,
            "unregistered": len(missing) if missing is not None else None,
        })
    return out


@router.get("/compliance/corporations/{corporation_id}/unregistered")
def compliance_unregistered(request, corporation_id: int):
    from .compliance import unregistered_members

    _require_compliance(request)
    missing = unregistered_members(corporation_id)
    return {"available": missing is not None, "characters": missing or []}
