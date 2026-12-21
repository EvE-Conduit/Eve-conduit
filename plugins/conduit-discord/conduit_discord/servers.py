"""Extra Discord servers, such as a SIG's own server that is open to the whole coalition.

The same bot is invited to each of them. Who may join an extra server is a list of groups (e.g. a SIG's Vetted
group). Members of those groups see "Join <server>" on the Discord page once they have linked their account on the
main server. That starts a fresh Discord sign-in with ``guilds.join``, made for that one server; the token it gives
is used once to add them, and then forgotten.

Each person who joins from here gets a ServerMembership, and only those people are ever changed on an extra server:
the roles mapped for that server follow their groups and state, and once they are in none of the allowed groups (or
lose ``discord.access_discord``) the mapped roles go, or they are removed from the server when it is set to do that.
Somebody who was on the server before joining from here is never removed from it (only the roles this site gave them
are taken away), the same rule as for guests who were on the main server before using a link.

Rate limits work as on the main server: background tasks wait them out, web requests fail straight away.
"""

from __future__ import annotations

import logging
import secrets

from django.core import signing
from django.db import IntegrityError, transaction
from django.utils import timezone

from conduit.events import bus

from . import discord_api as api
from .models import DiscordAccount, DiscordSettings, ExtraServer, RoleMapping, ServerMembership
from .services import LinkError, desired_roles, explain, has_access, nickname_for, redirect_uri

log = logging.getLogger(__name__)

#: The session key holding the nonce of a "Join <server>" sign-in that is under way.
SESSION_KEY = "conduit_discord_server_join"
#: States of a "Join <server>" sign-in start with this, so the callback page (shared with linking) tells them apart.
STATE_PREFIX = "srv-"
STATE_SALT = "conduit_discord.server_join"
#: How long a "Join <server>" sign-in may take, in seconds.
STATE_MAX_AGE = 900


# --- who may be on an extra server -------------------------------------------------------------------------------


def allowed_group_ids(server: ExtraServer) -> set[int]:
    return set(server.allowed_groups.values_list("pk", flat=True))


def may_join(user, server: ExtraServer, group_ids: set[int] | None = None) -> bool:
    """Whether this member may be on the server: it is switched on, they may use Discord here, and they are in one
    of its allowed groups (none chosen: nobody)."""
    if not (server.enabled and has_access(user)):
        return False
    allowed = allowed_group_ids(server) if group_ids is None else group_ids
    return bool(allowed) and user.groups.filter(pk__in=allowed).exists()


def mappings_by_server() -> dict[int, list[RoleMapping]]:
    out: dict[int, list[RoleMapping]] = {}
    for m in RoleMapping.objects.filter(server__isnull=False):
        out.setdefault(m.server_id, []).append(m)
    return out


def joinable(user) -> list[ExtraServer]:
    """The extra servers this member may join (whether they already have or not)."""
    if not has_access(user):
        return []
    group_ids = set(user.groups.values_list("pk", flat=True))
    if not group_ids:
        return []
    return list(ExtraServer.objects.filter(enabled=True, allowed_groups__in=group_ids).distinct())


def server_url(server: ExtraServer) -> str:
    return f"https://discord.com/channels/{server.guild_id}"


def for_member(user) -> list[dict]:
    """The Discord page's list: the servers they may join, and the ones they joined from here."""
    acct = DiscordAccount.objects.filter(user=user).first()
    joined = {m.server_id: m for m in ServerMembership.objects.filter(account=acct).select_related("server")} if acct else {}
    servers = {s.pk: s for s in joinable(user)} | {m.server_id: m.server for m in joined.values() if m.server.enabled}
    names = dict(RoleMapping.objects.filter(server__in=list(servers)).values_list("role_id", "role_name"))
    out = []
    for server in sorted(servers.values(), key=lambda s: (s.name.lower(), s.pk)):
        m = joined.get(server.pk)
        out.append({
            "id": server.pk, "name": server.name or "Discord server", "url": server_url(server),
            "may_join": may_join(user, server),
            "membership": None if m is None else {
                "on_server": m.on_server, "error": m.sync_error, "nickname": m.nickname,
                "roles": sorted({names.get(r) or r for r in m.roles}),
                "joined_at": m.joined_at.isoformat(), "synced_at": m.synced_at.isoformat() if m.synced_at else None,
            },
        })
    return out


def joinable_servers(user, groups=None) -> list[dict]:
    """For other plugins (SIGs' "You're in"): the extra servers this member may join, optionally only those open to
    one of ``groups``, with whether they have joined. Reads the database only."""
    acct = DiscordAccount.objects.filter(user=user).first()
    joined = set(ServerMembership.objects.filter(account=acct, on_server=True).values_list("server_id", flat=True)) if acct else set()
    servers = joinable(user)
    if groups is not None:
        wanted = {getattr(g, "pk", g) for g in groups if g is not None}
        servers = [s for s in servers if allowed_group_ids(s) & wanted]
    return [{"id": s.pk, "name": s.name or "Discord server", "joined": s.pk in joined, "linked": acct is not None,
             "url": server_url(s), "join_page": "/p/discord"} for s in servers]


# --- syncing -----------------------------------------------------------------------------------------------------


def _status(m: ServerMembership, error: str = "", **fields) -> None:
    m.sync_error = error[:300]
    m.synced_at = timezone.now()
    for k, v in fields.items():
        setattr(m, k, v)
    m.save()


def _ended(m: ServerMembership, summary: str) -> None:
    user = m.account.user
    bus.emit("discord.server_left", user_id=user.pk, user=user.display_name, discord=m.account.username,
             server=m.server.name, summary=summary, level="warning")
    m.delete()


def sync_membership(m: ServerMembership, user=None, s: DiscordSettings | None = None,
                    mappings: list[RoleMapping] | None = None) -> str:
    """Bring one member's roles and nickname on one extra server up to date. "" when it worked, else what went
    wrong. Raises nothing: Discord's errors are recorded on the membership."""
    return sync_membership_result(m, user, s, mappings)[0]


def sync_membership_result(m: ServerMembership, user=None, s: DiscordSettings | None = None,
                           mappings: list[RoleMapping] | None = None) -> tuple[str, bool]:
    """``sync_membership``, plus whether it's worth trying again soon (see ``discord_api.worth_retrying``)."""
    s = s or DiscordSettings.load()
    server = m.server
    user = user or m.account.user
    if not (s.configured and server.enabled):
        return "", False
    if mappings is None:
        mappings = list(RoleMapping.objects.filter(server=server))
    managed = {r.role_id for r in mappings} | set(m.roles)
    discord_id = m.account.discord_id
    try:
        member = api.member(s.bot_token, server.guild_id, discord_id)
        if member is None:
            _status(m, "Not on the server; press Join on the Discord page to come back", roles=[], on_server=False)
            return m.sync_error, False
        allowed = may_join(user, server)
        if not allowed and server.kick_without_access and not m.was_on_server:
            api.kick(s.bot_token, server.guild_id, discord_id)
            _ended(m, f"{user.display_name} was removed from {server.name or 'an extra Discord server'} (no access any more)")
            return "", False
        wanted = desired_roles(user, mappings) if allowed else set()
        current = set(member.get("roles", []))
        changes: dict = {}
        new_roles = (current - managed) | wanted
        if new_roles != current:
            changes["roles"] = sorted(new_roles)
        nick = nickname_for(user, server.nickname_format) if allowed else None
        if nick and member.get("nick") != nick:
            changes["nick"] = nick
        warning = ""
        if changes:
            try:
                api.modify_member(s.bot_token, server.guild_id, discord_id, **changes)
            except api.DiscordError as exc:
                if exc.status != 403 or "nick" not in changes or "roles" not in changes:
                    raise
                api.modify_member(s.bot_token, server.guild_id, discord_id, roles=changes["roles"])
                warning = "Roles are up to date, but the bot can't change this member's nickname"
        if not allowed:
            warning = warning or "No access to this server any more: the roles it gave were taken away"
        _status(m, warning, roles=sorted(wanted), nickname=nick or member.get("nick") or "", on_server=True)
        return warning, False
    except api.DiscordError as exc:
        log.warning("Discord sync for %s on %s failed: %s", user, server, exc)
        _status(m, explain(exc))
        return m.sync_error, api.worth_retrying(exc)


def sync_user(user, s: DiscordSettings | None = None, server_mappings: dict | None = None) -> bool:
    """Every extra server this member joined from here. Asks Discord nothing when they joined none. Returns whether
    one of them is worth trying again soon."""
    memberships = list(ServerMembership.objects.filter(account__user=user, server__enabled=True).select_related("server", "account"))
    if not memberships:
        return False
    s = s or DiscordSettings.load()
    again = False
    for m in memberships:
        mappings = server_mappings.get(m.server_id, []) if server_mappings is not None else None
        again = sync_membership_result(m, user, s, mappings)[1] or again
    return again


def sync_server(server: ExtraServer) -> dict:
    """Everyone who joined this server from here. ``again``: how many failed in a way worth trying again soon."""
    s = DiscordSettings.load()
    if not (s.configured and server.enabled):
        return {"synced": 0, "failed": 0, "again": 0}
    mappings = list(RoleMapping.objects.filter(server=server))
    synced = failed = again = 0
    for m in ServerMembership.objects.filter(server=server).select_related(
            "account__user__main_character__corporation", "account__user__main_character__alliance"):
        error, retry = sync_membership_result(m, m.account.user, s, mappings)
        if error:
            failed += 1
            again += retry
        else:
            synced += 1
    server.last_full_sync = timezone.now()
    server.save(update_fields=["last_full_sync"])
    return {"synced": synced, "failed": failed, "again": again}


def end_membership(m: ServerMembership, *, kick: bool | None = None, s: DiscordSettings | None = None, summary: str = "") -> None:
    """Take this site's roles away on that server, or remove them from it (kick, or the server's own setting; never
    someone who was there before), and stop tracking them. Raises DiscordError when Discord can't be reached; the
    membership stays then."""
    s = s or DiscordSettings.load()
    server = m.server
    discord_id = m.account.discord_id
    if s.bot_token:
        if (kick or server.kick_without_access) and not m.was_on_server:
            api.kick(s.bot_token, server.guild_id, discord_id)
        else:
            member = api.member(s.bot_token, server.guild_id, discord_id)
            managed = set(RoleMapping.objects.filter(server=server).values_list("role_id", flat=True)) | set(m.roles)
            if member is not None and managed & set(member.get("roles", [])):
                api.modify_member(s.bot_token, server.guild_id, discord_id, roles=sorted(set(member["roles"]) - managed))
    user = m.account.user
    _ended(m, summary or f"{user.display_name} left {server.name or 'an extra Discord server'}")


def end_memberships(acct: DiscordAccount, *, kick: bool | None = None, strict: bool = True) -> None:
    """Their Discord link is going: every extra server they joined from here loses what it gave them. ``strict``:
    stop at the first server Discord can't be reached for (raising DiscordError, with that membership kept);
    otherwise log it and forget the membership anyway. A paused server is only tried, never in the way."""
    s = DiscordSettings.load()
    for m in ServerMembership.objects.filter(account=acct).select_related("server", "account__user"):
        try:
            end_membership(m, kick=kick, s=s)
        except api.DiscordError as exc:
            if strict and m.server.enabled:
                raise
            log.warning("Couldn't clean up %s on %s: %s", acct.discord_id, m.server, exc)
            m.delete()


# --- joining -------------------------------------------------------------------------------------------------------


def start_join(request, server: ExtraServer) -> str:
    """The Discord page to send the member to. The state names the server (signed) and is tied to this browser
    session by a nonce kept in it."""
    s = DiscordSettings.load()
    if not s.configured:
        raise LinkError("Discord isn't set up on this site yet")
    if not server.enabled:
        raise LinkError("That server isn't open to join", 404)
    if not DiscordAccount.objects.filter(user=request.user).exists():
        raise LinkError("Link your Discord account first (Link Discord and join), then join this server")
    if not may_join(request.user, server):
        raise LinkError(f"You may not join {server.name or 'that server'}", 403)
    nonce = secrets.token_urlsafe(16)
    request.session[SESSION_KEY] = nonce
    state = STATE_PREFIX + signing.dumps({"s": server.pk, "n": nonce}, salt=STATE_SALT, compress=False)
    return api.authorize_url(s.client_id, redirect_uri(), state)


def is_join_state(state: str) -> bool:
    return (state or "").startswith(STATE_PREFIX)


def finish_join(request, code: str, state: str) -> ServerMembership:
    nonce = request.session.pop(SESSION_KEY, None)
    try:
        data = signing.loads((state or "").removeprefix(STATE_PREFIX), salt=STATE_SALT, max_age=STATE_MAX_AGE)
    except signing.BadSignature:
        data = None
    if not (nonce and isinstance(data, dict) and secrets.compare_digest(str(data.get("n", "")), nonce)):
        raise LinkError("This sign-in with Discord has expired or came from another browser; please try again")
    user = request.user
    s = DiscordSettings.load()
    server = ExtraServer.objects.filter(pk=data.get("s"), enabled=True).first()
    if server is None:
        raise LinkError("That server isn't open to join", 404)
    if not s.configured:
        raise LinkError("Discord isn't set up on this site yet")
    acct = DiscordAccount.objects.filter(user=user).first()
    if acct is None:
        raise LinkError("Link your Discord account first (Link Discord and join), then join this server")
    if not may_join(user, server):
        raise LinkError(f"You may not join {server.name or 'that server'}", 403)
    try:
        token = api.exchange_code(s.client_id, s.client_secret, code, redirect_uri())
        info = api.current_user(token)
    except api.DiscordError as exc:
        raise LinkError(f"Discord didn't accept the sign-in: {exc}") from None
    if str(info.get("id")) != acct.discord_id:
        raise LinkError(f"You signed in to Discord as another account than the one linked here ({acct.username}). "
                        "Switch to that account in Discord (or in the browser) and press Join again.", 409)
    mappings = list(RoleMapping.objects.filter(server=server))
    existing = ServerMembership.objects.filter(account=acct, server=server).first()
    try:
        member = api.member(s.bot_token, server.guild_id, acct.discord_id)
        if member is None:
            api.add_member(s.bot_token, server.guild_id, acct.discord_id, token, sorted(desired_roles(user, mappings)),
                           nickname_for(user, server.nickname_format))
    except api.DiscordError as exc:
        raise LinkError(f"Discord wouldn't add you to {server.name or 'the server'}: {explain(exc)}", 502) from None
    finally:
        del token  # used once to add them; never kept
    if existing is not None:
        m = existing
    else:
        try:
            with transaction.atomic():
                m = ServerMembership.objects.create(account=acct, server=server, was_on_server=member is not None)
        except IntegrityError:  # the same sign-in finished twice at once
            m = ServerMembership.objects.get(account=acct, server=server)
    # Already there (or just added): set the roles and nickname now.
    sync_membership(m, user, s, mappings)
    bus.emit("discord.server_joined", user_id=user.pk, user=user.display_name, discord=acct.username, server=server.name,
             summary=f"{user.display_name} joined {server.name or 'an extra Discord server'}", level="success")
    return m


# --- admin ---------------------------------------------------------------------------------------------------------


def check_allowed_groups(groups, before: set[int], by) -> None:
    """Groups being put on a server's "who may join". One with administrator permissions needs someone who manages
    access, the same rule as Recruitment and SIGs. Groups already on it are left alone."""
    from conduit.access.services import admin_permissions_in

    if by.has_perm("site.manage_access"):
        return
    for g in groups:
        if g.pk not in before and admin_permissions_in(g.permissions.all()):
            raise LinkError(f"{g.name} grants administrator permissions, so only an administrator can use it here", 403)


def server_out(server: ExtraServer, s: DiscordSettings) -> dict:
    mappings = list(server.mappings.select_related("group", "state"))
    memberships = server.memberships.all()
    return {
        "id": server.pk, "guild_id": server.guild_id, "name": server.name, "nickname_format": server.nickname_format,
        "kick_without_access": server.kick_without_access, "enabled": server.enabled,
        "allowed_groups": [{"id": g.pk, "name": g.name} for g in server.allowed_groups.order_by("name")],
        "last_full_sync": server.last_full_sync.isoformat() if server.last_full_sync else None,
        "invite_url": api.bot_invite_url(s.client_id, server.guild_id) if s.client_id else None,
        "mappings": [
            {"id": m.pk, "kind": "group" if m.group_id else "state", "target_id": m.group_id or m.state_id,
             "target": m.group.name if m.group_id else m.state.name, "role_id": m.role_id, "role_name": m.role_name}
            for m in mappings
        ],
        "stats": {"joined": memberships.count(), "errors": memberships.exclude(sync_error="").count()},
    }


def membership_out(m: ServerMembership, viewer=None) -> dict:
    from conduit.eve.models import portrait_url

    u = m.account.user
    names = dict(RoleMapping.objects.filter(server_id=m.server_id).values_list("role_id", "role_name"))
    return {
        "id": m.pk, "discord_id": m.account.discord_id, "username": m.account.username, "avatar": m.account.avatar_url,
        "user": {"id": u.pk, "name": u.display_name, "portrait": portrait_url(u.main_character_id or 1, 64)},
        "may_join": may_join(u, m.server), "on_server": m.on_server, "was_on_server": m.was_on_server,
        "nickname": m.nickname, "role_names": sorted({names.get(r) or r for r in m.roles}),
        "joined_at": m.joined_at.isoformat(), "synced_at": m.synced_at.isoformat() if m.synced_at else None,
        "error": m.sync_error,
    }
