"""Recruitment: applying, reviewing, deciding.

Anyone signed in can apply (usually guests who just logged in with EVE). People with
``recruit.review_applications`` see the queue, each applicant's characters (and, while the application is open,
their full character sheets), write internal notes or messages to the applicant, and accept or reject. Accepting
adds the applicant to the form's groups.
"""

from __future__ import annotations

import uuid

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from django.utils import timezone

from conduit.accounts.models import Character
from conduit.audit.services import record
from conduit.eve.models import portrait_url
from conduit.events import bus
from conduit.notify.services import notify, users_with_perm

from .models import Application, Comment, Form, RecruitSettings

KINDS = ("text", "long", "yesno", "choice")
REVIEW_PERM = "recruit.review_applications"
#: How long someone who withdrew or was rejected waits before applying again. Every application tells all the
#: recruiters (and may ping Discord), and anyone with an EVE account can apply.
REAPPLY_AFTER = timedelta(hours=1)
#: The most messages an applicant can write on their application in ``MESSAGES_PER``: each one notifies recruiters.
MAX_MESSAGES = 5
MESSAGES_PER = timedelta(minutes=10)


class RecruitError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


# --- character sheet access ----------------------------------------------------------------------------------


def recruiter_can_view(user, character) -> bool:
    """Recruiters may read the sheets of anyone with an open application (Plugin.sheet_access)."""
    return user.has_perm(REVIEW_PERM) and Application.objects.filter(user_id=character.user_id, status__in=Application.OPEN).exists()


# --- forms ---------------------------------------------------------------------------------------------------


def clean_questions(raw) -> list[dict]:
    if not isinstance(raw, list) or len(raw) > 50:
        raise RecruitError("A form has up to 50 questions")
    out = []
    for q in raw:
        if not isinstance(q, dict):
            raise RecruitError("Bad question")
        label = str(q.get("label", "")).strip()[:300]
        kind = q.get("kind", "text")
        if not label:
            raise RecruitError("Every question needs a label")
        if kind not in KINDS:
            raise RecruitError(f"Unknown question type {kind!r}")
        choices = [str(c).strip()[:100] for c in q.get("choices") or [] if str(c).strip()][:20] if kind == "choice" else []
        if kind == "choice" and len(choices) < 2:
            raise RecruitError(f"“{label}” needs at least two choices")
        qid = str(q.get("id") or "")[:40] or uuid.uuid4().hex[:8]
        out.append({"id": qid, "label": label, "help": str(q.get("help", "")).strip()[:300], "kind": kind,
                    "choices": choices, "required": bool(q.get("required"))})
    if len({q["id"] for q in out}) != len(out):
        raise RecruitError("Two questions have the same id")
    return out


def form_out(form: Form, *, admin: bool = False) -> dict:
    out = {"id": form.pk, "name": form.name, "description": form.description, "questions": form.questions, "open": form.open}
    if admin:
        out["accept_groups"] = [{"id": g.pk, "name": g.name} for g in form.accept_groups.all()]
        out["applications"] = form.applications.count()
        out["order"] = form.order
    return out


def _check_admin_groups(groups, by) -> None:
    """Accepting into a group with administrator permissions would make the applicant an administrator, so only people
    who manage access may set such a group on a form, or accept anyone into one (EvE Conduit before 0.5.18 didn't
    check that for plugins)."""
    from conduit.access.services import admin_permissions_in

    if by.has_perm("site.manage_access"):
        return
    for g in groups:
        if admin_permissions_in(g.permissions.all()):
            raise RecruitError(f"{g.name} grants administrator permissions, so only an administrator can use it here", 403)


def _profile(group):
    from conduit.access.models import GroupProfile

    return GroupProfile.objects.filter(group=group).first()


def _check_new_groups(groups, by) -> None:
    """Groups being put on a form. Accepting adds people to them without the core's own "add member" checks, so
    the form mustn't offer a way round those: a smart group's members come from its rules alone, and whoever puts a
    group on a form must have a say over who is in it (they manage access, or lead the group)."""
    manages = by.has_perm("site.manage_access")
    for g in groups:
        profile = _profile(g)
        if profile is not None and profile.auto:
            raise RecruitError(f"{g.name} is a smart group: its rules decide who is in it, so a form can't add people to it")
        if not manages and not (profile is not None and profile.is_leader(by)):
            raise RecruitError(f"Only someone who manages access, or a leader of {g.name}, can put that group on a form", 403)


def group_refusal(group, user, by=None) -> str:
    """Why accepting can't add ``user`` to ``group`` right now (the same checks the core's "add member" makes), or "".

    Like a leader adding someone, the group's own requirements must pass; only someone who manages access may add a
    person who doesn't meet them."""
    from conduit.access import groups as access_groups

    profile = _profile(group)
    if profile is None:
        return ""
    if profile.auto:
        return "it's a smart group, filled by its rules"
    if not profile.allows(user):
        return "their state isn't allowed in this group"
    if by is None or not by.has_perm("site.manage_access"):
        problems = access_groups.failed_requirements(user, profile)
        if problems:
            return "they don't meet the group's requirements: " + "; ".join(problems)
    return ""


def save_form(form: Form | None, data: dict, by, request=None) -> Form:
    name = str(data.get("name", "")).strip()[:100]
    if not name:
        raise RecruitError("Give the form a name")
    questions = clean_questions(data.get("questions", []))
    groups = list(Group.objects.filter(pk__in=data.get("accept_groups") or []))
    _check_admin_groups(groups, by)
    # Groups already on the form stay when someone changes its questions; only new ones are checked.
    have = set(form.accept_groups.values_list("pk", flat=True)) if form is not None and form.pk else set()
    _check_new_groups([g for g in groups if g.pk not in have], by)
    with transaction.atomic():
        form = form or Form()
        form.name = name
        form.description = str(data.get("description", "")).strip()[:4000]
        form.questions = questions
        form.open = bool(data.get("open", True))
        form.order = int(data.get("order") or 0)
        form.save()
        form.accept_groups.set(groups)
    record("recruit.form_saved", f"saved recruitment form {form.name}", request=request, actor=by, target_type="plugin",
           details={"form_id": form.pk})
    return form


# --- Discord ----------------------------------------------------------------------------------------------------


def discord_plugin() -> dict:
    """Where the Discord plugin stands, for the settings page: it must be installed, on and set up."""
    from conduit.plugins import registry
    from conduit.plugins.services import is_enabled

    installed = "discord" in registry.installed()
    enabled = installed and is_enabled("discord")
    configured = False
    if enabled:
        from conduit_discord.models import DiscordSettings

        configured = DiscordSettings.load().configured
    return {"installed": installed, "enabled": enabled, "configured": configured}


def discord_required() -> bool:
    """The Require Discord option is on and the Discord plugin can check it; otherwise nobody is held back."""
    return RecruitSettings.load().require_discord and discord_plugin()["configured"]


def save_settings(require_discord: bool, by, request=None) -> RecruitSettings:
    s = RecruitSettings.load()
    if require_discord and not discord_plugin()["installed"]:
        raise RecruitError("Install the Discord plugin first: Administration → Plugins")
    s.require_discord = require_discord
    s.save()
    record("recruit.settings_saved", f"turned Require Discord {'on' if require_discord else 'off'} for recruitment",
           request=request, actor=by, target_type="plugin", details={"require_discord": require_discord})
    return s


def settings_out() -> dict:
    return {"require_discord": RecruitSettings.load().require_discord, "discord_plugin": discord_plugin()}


def discord_status(user, fresh: bool = False) -> dict:
    """Whether the user has linked Discord and is on the server. ``ok`` is True when both are.

    The apply page asks on every load, so the answer from Discord is kept for a short while (``fresh`` asks Discord
    again, as applying does): otherwise reloading the page would make the bot call Discord without limit.
    """
    from django.core.cache import cache

    from conduit_discord import discord_api
    from conduit_discord.models import DiscordAccount, DiscordSettings

    acct = DiscordAccount.objects.filter(user=user).first()
    out = {"linked": acct is not None, "username": acct.username if acct else None, "on_server": False, "error": ""}
    if acct is not None:
        key = f"recruit:discord-member:{user.pk}:{acct.discord_id}"
        cached = None if fresh else cache.get(key)
        if cached is not None:
            out["on_server"] = cached
        else:
            s = DiscordSettings.load()
            try:
                out["on_server"] = discord_api.member(s.bot_token, s.guild_id, acct.discord_id) is not None
                # Someone who just joined shouldn't wait long to see it; someone on the server rarely leaves.
                cache.set(key, out["on_server"], timeout=300 if out["on_server"] else 20)
            except discord_api.DiscordError:
                out["error"] = "Couldn't reach Discord to check; try again in a minute"
    out["ok"] = out["linked"] and out["on_server"]
    return out


def check_discord(user) -> None:
    if not discord_required():
        return
    status = discord_status(user, fresh=True)
    if status["error"]:
        raise RecruitError(status["error"], 503)
    if not status["linked"]:
        raise RecruitError("Link your Discord account (on the Discord page) before you apply", 403)
    if not status["on_server"]:
        raise RecruitError("Join our Discord server (on the Discord page) before you apply", 403)


# --- referrers ----------------------------------------------------------------------------------------------------


#: Letters to type before the referrer box searches.
REFERRER_MIN_QUERY = 3


def find_referrers(q: str, user) -> list[dict]:
    """Members whose main character's name contains ``q``, for the applicant's "Who referred you?" box.

    Only main names are searched: matching alts would tell an applicant who owns which alt. The page is open to
    guests, so this only answers someone who could fill in that box right now (a form is open and they have no
    application in progress) and for at least three letters: a list of members isn't handed to every visitor.
    """
    from conduit.access.services import site_members

    q = (q or "").strip()
    if len(q) < REFERRER_MIN_QUERY:
        return []
    if not Form.objects.filter(open=True).exists() or open_application(user):
        return []
    qs = (site_members().filter(main_character__name__icontains=q).exclude(pk=user.pk)
          .select_related("main_character").order_by("main_character__name")[:10])
    return [referrer_out(u) for u in qs]


def referrer_out(u) -> dict:
    return {"id": u.pk, "name": u.display_name,
            "portrait": portrait_url(u.main_character_id, 64) if u.main_character_id else None}


def clean_referrer(user, referrer_id):
    from conduit.access.services import is_site_member

    if not referrer_id:
        return None
    referrer = get_user_model().objects.filter(pk=referrer_id).select_related("state", "main_character").first()
    if referrer is None or referrer.pk == user.pk or not is_site_member(referrer):
        raise RecruitError("Pick who referred you from the list, or leave it empty")
    return referrer


def referral_stats(user) -> dict:
    """What a member's referrals came to: people referred, recruited (accepted), still in progress, not accepted."""
    apps = list(Application.objects.filter(referrer=user).select_related("form", "user__main_character"))
    people = {a.user_id for a in apps}
    recruited = {a.user_id for a in apps if a.status == Application.Status.ACCEPTED}
    return {
        "referred": len(people),
        "recruited": len(recruited),
        "in_progress": sum(1 for a in apps if a.is_open),
        "not_accepted": sum(1 for a in apps if a.status in (Application.Status.REJECTED, Application.Status.WITHDRAWN)),
        "referrals": [
            {"id": a.pk, "user": referrer_out(a.user), "form": a.form.name, "status": a.status,
             "created_at": a.created_at.isoformat(), "decided_at": a.decided_at.isoformat() if a.decided_at else None}
            for a in apps
        ],
    }


# --- applying -------------------------------------------------------------------------------------------------


def open_application(user) -> Application | None:
    return Application.objects.filter(user=user, status__in=Application.OPEN).select_related("form").first()


def clean_answers(form: Form, raw) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for q in form.questions:
        kind = q.get("kind", "text")
        value = raw.get(q["id"])
        if kind == "yesno":
            value = None if value in (None, "") else bool(value)
        elif value is not None:
            value = str(value).strip()[: 300 if kind != "long" else 10000]
            if kind == "choice" and value and value not in q.get("choices", []):
                raise RecruitError(f"Pick one of the choices for “{q['label']}”")
        if q.get("required") and value in (None, ""):
            raise RecruitError(f"Please answer “{q['label']}”")
        out[q["id"]] = value
    return out


@transaction.atomic
def apply(user, form: Form, answers, referrer_id: int | None = None) -> Application:
    if not form.open:
        raise RecruitError("This form isn't taking applications right now")
    # Lock the applicant's row so two applies sent at once can't both pass the check below.
    get_user_model().objects.select_for_update().filter(pk=user.pk).first()
    if open_application(user):
        raise RecruitError("You already have an application in progress")
    closed = (Application.objects.filter(user=user, status__in=(Application.Status.WITHDRAWN, Application.Status.REJECTED),
                                         decided_at__gt=timezone.now() - REAPPLY_AFTER).order_by("-decided_at").first())
    if closed is not None:
        minutes = int((closed.decided_at + REAPPLY_AFTER - timezone.now()).total_seconds() // 60) + 1
        raise RecruitError(f"You can apply again in {minutes} minute{'s' if minutes != 1 else ''}", 429)
    check_discord(user)
    referrer = clean_referrer(user, referrer_id)
    app = Application.objects.create(user=user, form=form, answers=clean_answers(form, answers), referrer=referrer)
    reviewers = [u for u in users_with_perm(REVIEW_PERM) if u.pk != user.pk]
    notify(reviewers, f"New application from {user.display_name}", form.name, link=f"/p/recruit/applications/{app.pk}",
           category="p.recruit", data={"application_id": app.pk})
    bus.emit("recruit.application_submitted", user_id=user.pk, user=user.display_name, form=form.name, application_id=app.pk,
             link=f"/p/recruit/applications/{app.pk}", summary=f"{user.display_name} applied: {form.name}")
    record("recruit.applied", f"applied to {form.name}", actor=user, target_type="plugin", details={"application_id": app.pk})
    return app


def _lock(app: Application) -> None:
    """Lock the application's row and re-read it, so two decisions (or a decision and a withdrawal) sent at once
    can't both pass the "still open" check. Call inside a transaction."""
    Application.objects.select_for_update().filter(pk=app.pk).first()
    app.refresh_from_db()


@transaction.atomic
def withdraw(user, app: Application) -> Application:
    if app.user_id != user.pk:
        raise RecruitError("Not your application", 403)
    _lock(app)
    if not app.is_open:
        raise RecruitError("This application is already closed")
    app.status = Application.Status.WITHDRAWN
    app.decided_at = timezone.now()
    app.save(update_fields=["status", "decided_at", "updated_at"])
    Comment.objects.create(application=app, author=user, text="Withdrew the application", event="withdrawn")
    if app.reviewer_id:
        notify(app.reviewer_id, f"{user.display_name} withdrew their application", link=f"/p/recruit/applications/{app.pk}", category="p.recruit")
    return app


# --- reviewing ---------------------------------------------------------------------------------------------------


@transaction.atomic
def claim(app: Application, by) -> Application:
    if app.user_id == by.pk:
        raise RecruitError("You can't review your own application", 403)
    _lock(app)
    if not app.is_open:
        raise RecruitError("This application is closed")
    app.reviewer = by
    app.status = Application.Status.REVIEW
    app.save(update_fields=["reviewer", "status", "updated_at"])
    Comment.objects.create(application=app, author=by, text="Took this application", internal=True, event="claimed")
    return app


def comment(app: Application, by, text: str, internal: bool) -> Comment:
    text = (text or "").strip()[:10000]
    if not text:
        raise RecruitError("Write something first")
    is_reviewer = by.has_perm(REVIEW_PERM)
    if app.user_id != by.pk and not is_reviewer:
        raise RecruitError("Not your application", 403)
    if app.user_id == by.pk and not app.is_open:
        # Each message notifies the recruiters; a closed application is over (apply again instead).
        raise RecruitError("This application is closed")
    internal = internal and is_reviewer and app.user_id != by.pk
    if app.user_id == by.pk:
        recent = app.comments.filter(author=by, event="", created_at__gt=timezone.now() - MESSAGES_PER).count()
        if recent >= MAX_MESSAGES:
            raise RecruitError("That's a lot of messages; give the recruiters a few minutes to answer", 429)
    c = Comment.objects.create(application=app, author=by, text=text, internal=internal)
    link = f"/p/recruit/applications/{app.pk}"
    if app.user_id == by.pk:
        targets = [app.reviewer_id] if app.reviewer_id else [u for u in users_with_perm(REVIEW_PERM) if u.pk != by.pk]
        notify(targets, f"{by.display_name} wrote on their application", text[:300], link=link, category="p.recruit")
    elif not internal:
        notify(app.user_id, "A recruiter wrote to you", text[:300], link="/p/recruit", category="p.recruit")
    return c


@transaction.atomic
def decide(app: Application, by, accept: bool, message: str = "", request=None) -> Application:
    from conduit.access import groups as access_groups

    _lock(app)
    if not app.is_open:
        raise RecruitError("This application is already closed")
    if accept:
        _check_admin_groups(app.form.accept_groups.all(), by)
    app.status = Application.Status.ACCEPTED if accept else Application.Status.REJECTED
    app.decided_at = timezone.now()
    app.decided_by = by
    app.reviewer = app.reviewer or by
    app.save()
    added, skipped = [], []
    if accept:
        for group in app.form.accept_groups.all():
            # The group's own rules hold here too: accepted as a guest, they can't be in a members-only group yet.
            reason = group_refusal(group, app.user, by)
            if reason:
                skipped.append({"group": group.name, "reason": reason})
                continue
            try:
                if access_groups.add_member(app.user, group, "admin", request=request, actor=by, note="accepted recruit"):
                    added.append(group.name)
            except access_groups.GroupError as exc:
                raise RecruitError(f"Couldn't add them to {group.name}: {exc}", 403) from None
    verb = "accepted" if accept else "rejected"
    Comment.objects.create(application=app, author=by, text=message.strip()[:10000] or verb.capitalize(), event=verb)
    if skipped:
        Comment.objects.create(application=app, author=by, internal=True, text="Not added to " + "; ".join(
            f"{x['group']} ({x['reason']})" for x in skipped) + ". Add them under Groups once they may be in it.")
    #: For the reviewer who decided: the form's groups the applicant wasn't added to, and why.
    app.groups_skipped = skipped
    title = "Welcome aboard! Your application was accepted" if accept else "Your application was not accepted"
    notify(app.user_id, title, message.strip()[:300] or app.form.name, link="/p/recruit", level="success" if accept else "info",
           category="p.recruit", force=True)
    bus.emit("recruit.application_decided", user_id=app.user_id, user=app.user.display_name, form=app.form.name,
             application_id=app.pk, accepted=accept, by=by.display_name, groups=added, referrer_id=app.referrer_id,
             summary=f"{by.display_name} {verb} {app.user.display_name} ({app.form.name})")
    record(f"recruit.{verb}", f"{verb} {app.user.display_name}'s application", request=request, actor=by, target=app.user,
           details={"application_id": app.pk, "groups": added, "groups_skipped": [x["group"] for x in skipped]})
    return app


# --- what pages show -----------------------------------------------------------------------------------------------


def characters_out(user) -> list[dict]:
    """The applicant's characters at a glance: corporation, skill points, wallet, age, security status, kills."""
    from conduit.sheet.killmails.models import CharacterKillmail

    chars = list(
        Character.objects.filter(user=user)
        .select_related("corporation", "alliance", "token", "skill_summary", "wallet", "info")
        .order_by("name")
    )
    kills = {}
    for cid, is_loss in CharacterKillmail.objects.filter(character__in=chars).values_list("character_id", "is_loss"):
        k = kills.setdefault(cid, [0, 0])
        k[1 if is_loss else 0] += 1
    out = []
    for c in chars:
        info = getattr(c, "info", None)
        skills = getattr(c, "skill_summary", None)
        wallet = getattr(c, "wallet", None)
        token = getattr(c, "token", None)
        out.append({
            "id": c.pk,
            "name": c.name,
            "portrait": portrait_url(c.pk, 64),
            "main": c.pk == user.main_character_id,
            "corporation": c.corporation.name if c.corporation else None,
            "alliance": c.alliance.name if c.alliance else None,
            "total_sp": skills.total_sp if skills else None,
            "wallet": float(wallet.balance) if wallet else None,
            "birthday": info.birthday.isoformat() if info and info.birthday else None,
            "security_status": info.security_status if info else None,
            "kills": kills.get(c.pk, [0, 0])[0],
            "losses": kills.get(c.pk, [0, 0])[1],
            "login_ok": bool(token and token.valid),
        })
    return out


def comment_out(c: Comment) -> dict:
    return {"id": c.pk, "author": c.author.display_name if c.author else "Someone", "author_id": c.author_id,
            "portrait": portrait_url(c.author.main_character_id, 64) if c.author and c.author.main_character_id else None,
            "text": c.text, "internal": c.internal, "event": c.event, "created_at": c.created_at.isoformat()}


def _decision_message(app: Application) -> str:
    """What the recruiter wrote when accepting or rejecting (the applicant sees it)."""
    if app.status not in (Application.Status.ACCEPTED, Application.Status.REJECTED):
        return ""
    c = app.comments.filter(event=app.status).order_by("-created_at").first()
    return c.text if c and c.text not in ("Accepted", "Rejected") else ""


def application_out(app: Application, viewer, *, detail: bool = False) -> dict:
    is_recruiter = viewer.has_perm(REVIEW_PERM) and viewer.pk != app.user_id
    out = {
        "id": app.pk,
        "status": app.status,
        "form": {"id": app.form_id, "name": app.form.name},
        "user": {"id": app.user_id, "name": app.user.display_name,
                 "portrait": portrait_url(app.user.main_character_id, 128) if app.user.main_character_id else None},
        "reviewer": app.reviewer.display_name if app.reviewer else None,
        "reviewer_id": app.reviewer_id,
        "referrer": referrer_out(app.referrer) if app.referrer else None,
        "created_at": app.created_at.isoformat(),
        "updated_at": app.updated_at.isoformat(),
        "decided_at": app.decided_at.isoformat() if app.decided_at else None,
        "decision_message": _decision_message(app),
    }
    if detail:
        out["questions"] = [{**q, "answer": app.answers.get(q["id"])} for q in app.form.questions]
        comments = app.comments.select_related("author").all()
        out["comments"] = [comment_out(c) for c in comments if is_recruiter or not c.internal]
        if is_recruiter:
            # Live character data (wallet, skill points...) only while the application is being decided, like the
            # character sheets themselves; not for every past applicant forever.
            out["characters"] = characters_out(app.user) if app.is_open else []
            out["accept_groups"] = [g.name for g in app.form.accept_groups.all()]
            out["history"] = [
                {"id": a.pk, "status": a.status, "form": a.form.name, "created_at": a.created_at.isoformat()}
                for a in Application.objects.filter(user_id=app.user_id).exclude(pk=app.pk).select_related("form")
            ]
    return out
