import threading
from contextlib import contextmanager

from django.db import transaction
from django.db.models import Q

from .models import GroupProfile, State


def is_site_member(user) -> bool:
    """Members are people in a state other than the public fallback (Guest); administrators always count."""
    if not user.is_authenticated or not user.is_active:
        return False
    return user.is_superuser or bool(user.state_id and not user.state.public)


def site_members(users=None):
    """``users`` (default: every active user) narrowed to members, as ``is_site_member`` decides."""
    from conduit.accounts.models import User

    users = User.objects.filter(is_active=True) if users is None else users
    return users.filter(Q(is_superuser=True) | Q(state__public=False))


def resolve_state(user) -> State | None:
    for state in State.objects.prefetch_related("member_characters").order_by("-priority"):
        if state.matches(user.main_character):
            return state
    return None


@transaction.atomic
def recompute_user_state(user) -> State | None:
    """Re-evaluate a user's state and drop groups the new state may not hold."""
    from conduit.events import bus

    state = resolve_state(user)
    if state != user.state:
        old = user.state
        user.state = state
        user.save(update_fields=["state"])
        bus.emit("user.state_changed", user_id=user.pk, user=user.display_name,
                 old_state=old.name if old else None, new_state=state.name if state else None,
                 summary=f"{user.display_name}: {old.name if old else 'no state'} → {state.name if state else 'no state'}")
    for profile in GroupProfile.objects.filter(group__user=user).select_related("group").prefetch_related("allowed_states"):
        if not profile.allows(user):
            from .groups import remove_member  # audited and announced as group.left like every other removal

            remove_member(user, profile.group, "state", note="state changed")
    return state


def recompute_all_states():
    from conduit.accounts.models import User

    for user in User.objects.select_related("main_character", "state"):
        recompute_user_state(user)


_deferred = threading.local()


def states_changed():
    """A state or its members changed: recompute everyone now, or at the end of ``recompute_deferred()``."""
    if getattr(_deferred, "depth", 0):
        _deferred.asked = True
    else:
        recompute_all_states()


@contextmanager
def recompute_deferred():
    """Holds back the recomputes that state changes ask for until the block ends, then runs one on the finished data.

    An edit saves the state and then its characters, corporations and alliances one after the other. A recompute in
    between sees half of the change: members fall to Guest for a moment and are removed from every group Guests may
    not hold, and the final recompute gives their state back but not those groups."""
    depth = getattr(_deferred, "depth", 0)
    if depth == 0:
        _deferred.asked = False
    _deferred.depth = depth + 1
    try:
        yield
    finally:
        _deferred.depth = depth
    if depth == 0 and _deferred.asked:
        _deferred.asked = False
        recompute_all_states()


#: Apps whose permissions reach members' data or the site's settings (plugins' own permissions, such as asking to
#: join a SIG, are often meant for guests and aren't counted).
STAFF_APPS = frozenset({"auth", "accounts", "access", "corp", "sheet", "site", "external", "events", "audit", "plugins",
                        "updates", "esi"})


def permission_routes() -> dict[int, str]:
    """Groups whose members can end up in a group that gives site permissions (``STAFF_APPS``), each with the name of
    that group: the permission groups themselves, groups that lead one (a leader adds whoever they like, themselves
    too), and groups a smart permission group's rules take its members from; and so on back."""
    from django.contrib.auth.models import Group

    reach = dict(Group.objects.filter(permissions__content_type__app_label__in=STAFF_APPS)
                 .values_list("pk", "name").distinct())
    feeds: dict[int, list[int]] = {}
    for profile in GroupProfile.objects.prefetch_related("leader_groups"):
        sources = [g.pk for g in profile.leader_groups.all()]
        if profile.auto:
            sources += _rule_groups(profile.rules)
        if sources:
            feeds[profile.group_id] = sources
    todo = list(reach)
    while todo:
        gid = todo.pop()
        for source in feeds.get(gid, []):
            if source not in reach:
                reach[source] = reach[gid]
                todo.append(source)
    return reach


def _rule_groups(ruleset) -> list[int]:
    """Groups a rule set lets in by membership ("Member of group" rules that aren't negated)."""
    out = []
    for rule in (ruleset or {}).get("rules") or []:
        if rule.get("type") == "group_member" and not rule.get("negate"):
            out += [g for g in (rule.get("params") or {}).get("groups") or [] if isinstance(g, int)]
    return out


def self_service_routes() -> list[str]:
    """Readable "Open group → Permission group" pairs for groups anyone allowed may join that lead to site permissions."""
    reach = permission_routes()
    open_groups = GroupProfile.objects.filter(group_id__in=reach, join_mode=GroupProfile.JoinMode.OPEN, auto=False)
    return sorted(f"{name} → {reach[gid]}" if name != reach[gid] else name
                  for gid, name in open_groups.values_list("group_id", "group__name"))


# Permissions that control the site itself. Only people who already manage access may hand these out:
# never group leaders, self-service joining, smart-group rules, or API keys.
ADMIN_PERMISSIONS = frozenset({
    "site.manage_site",
    "site.manage_access",
    "site.manage_plugins",
    "site.manage_api",
    "site.impersonate_users",
})


def admin_permissions_in(permissions) -> list[str]:
    """The administrator permissions among ``permissions`` (a Permission queryset)."""
    names = {f"{app}.{code}" for app, code in permissions.values_list("content_type__app_label", "codename")}
    return sorted(ADMIN_PERMISSIONS & names)


def is_administrator(user) -> bool:
    """Superusers and anyone holding an administrator permission, however it was granted (state or group)."""
    return bool(user.is_superuser or ADMIN_PERMISSIONS & set(user.get_all_permissions()))


#: Shown when a state edit would move an administrator to another state.
ADMIN_STATE_CHANGE = "That would change the state of an administrator; only an administrator can do that"


def administrators_in(kind: str, entity) -> list:
    """Administrators whose state could change when ``entity`` (a character, corporation or alliance,
    ``kind`` says which) is added to or removed from a state.

    States are resolved from the main character, so for a corporation or alliance these are the users whose main
    character is in it; for a character, its owner. A state edit can demote an administrator without touching the
    state's own permissions (a higher-priority state that outranks theirs, or the only state their admin group
    allows), so anyone who isn't an administrator themselves is refused these edits.
    """
    from conduit.accounts.models import User

    users = User.objects.filter(is_active=True).select_related("state", "main_character")
    if kind == "character":
        users = users.filter(characters__pk=entity.pk)
    elif kind == "corporation":
        users = users.filter(main_character__corporation_id=entity.pk)
    elif kind == "alliance":
        users = users.filter(main_character__alliance_id=entity.pk)
    else:
        return []
    return [u for u in users.distinct() if is_administrator(u)]
