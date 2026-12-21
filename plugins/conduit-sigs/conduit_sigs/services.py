"""SIGs: programs, requests, automatic checks, votes and vouches, and moving people between the stage groups.

A program is one special interest group, open to a coalition (alliances and corporations, or states and groups).
Someone asks to join from the program's own link (or a vetter opens a request for them), the automatic checks run,
and the program's vetters vote. Enough approvals (and vouches, when needed) and no veto approve the request: the
candidate leaves the program's Candidate group and joins its Probation or Vetted group. Group changes drive Discord
roles, so that is all it takes to open the SIG's channels. Leaving the coalition takes them out again.

Privacy: the candidate never sees votes, internal notes, vouches or who the vetters are. Vetters only see programs
whose vetter group they are in.
"""

from __future__ import annotations

import logging
import re
import uuid
from datetime import timedelta

from conduit.accounts.models import Character
from conduit.audit.services import record
from conduit.eve.models import portrait_url
from conduit.events import bus
from conduit.notify.services import notify, users_with_perm
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from . import requirements as reqs
from .models import Membership, Message, Program, RemovalBatch, Request, Vote, Vouch

log = logging.getLogger(__name__)

KINDS = ("text", "long", "yesno", "choice")
REQUEST_PERM = "sigs.request"
VET_PERM = "sigs.vet"
MANAGE_PERM = "sigs.manage_programs"
SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$")
#: How long someone who withdrew or was rejected waits before asking the same program again.
ASK_AGAIN_AFTER = timedelta(hours=1)
#: The most messages a candidate can write on their request in ``MESSAGES_PER``: each one notifies the vetters.
MAX_MESSAGES = 5
MESSAGES_PER = timedelta(minutes=10)
#: Letters to type before the people search answers.
PEOPLE_MIN_QUERY = 3
#: The safety brake only holds when at least this many people would go at once.
BRAKE_MINIMUM = 5
CATEGORY = "p.sigs"
LEFT = "left_coalition"


class SigError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


# --- who is who ------------------------------------------------------------------------------------------------


def is_vetter(user, program: Program) -> bool:
    """Holds sigs.vet and is in this program's vetter group. Nobody vets a program without a vetter group."""
    if not user.is_authenticated or not program.vetter_group_id or not user.has_perm(VET_PERM):
        return False
    return user.groups.filter(pk=program.vetter_group_id).exists()


def vetter_programs(user):
    """The programs ``user`` vets. Being a vetter for one program shows nothing about the others."""
    if not user.is_authenticated or not user.has_perm(VET_PERM):
        return Program.objects.none()
    return Program.objects.filter(vetter_group__in=user.groups.all())


#: The event of the message that records an invited candidate taking part in their request (see ``took_part``).
TOOK_PART = "took_part"


def vetter_can_view(user, character) -> bool:
    """Plugin.sheet_access: a program's vetters may read a candidate's sheets while their request in it is open.

    A request a vetter opened for someone (an invite) only counts once the candidate has taken part in it (saved
    their answers or written to the vetters): otherwise any vetter could read anyone's sheets in the coalition, our
    own members' included, just by opening a request for them."""
    if character.user_id is None or character.user_id == user.pk:
        return False
    return (Request.objects.filter(user_id=character.user_id, status__in=Request.OPEN_STATES, program__in=vetter_programs(user))
            .filter(took_part_q()).exists())


def has_taken_part(req: Request) -> bool:
    """They asked themselves (or it's a re-vet), or, for an invite, they have answered or written to the vetters.
    Until then the vetters see only the main character's name and corporation: no characters, checks, requirements
    or earlier requests, and the person is in no stage group."""
    return req.opened_by_id is None or req.messages.filter(author_id=req.user_id, event__in=PART_EVENTS).exists()


#: The candidate's own messages that count as taking part: what they wrote, and the took-part mark. Withdrawing doesn't.
PART_EVENTS = ("", TOOK_PART)


def took_part_q() -> Q:
    """``has_taken_part`` as a filter on requests."""
    return Q(opened_by__isnull=True) | Q(messages__author_id=F("user_id"), messages__event__in=PART_EVENTS)


@transaction.atomic
def took_part(req: Request, user) -> None:
    """The candidate of an invited request took part in it, so its vetters may now open their sheets (the request
    page told them so). Recorded once, as a message on the request. Only now are they put in the Candidate group and
    the checks run: being invited alone shares nothing about them."""
    if req.opened_by_id is None or req.user_id != user.pk:
        return
    _lock(req)
    if has_taken_part(req):
        return
    Message.objects.create(request=req, author=user, text="Took part in the request (the vetters may now open the "
                           "character sheets)", event=TOOK_PART)
    if req.kind == Request.Kind.NEW:
        _add(req, req.program.candidate_group, None, f"took part in a {req.program.name} request")
    run_checks(req)


def membership(user, program: Program) -> Membership | None:
    return Membership.objects.filter(user=user, program=program).exclude(stage=Membership.Stage.ENDED).first()


def is_vetted(user, program_id: int, include_probation: bool = False) -> bool:
    stages = [Membership.Stage.VETTED] + ([Membership.Stage.PROBATION] if include_probation else [])
    return Membership.objects.filter(user=user, program_id=program_id, stage__in=stages).exists()


def can_vouch(user, program: Program) -> bool:
    return program.vouches_allowed and is_vetted(user, program.pk)


def _characters_ever(user_id: int) -> set[int]:
    """Characters on the account now, ever added to it, or moved into or out of it by an administrator."""
    from conduit.audit.models import AuditEvent

    ids = set(Character.objects.filter(user_id=user_id).values_list("pk", flat=True))
    for t in AuditEvent.objects.filter(action="character.added", actor_id=user_id).values_list("target_id", flat=True):
        if str(t).isdigit():
            ids.add(int(t))
    moves = AuditEvent.objects.filter(action="account.characters_moved").filter(
        Q(details__from_user_id=user_id) | Q(details__to_user_id=user_id))
    for details in moves.values_list("details", flat=True):
        ids.update(int(c) for c in (details or {}).get("characters", []) if str(c).isdigit())
    return ids


def shares_character(a_id: int, b_id: int) -> bool:
    """The same person, or two accounts that have held the same character (an alt moved between them)."""
    return a_id == b_id or bool(_characters_ever(a_id) & _characters_ever(b_id))


# --- who may ask -------------------------------------------------------------------------------------------------


def in_coalition(program: Program, user) -> bool:
    """Measured on the main character, like states: its alliance or corporation is on the program's list, or the
    account is in one of the program's states or groups. A program with no list at all takes everyone."""
    if not program.has_coalition:
        return True
    main = user.main_character
    if main is not None:
        if main.alliance_id and program.allowed_alliances.filter(pk=main.alliance_id).exists():
            return True
        if main.corporation_id and program.allowed_corporations.filter(pk=main.corporation_id).exists():
            return True
    if user.state_id and program.allowed_states.filter(pk=user.state_id).exists():
        return True
    return user.groups.filter(pk__in=program.allowed_groups.values("pk")).exists()


def coalition_q(program: Program) -> Q:
    """``in_coalition`` as a filter on accounts (everyone for a program with no list)."""
    if not program.has_coalition:
        return Q()
    return (Q(main_character__alliance_id__in=program.allowed_alliances.values("pk"))
            | Q(main_character__corporation_id__in=program.allowed_corporations.values("pk"))
            | Q(state_id__in=program.allowed_states.values("pk"))
            | Q(pk__in=get_user_model().objects.filter(groups__in=program.allowed_groups.values("pk")).values("pk")))


def ask_refusal(program: Program, user) -> str:
    """Why ``user`` can't ask to join ``program`` themselves (requirements aside), or ""."""
    if not program.open or not program.link_enabled:
        return f"{program.name} isn't taking requests right now."
    if program.invite_only:
        return f"{program.name} is invite only: its vetters open requests for the people they want."
    if not user.has_perm(REQUEST_PERM):
        return "Your account can't ask to join SIGs on this site."
    if not in_coalition(program, user):
        return f"{program.name} is only open to the coalition, and your main character's alliance isn't on its list."
    return ""


# --- programs --------------------------------------------------------------------------------------------------


def clean_questions(raw) -> list[dict]:
    if not isinstance(raw, list) or len(raw) > 50:
        raise SigError("A program has up to 50 questions")
    out = []
    for q in raw:
        if not isinstance(q, dict):
            raise SigError("Bad question")
        label = str(q.get("label", "")).strip()[:300]
        kind = q.get("kind", "text")
        if not label:
            raise SigError("Every question needs a label")
        if kind not in KINDS:
            raise SigError(f"Unknown question type {kind!r}")
        choices = [str(c).strip()[:100] for c in q.get("choices") or [] if str(c).strip()][:20] if kind == "choice" else []
        if kind == "choice" and len(choices) < 2:
            raise SigError(f"“{label}” needs at least two choices")
        qid = str(q.get("id") or "")[:40] or uuid.uuid4().hex[:8]
        out.append({"id": qid, "label": label, "help": str(q.get("help", "")).strip()[:300], "kind": kind,
                    "choices": choices, "required": bool(q.get("required"))})
    if len({q["id"] for q in out}) != len(out):
        raise SigError("Two questions have the same id")
    return out


def _check_admin_groups(groups, by) -> None:
    """A stage group with administrator permissions would make every approved candidate an administrator, so only
    people who manage access may put one on a program, or approve anyone into one (the same rule as Recruitment)."""
    from conduit.access.services import admin_permissions_in

    if by is None or by.has_perm("site.manage_access"):
        return
    for g in groups:
        if g is not None and admin_permissions_in(g.permissions.all()):
            raise SigError(f"{g.name} grants administrator permissions, so only an administrator can use it here", 403)


def _profile(group):
    from conduit.access.models import GroupProfile

    return GroupProfile.objects.filter(group=group).first()


def _check_new_groups(groups, by) -> None:
    """Stage groups being put on a program. The program adds people to them without the core's "add member" checks,
    so it mustn't be a way round those: a smart group's members come from its rules alone, and whoever puts a group
    on a program must have a say over who is in it (they manage access, or lead the group)."""
    manages = by.has_perm("site.manage_access")
    for g in groups:
        profile = _profile(g)
        if profile is not None and profile.auto:
            raise SigError(f"{g.name} is a smart group: its rules decide who is in it, so a program can't move people into it")
        if not manages and not (profile is not None and profile.is_leader(by)):
            raise SigError(f"Only someone who manages access, or a leader of {g.name}, can make it a stage group", 403)


def group_refusal(group, user, by=None) -> str:
    """Why the program can't add ``user`` to ``group`` right now (the core's own "add member" checks), or "".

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


STAGE_FIELDS = ("candidate_group", "probation_group", "vetted_group")


def _int(v, default=0, lo=0, hi=10_000) -> int:
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


def clean_slug(raw, program: Program | None = None) -> str:
    slug = str(raw or "").strip().lower()
    if not SLUG_RE.match(slug):
        raise SigError("The link name takes lowercase letters, digits and dashes (up to 40), e.g. blops")
    if Program.objects.filter(slug=slug).exclude(pk=program.pk if program and program.pk else None).exists():
        raise SigError(f"Another program already uses the link name “{slug}”")
    return slug


def save_program(program: Program | None, data: dict, by, request=None) -> Program:
    from conduit.access.models import State
    from conduit.eve.models import EveAlliance, EveCorporation

    name = str(data.get("name", "")).strip()[:100]
    if not name:
        raise SigError("Give the program a name")
    slug = clean_slug(data.get("slug"), program)
    questions = clean_questions(data.get("questions", []))
    try:
        ruleset = reqs.clean_requirements(data.get("requirements") or {}, by, current=program.requirements if program else None)
    except reqs.RequirementsError as exc:
        raise SigError(str(exc), exc.status) from None

    def group(field):
        gid = data.get(field)
        if not gid:
            return None
        g = Group.objects.filter(pk=gid).first()
        if g is None:
            raise SigError("That group doesn't exist")
        return g

    stage = {f: group(f) for f in STAGE_FIELDS}
    vetter_group = group("vetter_group")
    if stage["candidate_group"] is None or stage["vetted_group"] is None:
        raise SigError("Pick a Candidate group and a Vetted group")
    picked = [g.pk for g in stage.values() if g is not None]
    if len(set(picked)) != len(picked):
        raise SigError("Each stage needs its own group")
    if vetter_group is None:
        raise SigError("Pick the vetter group: only its members review this program's requests")
    if vetter_group.pk in picked:
        raise SigError("The vetter group can't also be a stage group")
    _check_admin_groups(stage.values(), by)
    for g in stage.values():
        profile = _profile(g) if g is not None else None
        if profile is not None and profile.joinable:
            raise SigError(f"{g.name} lets anyone allowed join it themselves, which would skip vetting. "
                           "Set it so people can't join it on their own first")
    # Groups already on the program stay when someone changes something else; only newly set ones are checked.
    new = [g for f, g in stage.items() if g is not None and (program is None or getattr(program, f"{f}_id") != g.pk)]
    _check_new_groups(new, by)

    scopes = [str(s).strip()[:100] for s in data.get("esi_scopes") or [] if str(s).strip()][:50]
    old_slug = program.slug if program else None
    with transaction.atomic():
        program = program or Program()
        program.name = name
        program.slug = slug
        program.description = str(data.get("description", "")).strip()[:20000]
        program.open = bool(data.get("open", True))
        program.link_enabled = bool(data.get("link_enabled", True))
        for f, g in stage.items():
            setattr(program, f, g)
        program.vetter_group = vetter_group
        program.approvals_needed = _int(data.get("approvals_needed", 2), 2, 1, 50)
        program.veto = bool(data.get("veto", True))
        program.vouches_allowed = bool(data.get("vouches_allowed", True))
        program.vouches_required = _int(data.get("vouches_required", 0), 0, 0, 20) if program.vouches_allowed else 0
        program.questions = questions
        program.esi_scopes = scopes
        program.requirements = ruleset
        program.show_requirements_public = bool(data.get("show_requirements_public", True))
        program.invite_only = bool(data.get("invite_only", False))
        program.probation_days = _int(data.get("probation_days", 0), 0, 0, 3650) if stage["probation_group"] else 0
        program.revet_days = _int(data.get("revet_days", 0), 0, 0, 3650)
        program.revet_grace_days = _int(data.get("revet_grace_days", 14), 14, 1, 365)
        program.brake_percent = _int(data.get("brake_percent", 25), 25, 0, 100)
        program.save()
        program.allowed_alliances.set(EveAlliance.objects.filter(pk__in=data.get("allowed_alliances") or []))
        program.allowed_corporations.set(EveCorporation.objects.filter(pk__in=data.get("allowed_corporations") or []))
        program.allowed_states.set(State.objects.filter(pk__in=data.get("allowed_states") or []))
        program.allowed_groups.set(Group.objects.filter(pk__in=data.get("allowed_groups") or []))
    record("sigs.program_saved", f"saved SIG program {program.name}", request=request, actor=by, target_type="plugin",
           details={"program_id": program.pk, "slug": program.slug, "old_slug": old_slug})
    return program


def set_link(program: Program, by, *, enabled: bool | None = None, slug: str | None = None, request=None) -> Program:
    """Switch the program's link on or off, or give it a new link name (the old link stops working)."""
    old = program.slug
    if slug is not None:
        program.slug = clean_slug(slug, program)
    if enabled is not None:
        program.link_enabled = enabled
    program.save(update_fields=["slug", "link_enabled"])
    record("sigs.link_changed", f"changed {program.name}'s link ({'on' if program.link_enabled else 'off'}, /{program.slug})",
           request=request, actor=by, target_type="plugin", details={"program_id": program.pk, "slug": program.slug, "old_slug": old})
    return program


def find_entities(q: str) -> list[dict]:
    """Alliances and corporations the site knows, for the coalition list."""
    from conduit.eve.models import EveAlliance, EveCorporation

    q = (q or "").strip()
    if len(q) < 2:
        return []
    out = [{"kind": "alliance", "id": a.pk, "name": a.name, "ticker": a.ticker}
           for a in EveAlliance.objects.filter(Q(name__icontains=q) | Q(ticker__iexact=q)).order_by("name")[:10]]
    out += [{"kind": "corporation", "id": c.pk, "name": c.name, "ticker": c.ticker}
            for c in EveCorporation.objects.filter(Q(name__icontains=q) | Q(ticker__iexact=q)).order_by("name")[:10]]
    return out


def _group_ref(g) -> dict | None:
    return {"id": g.pk, "name": g.name} if g is not None else None


def _entity(e) -> dict:
    return {"id": e.pk, "name": e.name, "ticker": getattr(e, "ticker", "")}


def program_public(p: Program) -> dict:
    """What the SIG's own public page shows, and nothing else: no vetters, counts or people."""
    from conduit.site.models import SiteSettings

    return {
        "name": p.name,
        "slug": p.slug,
        "description": p.description,
        "alliances": [_entity(a) for a in p.allowed_alliances.order_by("name")],
        "corporations": [_entity(c) for c in p.allowed_corporations.order_by("name")],
        "invite_only": p.invite_only,
        "taking_requests": p.open,
        "requirements": reqs.describe(p.requirements) if p.show_requirements_public else None,
        "site": SiteSettings.load().name,
    }


def program_out(p: Program, *, admin: bool = False) -> dict:
    out = {"id": p.pk, "name": p.name, "slug": p.slug, "description": p.description, "questions": p.questions,
           "invite_only": p.invite_only, "open": p.open, "esi_scopes": p.esi_scopes}
    if admin:
        out.update({
            "link_enabled": p.link_enabled,
            **{f: _group_ref(getattr(p, f)) for f in (*STAGE_FIELDS, "vetter_group")},
            "approvals_needed": p.approvals_needed, "veto": p.veto,
            "vouches_allowed": p.vouches_allowed, "vouches_required": p.vouches_required,
            "probation_days": p.probation_days, "revet_days": p.revet_days, "revet_grace_days": p.revet_grace_days,
            "brake_percent": p.brake_percent,
            "requirements": p.requirements, "requirements_text": reqs.describe(p.requirements),
            "show_requirements_public": p.show_requirements_public,
            "allowed_alliances": [_entity(a) for a in p.allowed_alliances.all()],
            "allowed_corporations": [_entity(c) for c in p.allowed_corporations.all()],
            "allowed_states": [{"id": s.pk, "name": s.name} for s in p.allowed_states.all()],
            "allowed_groups": [_group_ref(g) for g in p.allowed_groups.all()],
            "open_requests": p.requests.filter(status__in=Request.OPEN_STATES).count(),
            "members": p.memberships.exclude(stage=Membership.Stage.ENDED).count(),
            "requests": p.requests.count(),
            "pending_batch": batch_out(b) if (b := pending_batch(p)) else None,
        })
    return out


def delete_program(p: Program, by, request=None) -> None:
    if p.requests.exists():
        raise SigError("People have asked to join this program; close it instead of deleting it")
    record("sigs.program_deleted", f"deleted SIG program {p.name}", request=request, actor=by, target_type="plugin",
           details={"program_id": p.pk})
    p.delete()


# --- stage groups ----------------------------------------------------------------------------------------------


def _add(req: Request, group, by, note: str) -> str:
    """Put the candidate in a stage group. Returns why not, or "" (also when they're in it already)."""
    from conduit.access import groups as access_groups

    if group is None:
        return ""
    reason = group_refusal(group, req.user, by)
    if reason:
        Message.objects.create(request=req, author=None, internal=True,
                               text=f"Not added to {group.name} ({reason}). Add them under Groups once they may be in it.")
        return reason
    try:
        if by is not None:
            access_groups.add_member(req.user, group, "admin", actor=by, note=note)
        else:
            # Nobody approved it right now (a probation ending, a request opening): the system does it, and the core
            # refuses groups with administrator permissions on its own.
            access_groups.add_member(req.user, group, "auto", note=note)
    except access_groups.GroupError as exc:
        raise SigError(f"Couldn't add them to {group.name}: {exc}", 403) from None
    return ""


def _remove(user, group, note: str) -> None:
    """Through the core's membership service, so group.left fires and Discord roles follow at once."""
    from conduit.access import groups as access_groups

    if group is not None:
        access_groups.remove_member(user, group, "auto", note=note)


def _end_membership(m: Membership, reason: str) -> None:
    p = m.program
    _remove(m.user, p.probation_group, f"{p.name}: {reason}")
    _remove(m.user, p.vetted_group, f"{p.name}: {reason}")
    m.stage = Membership.Stage.ENDED
    m.ended_at = timezone.now()
    m.end_reason = reason
    m.save(update_fields=["stage", "ended_at", "end_reason"])


# --- asking ------------------------------------------------------------------------------------------------------


def clean_answers(program: Program, raw, *, require: bool = True) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for q in program.questions:
        kind = q.get("kind", "text")
        value = raw.get(q["id"])
        if kind == "yesno":
            value = None if value in (None, "") else bool(value)
        elif value is not None:
            value = str(value).strip()[: 300 if kind != "long" else 10000]
            if kind == "choice" and value and value not in q.get("choices", []):
                raise SigError(f"Pick one of the choices for “{q['label']}”")
        if require and q.get("required") and value in (None, ""):
            raise SigError(f"Please answer “{q['label']}”")
        out[q["id"]] = value
    return out


def open_request(user, program: Program) -> Request | None:
    return Request.objects.filter(user=user, program=program, status__in=Request.OPEN_STATES).first()


def _lock_user(user) -> None:
    get_user_model().objects.select_for_update().filter(pk=user.pk).first()


def vetters_of(program: Program, exclude=()) -> list:
    if not program.vetter_group_id:
        return []
    users = get_user_model().objects.filter(groups=program.vetter_group_id, is_active=True).exclude(pk__in=list(exclude))
    return [u for u in users if u.has_perm(VET_PERM)]


def managers() -> list:
    return users_with_perm(MANAGE_PERM)


def _link(req: Request) -> str:
    return f"/p/sigs/requests/{req.pk}"


def _open(user, program: Program, *, answers: dict, opened_by=None, kind=Request.Kind.NEW, due_at=None) -> Request:
    req = Request.objects.create(user=user, program=program, kind=kind, answers=answers, opened_by=opened_by, due_at=due_at,
                                 status=Request.Status.CHECKS)
    # An invite waits for the person to take part (took_part) before it puts them anywhere or looks at them.
    if opened_by is None:
        if kind == Request.Kind.NEW:
            _add(req, program.candidate_group, None, f"asked to join {program.name}")
        run_checks(req)
    req.status = Request.Status.VOTING
    req.save(update_fields=["status", "updated_at"])
    if program.requirements:
        reqs.queue_warm(user)
    return req


@transaction.atomic
def ask(user, program: Program, answers) -> Request:
    """The candidate asks to join (from the program's own link)."""
    refusal = ask_refusal(program, user)
    if refusal:
        raise SigError(refusal, 403)
    if not reqs.passes(user, program.requirements):
        raise SigError(f"You don't meet {program.name}'s requirements yet", 403)
    # Lock the candidate's row so two asks sent at once can't both pass the checks below.
    _lock_user(user)
    if open_request(user, program):
        raise SigError("You already asked to join this SIG; your request is open")
    if membership(user, program):
        raise SigError("You're already in this SIG")
    closed = (Request.objects.filter(user=user, program=program, status__in=(Request.Status.WITHDRAWN, Request.Status.REJECTED),
                                     decided_at__gt=timezone.now() - ASK_AGAIN_AFTER).order_by("-decided_at").first())
    if closed is not None:
        minutes = int((closed.decided_at + ASK_AGAIN_AFTER - timezone.now()).total_seconds() // 60) + 1
        raise SigError(f"You can ask again in {minutes} minute{'s' if minutes != 1 else ''}", 429)
    req = _open(user, program, answers=clean_answers(program, answers))
    _announce_new(req)
    record("sigs.requested", f"asked to join {program.name}", actor=user, target_type="plugin",
           details={"request_id": req.pk, "program_id": program.pk})
    return req


@transaction.atomic
def invite(program: Program, user, by, request=None) -> Request:
    """A vetter opens a request for someone (the only way in for invite-only programs)."""
    if not is_vetter(by, program):
        raise SigError("Only this program's vetters can open requests for people", 403)
    if user.pk == by.pk:
        raise SigError("You can't open a request for yourself", 403)
    if not user.is_active:
        raise SigError("That account is switched off")
    if not in_coalition(program, user):
        raise SigError(f"{user.display_name}'s main character isn't in an alliance or corporation on the program's list")
    _lock_user(user)
    if open_request(user, program):
        raise SigError(f"{user.display_name} already has an open request for {program.name}")
    if membership(user, program):
        raise SigError(f"{user.display_name} is already in {program.name}")
    req = _open(user, program, answers=clean_answers(program, {}, require=False), opened_by=by)
    notify(user, f"You've been invited to {program.name}", "Answer the questions on your request while the vetters look at it.",
           link=_link(req), category=CATEGORY, force=True)
    _announce_new(req, invited=True)
    record("sigs.invited", f"opened a {program.name} request for {user.display_name}", request=request, actor=by, target=user,
           details={"request_id": req.pk, "program_id": program.pk})
    return req


def _announce_new(req: Request, invited: bool = False) -> None:
    p, user = req.program, req.user
    notify(vetters_of(p, exclude=[user.pk]), f"New {p.name} request: {user.display_name}",
           "Opened by a vetter" if invited else "", link=_link(req), category=CATEGORY, data={"request_id": req.pk})
    bus.emit("sigs.requested", user_id=user.pk, user=user.display_name, program=p.name, program_id=p.pk, request_id=req.pk,
             link=_link(req), summary=f"A {p.name} request was opened for {user.display_name}" if invited
             else f"{user.display_name} asked to join {p.name}")


def save_answers(req: Request, user, answers) -> Request:
    """The candidate fills in or changes their answers while the request is open (e.g. after an invite)."""
    if req.user_id != user.pk:
        raise SigError("Not your request", 403)
    if not req.is_open:
        raise SigError("This request is closed")
    req.answers = clean_answers(req.program, answers)
    req.save(update_fields=["answers", "updated_at"])
    took_part(req, user)
    return req


def _lock(req: Request) -> None:
    """Lock the request's row and re-read it, so two decisions sent at once can't both pass the "still open" check."""
    Request.objects.select_for_update().filter(pk=req.pk).first()
    req.refresh_from_db()


@transaction.atomic
def withdraw(user, req: Request) -> Request:
    if req.user_id != user.pk:
        raise SigError("Not your request", 403)
    _lock(req)
    if not req.is_open:
        raise SigError("This request is already closed")
    if req.kind == Request.Kind.REVET:
        raise SigError("A re-vet can't be withdrawn; the vetters will get to it")
    _close(req, Request.Status.WITHDRAWN, reason="withdrawn")
    Message.objects.create(request=req, author=user, text="Withdrew the request", event="withdrawn")
    return req


# --- automatic checks ----------------------------------------------------------------------------------------


def _plugin_on(plugin_id: str, module: str) -> bool:
    from importlib import import_module

    from conduit.plugins.services import is_enabled

    if not is_enabled(plugin_id):
        return False
    try:
        import_module(module)
    except ImportError:
        return False
    return True


def _check_blacklist(user, chars) -> dict:
    if not _plugin_on("blacklist", "conduit_blacklist.services"):
        return {"available": False}
    from conduit_blacklist.models import Entry, Match
    from conduit_blacklist.services import entries_for_characters

    # Every character, its corporation and its alliance. Only read: nobody is warned just because a request opened.
    pairs = entries_for_characters(chars)
    items = [{"character_id": c.pk, "character": c.name, "entry_id": e.pk, "entry": e.name, "kind": e.kind, "severity": e.severity}
             for c, e in pairs]
    # And matches found on this account earlier and not dealt with yet, like Recruitment brings up when someone
    # applies: unlinking a blacklisted alt before asking doesn't make it go away.
    seen = {(i["entry_id"], i["character_id"]) for i in items}
    for m in (Match.objects.filter(user=user, resolved_at__isnull=True, entry__in=Entry.objects.active())
              .select_related("entry").order_by("found_at")):
        if (m.entry_id, m.character_id) not in seen:
            items.append({"character_id": m.character_id, "character": m.character_name, "entry_id": m.entry_id,
                          "entry": m.entry.name, "kind": m.entry.kind, "severity": m.entry.severity})
    return {"available": True, "matches": len(items), "banned": sum(1 for i in items if i["severity"] == "banned"), "items": items}


def _check_spycheck(user) -> dict:
    from conduit.access.services import is_site_member

    if not _plugin_on("spycheck", "conduit_spycheck.models"):
        return {"available": False}
    if not is_site_member(user):
        # Spy Check only scans members: an outside candidate's data was never looked at. Not "clean".
        return {"available": True, "scanned": False, "findings": None}
    from conduit_spycheck.models import Finding

    n = Finding.objects.filter(user=user, state__in=(Finding.State.NEW, Finding.State.ACKNOWLEDGED)).count()
    return {"available": True, "scanned": True, "findings": n}


def _check_account(user, chars) -> dict:
    from conduit.sheet.overview.models import CorporationHistory

    now = timezone.now()
    birthdays = [c.info.birthday for c in chars if getattr(c, "info", None) and c.info.birthday]
    sp = [c.skill_summary.total_sp for c in chars if getattr(c, "skill_summary", None)]
    bad_tokens = [c.name for c in chars if not (getattr(c, "token", None) and c.token.valid)]
    changes = CorporationHistory.objects.filter(character__in=chars, start_date__gte=now - timedelta(days=365), is_deleted=False).count()
    return {
        "characters": len(chars),
        "oldest_days": (now - min(birthdays)).days if birthdays else None,
        "total_sp": sum(sp) if sp else None,
        "logins_broken": bad_tokens,
        "corp_changes_12m": changes,
    }


def _check_discord(user) -> dict:
    if not _plugin_on("discord", "conduit_discord.models"):
        return {"available": False}
    from conduit_discord.models import DiscordAccount

    # What the last sync found: never asks Discord from here.
    acct = DiscordAccount.objects.filter(user=user).first()
    return {"available": True, "linked": acct is not None, "on_server": bool(acct and acct.on_server)}


def run_checks(req: Request) -> dict:
    """Everything the checks panel shows. Checks only report; they never decide."""
    chars = list(Character.objects.filter(user_id=req.user_id).select_related("info", "skill_summary", "token"))
    req.checks = {
        "blacklist": _check_blacklist(req.user, chars),
        "spycheck": _check_spycheck(req.user),
        "account": _check_account(req.user, chars),
        "discord": _check_discord(req.user),
    }
    req.checks_at = timezone.now()
    req.save(update_fields=["checks", "checks_at", "updated_at"])
    return req.checks


def rerun_checks(req: Request, by) -> Request:
    if not req.is_open:
        raise SigError("This request is closed")
    if not has_taken_part(req):
        raise SigError(f"The checks run once {req.user.display_name} takes part in the request")
    run_checks(req)
    return req


def checks_summary(checks: dict) -> dict:
    """The panel without the evidence (which is opened on its own, and written to the audit log)."""
    out = {k: dict(v) for k, v in (checks or {}).items()}
    if "blacklist" in out:
        out["blacklist"].pop("items", None)
    return out


def check_evidence(req: Request, check: str, by, request=None) -> dict:
    if check != "blacklist" or not has_taken_part(req):
        raise SigError("That check has no evidence to open", 404)
    items = (req.checks or {}).get("blacklist", {}).get("items", [])
    reasons = {}
    if items and by.has_perm("blacklist.view_blacklist") and _plugin_on("blacklist", "conduit_blacklist.models"):
        from conduit_blacklist.models import Entry

        reasons = dict(Entry.objects.filter(pk__in=[i["entry_id"] for i in items]).values_list("pk", "reason"))
    record("sigs.check_evidence_viewed", f"opened the {check} evidence on {req.user.display_name}'s {req.program.name} request",
           request=request, actor=by, target=req.user, details={"request_id": req.pk, "check": check})
    return {"check": check, "items": [{**i, "reason": reasons.get(i["entry_id"])} for i in items]}


# --- voting and vouching -----------------------------------------------------------------------------------------


def vote_refusal(req: Request, by) -> str:
    if not is_vetter(by, req.program):
        return "Only this program's vetters vote"
    if req.user_id == by.pk:
        return "You can't vote on your own request"
    if shares_character(req.user_id, by.pk):
        return "You can't vote on this request: your account and theirs have shared a character"
    if not has_taken_part(req):
        return f"You can vote once {req.user.display_name} takes part in the request (answers it or writes to the vetters)"
    return ""


def tally(req: Request) -> dict:
    votes = list(req.votes.values_list("choice", flat=True))
    return {"approve": votes.count("approve"), "reject": votes.count("reject"), "abstain": votes.count("abstain"),
            "vouches": req.vouches.count(), "approvals_needed": req.program.approvals_needed,
            "vouches_required": req.program.vouches_required, "veto": req.program.veto}


def _outcome(req: Request) -> str | None:
    t = tally(req)
    if t["reject"] and (req.program.veto or t["reject"] >= req.program.approvals_needed):
        return "reject"
    if t["approve"] >= req.program.approvals_needed and t["vouches"] >= req.program.vouches_required:
        return "approve"
    return None


@transaction.atomic
def vote(req: Request, by, choice: str, note: str = "", request=None) -> Request:
    if choice not in Vote.Choice.values:
        raise SigError("Vote approve, reject or abstain")
    refusal = vote_refusal(req, by)
    if refusal:
        raise SigError(refusal, 403)
    _lock(req)
    if not req.is_open:
        raise SigError("This request is already closed")
    Vote.objects.update_or_create(request=req, voter=by, defaults={"choice": choice, "note": (note or "").strip()[:5000]})
    record("sigs.voted", f"voted on {req.user.display_name}'s {req.program.name} request", request=request, actor=by,
           target=req.user, details={"request_id": req.pk})
    _settle(req, by, request=request)
    return req


@transaction.atomic
def vouch(req: Request, by, note: str = "", request=None) -> Request:
    if not can_vouch(by, req.program):
        raise SigError("Only vetted members of this SIG can vouch", 403)
    if req.user_id == by.pk or shares_character(req.user_id, by.pk):
        raise SigError("You can't vouch for yourself", 403)
    _lock(req)
    if not req.is_open:
        raise SigError("This request is already closed")
    Vouch.objects.update_or_create(request=req, voucher=by, defaults={"note": (note or "").strip()[:2000]})
    record("sigs.vouched", f"vouched for {req.user.display_name} ({req.program.name})", request=request, actor=by,
           target=req.user, details={"request_id": req.pk})
    _settle(req, None, request=request)
    return req


def _settle(req: Request, by, request=None) -> None:
    """Approve or reject once the votes (and vouches) say so."""
    outcome = _outcome(req)
    if outcome == "approve":
        _approve(req, by, request=request)
    elif outcome == "reject":
        _close(req, Request.Status.REJECTED)
        Message.objects.create(request=req, author=None, text="Rejected", event="rejected")


def _approve(req: Request, by, request=None) -> None:
    p = req.program
    now = timezone.now()
    if by is not None:
        _check_admin_groups([p.probation_group, p.vetted_group], by)
    req.status = Request.Status.APPROVED
    req.decided_at = now
    req.save(update_fields=["status", "decided_at", "updated_at"])
    m = Membership.objects.filter(program=p, user=req.user).first() or Membership(program=p, user=req.user, since=now)
    if req.kind == Request.Kind.REVET and m.pk and m.active:
        m.vetted_at = now
    else:
        _remove(req.user, p.candidate_group, f"approved for {p.name}")
        m.since, m.ended_at, m.end_reason, m.requirements_failing, m.flagged_at = now, None, "", [], None
        if p.probation_group_id and p.probation_days:
            _add(req, p.probation_group, by, f"approved for {p.name} (probation)")
            m.stage, m.probation_until, m.vetted_at = Membership.Stage.PROBATION, now + timedelta(days=p.probation_days), None
        else:
            _add(req, p.vetted_group, by, f"approved for {p.name}")
            m.stage, m.probation_until, m.vetted_at = Membership.Stage.VETTED, None, now
    m.request = req
    m.revet_at = (m.vetted_at or m.probation_until) + timedelta(days=p.revet_days) if p.revet_days else None
    m.save()
    Message.objects.create(request=req, author=None, text="Approved", event="approved")
    title = f"Welcome to {p.name}!" if req.kind == Request.Kind.NEW else f"Your {p.name} re-vet was approved"
    body = f"You're on probation for {p.probation_days} days." if m.stage == Membership.Stage.PROBATION else ""
    notify(req.user_id, title, body, link=_link(req), level="success", category=CATEGORY, force=True)
    _emit_decided(req, "approved")
    record("sigs.approved", f"approved {req.user.display_name} for {p.name}", request=request, actor=by, target=req.user,
           details={"request_id": req.pk})


def _close(req: Request, status: str, reason: str = "", *, tell: bool = True) -> None:
    """End an open request other than by approving it. The candidate leaves the Candidate group; a re-vet that ends
    this way ends their place in the SIG."""
    p = req.program
    req.status = status
    req.decided_at = timezone.now()
    req.end_reason = reason
    req.save(update_fields=["status", "decided_at", "end_reason", "updated_at"])
    if req.kind == Request.Kind.NEW:
        _remove(req.user, p.candidate_group, f"{p.name} request {status}")
    else:
        m = membership(req.user, p)
        if m is not None:
            _end_membership(m, reason or status)
    if tell and status != Request.Status.WITHDRAWN:
        titles = {Request.Status.REJECTED: f"Your {p.name} request was not approved",
                  Request.Status.EXPIRED: f"Your {p.name} request has ended"}
        notify(req.user_id, titles.get(status, f"Your {p.name} request was closed"), link=_link(req), category=CATEGORY, force=True)
    _emit_decided(req, status)


def _emit_decided(req: Request, outcome: str) -> None:
    # No vetter names: the webhook may land where the candidate can read it.
    bus.emit("sigs.decided", user_id=req.user_id, user=req.user.display_name, program=req.program.name,
             program_id=req.program_id, request_id=req.pk, outcome=outcome, reason=req.end_reason, link=_link(req),
             level="success" if outcome == "approved" else "info",
             summary=f"{req.user.display_name}'s {req.program.name} request: {outcome}")


# --- messages ------------------------------------------------------------------------------------------------


def message(req: Request, by, text: str, internal: bool) -> Message:
    text = (text or "").strip()[:10000]
    if not text:
        raise SigError("Write something first")
    vetter = is_vetter(by, req.program) and req.user_id != by.pk
    if req.user_id != by.pk and not vetter:
        raise SigError("Not your request", 403)
    if not req.is_open and not vetter:
        raise SigError("This request is closed")
    internal = internal and vetter
    if not vetter:
        recent = req.messages.filter(author=by, event="", created_at__gt=timezone.now() - MESSAGES_PER).count()
        if recent >= MAX_MESSAGES:
            raise SigError("That's a lot of messages; give the vetters a few minutes to answer", 429)
    if not vetter:
        took_part(req, by)
    m = Message.objects.create(request=req, author=by, text=text, internal=internal)
    if not vetter:
        notify(vetters_of(req.program, exclude=[by.pk]), f"{by.display_name} wrote on their {req.program.name} request", text[:300],
               link=_link(req), category=CATEGORY)
    elif not internal:
        # Never says which vetter wrote.
        notify(req.user_id, f"The {req.program.name} vetters wrote to you", text[:300], link=_link(req), category=CATEGORY)
    return m


# --- leaving the coalition -------------------------------------------------------------------------------------


def _people(p: Program, user_ids=None) -> dict:
    """Everyone in the program right now (asking, on probation or vetted), by user id."""
    reqs_qs = p.requests.filter(status__in=Request.OPEN_STATES).select_related("user__main_character")
    mem_qs = p.memberships.exclude(stage=Membership.Stage.ENDED).select_related("user__main_character")
    if user_ids is not None:
        reqs_qs, mem_qs = reqs_qs.filter(user_id__in=user_ids), mem_qs.filter(user_id__in=user_ids)
    people = {r.user_id: r.user for r in reqs_qs}
    people.update({m.user_id: m.user for m in mem_qs})
    return people


def _leaving_out(u) -> dict:
    c = u.main_character
    return {"user_id": u.pk, "name": u.display_name, "main": c.name if c else None,
            "alliance": c.alliance.name if c and c.alliance else None,
            "corporation": c.corporation.name if c and c.corporation else None}


@transaction.atomic
def remove_from_program(p: Program, user, by=None, request=None) -> None:
    """Take someone whose main left the coalition out of the program: their open requests end, they leave every
    stage group (group.left fires, so Discord roles go at once), and their vetted status ends."""
    _lock_user(user)
    for req in p.requests.filter(user=user, status__in=Request.OPEN_STATES):
        _close(req, Request.Status.EXPIRED, reason=LEFT, tell=False)
    m = membership(user, p)
    if m is not None:
        _end_membership(m, LEFT)
        bus.emit("sigs.decided", user_id=user.pk, user=user.display_name, program=p.name, program_id=p.pk,
                 outcome=LEFT, reason=LEFT, summary=f"{user.display_name} left {p.name}: no longer in the coalition")
    _remove(user, p.candidate_group, f"{p.name}: {LEFT}")
    main = user.main_character
    where = main.alliance.name if main and main.alliance else (main.corporation.name if main and main.corporation else "the coalition")
    notify(user, f"You're no longer in {p.name}", f"Your main character left {where}'s side of the coalition list, so you're "
           f"no longer in {p.name}. Coming back doesn't put you back: ask again from the SIG's link.",
           link=f"/p/sigs/join/{p.slug}", category=CATEGORY, force=True)
    notify(vetters_of(p, exclude=[user.pk]), f"{user.display_name} left {p.name}", "Their main character is no longer in the coalition.",
           link="/p/sigs", category=CATEGORY)
    record("sigs.left_coalition", f"took {user.display_name} out of {p.name}: their main left the coalition", request=request,
           actor=by, target=user, details={"program_id": p.pk, "main": main.name if main else None})


def pending_batch(p: Program) -> RemovalBatch | None:
    return p.removal_batches.filter(confirmed_at__isnull=True, dropped_at__isnull=True).first()


def batch_out(b: RemovalBatch) -> dict:
    return {"id": b.pk, "program_id": b.program_id, "people": b.people, "population": b.population,
            "created_at": b.created_at.isoformat()}


def _brake_holds(p: Program, leaving: int, population: int) -> bool:
    return bool(p.brake_percent) and leaving >= BRAKE_MINIMUM and leaving * 100 > p.brake_percent * population


def check_coalition(user_ids=None) -> dict:
    """Take out everyone whose main character left a program's alliances and corporations. Every 30 minutes for
    everyone, and at once for one person on the events in listeners.py.

    The safety brake: when one full run would take out too many of a program's people at once (a whole corporation
    dropping out of an alliance, or ESI answering nonsense), it takes out nobody and asks the managers to confirm.
    Each run looks again, so a held batch that no longer holds is dropped."""
    done = {"removed": 0, "held": 0}
    for p in Program.objects.prefetch_related("allowed_alliances", "allowed_corporations"):
        if not p.has_coalition:
            continue
        people = _people(p, user_ids)
        leaving = [u for u in people.values() if not in_coalition(p, u)]
        if user_ids is None:
            old = pending_batch(p)
            if leaving and _brake_holds(p, len(leaving), len(people)):
                ids = sorted(u.pk for u in leaving)
                if old is not None and sorted(x["user_id"] for x in old.people) == ids:
                    done["held"] += len(leaving)
                    continue
                if old is not None:
                    old.dropped_at = timezone.now()
                    old.save(update_fields=["dropped_at"])
                RemovalBatch.objects.create(program=p, people=[_leaving_out(u) for u in leaving], population=len(people))
                notify([u for u in managers()], f"{p.name}: {len(leaving)} people would be taken out at once",
                       "The safety brake held them: confirm on the Programs page, or wait for the next check.",
                       link="/p/sigs/programs", level="warning", category=CATEGORY, force=True)
                record("sigs.brake_held", f"held back taking {len(leaving)} people out of {p.name}", target_type="plugin",
                       details={"program_id": p.pk, "user_ids": ids, "population": len(people)})
                done["held"] += len(leaving)
                continue
            if old is not None:
                old.dropped_at = timezone.now()
                old.save(update_fields=["dropped_at"])
        for u in leaving:
            remove_from_program(p, u)
            done["removed"] += 1
    return done


def confirm_batch(batch: RemovalBatch, by, request=None) -> int:
    """A manager confirms what the brake held: everyone in it who is still out of the coalition goes now."""
    if not batch.pending:
        raise SigError("This list is no longer waiting: a newer check replaced it, or someone confirmed it")
    p = batch.program
    people = _people(p, [x["user_id"] for x in batch.people])
    n = 0
    for u in people.values():
        if not in_coalition(p, u):
            remove_from_program(p, u, by=by, request=request)
            n += 1
    batch.confirmed_at, batch.confirmed_by = timezone.now(), by
    batch.save(update_fields=["confirmed_at", "confirmed_by"])
    record("sigs.brake_confirmed", f"confirmed taking {n} people out of {p.name}", request=request, actor=by, target_type="plugin",
           details={"program_id": p.pk, "batch_id": batch.pk})
    return n


# --- the hourly and daily jobs -----------------------------------------------------------------------------------


def tick() -> dict:
    """Probation ends, re-vets fall due, re-vets that nobody approved in time expire."""
    from conduit.access import groups as access_groups

    now = timezone.now()
    done = {"probation_ended": 0, "revets_opened": 0, "revets_expired": 0}
    for m in Membership.objects.filter(stage=Membership.Stage.PROBATION, probation_until__lte=now).select_related("program", "user"):
        with transaction.atomic():
            p = m.program
            _remove(m.user, p.probation_group, f"{p.name}: probation over")
            if p.vetted_group is not None and not group_refusal(p.vetted_group, m.user):
                access_groups.add_member(m.user, p.vetted_group, "auto", note=f"{p.name}: probation over")
            m.stage, m.vetted_at = Membership.Stage.VETTED, now
            m.revet_at = now + timedelta(days=p.revet_days) if p.revet_days else None
            m.save(update_fields=["stage", "vetted_at", "revet_at"])
            notify(m.user_id, f"You're fully vetted for {p.name}", link="/p/sigs", level="success", category=CATEGORY)
            done["probation_ended"] += 1
    for m in Membership.objects.filter(stage=Membership.Stage.VETTED, revet_at__lte=now).select_related("program", "user"):
        with transaction.atomic():
            p = m.program
            m.revet_at = None
            m.save(update_fields=["revet_at"])
            if open_request(m.user, p) or p.revet_days == 0:
                continue
            req = _open(m.user, p, answers={}, kind=Request.Kind.REVET, due_at=now + timedelta(days=p.revet_grace_days))
            notify(m.user_id, f"{p.name}: time to be vetted again", f"The vetters will look at your account again within {p.revet_grace_days} days.",
                   link=_link(req), category=CATEGORY, force=True)
            notify(vetters_of(p, exclude=[m.user_id]), f"{p.name} re-vet: {m.user.display_name}", link=_link(req), category=CATEGORY)
            bus.emit("sigs.revet_due", user_id=m.user_id, user=m.user.display_name, program=p.name, program_id=p.pk,
                     request_id=req.pk, link=_link(req), summary=f"{m.user.display_name} is due to be vetted again for {p.name}")
            done["revets_opened"] += 1
    for req in Request.objects.filter(kind=Request.Kind.REVET, status__in=Request.OPEN_STATES, due_at__lte=now).select_related("program", "user"):
        with transaction.atomic():
            _lock(req)
            if req.is_open:
                _close(req, Request.Status.EXPIRED, reason="revet_expired")
                done["revets_expired"] += 1
    return done


def check_requirements() -> int:
    """Members who no longer meet their program's requirements are flagged to its vetters. Nobody is removed for it:
    skill data can simply be stale."""
    flagged = 0
    for p in Program.objects.exclude(requirements={}):
        if not (p.requirements or {}).get("rules"):
            continue
        for m in p.memberships.exclude(stage=Membership.Stage.ENDED).select_related("user"):
            failing = [c["text"] for c in reqs.checklist(m.user, p.requirements) if not c["ok"]]
            if failing == m.requirements_failing:
                continue
            m.requirements_failing = failing
            m.flagged_at = timezone.now() if failing else None
            m.save(update_fields=["requirements_failing", "flagged_at"])
            if failing:
                flagged += 1
                notify(vetters_of(p, exclude=[m.user_id]), f"{m.user.display_name} no longer meets {p.name}'s requirements",
                       "; ".join(failing)[:300], link="/p/sigs/queue", level="warning", category=CATEGORY)
    return flagged


def flags_for(viewer) -> list[dict]:
    """Members of the viewer's programs who no longer meet the requirements."""
    qs = (Membership.objects.filter(program__in=vetter_programs(viewer)).exclude(stage=Membership.Stage.ENDED)
          .exclude(requirements_failing=[]).select_related("program", "user"))
    return [{"program": {"id": m.program_id, "name": m.program.name}, "user": _user_ref(m.user), "failing": m.requirements_failing,
             "flagged_at": m.flagged_at.isoformat() if m.flagged_at else None, "stage": m.stage} for m in qs]


# --- what pages show ---------------------------------------------------------------------------------------------


def characters_out(user) -> list[dict]:
    chars = list(Character.objects.filter(user=user).select_related("corporation", "alliance", "token", "skill_summary", "info").order_by("name"))
    out = []
    for c in chars:
        info = getattr(c, "info", None)
        skills = getattr(c, "skill_summary", None)
        token = getattr(c, "token", None)
        out.append({
            "id": c.pk, "name": c.name, "portrait": portrait_url(c.pk, 64), "main": c.pk == user.main_character_id,
            "corporation": c.corporation.name if c.corporation else None,
            "alliance": c.alliance.name if c.alliance else None,
            "total_sp": skills.total_sp if skills else None,
            "birthday": info.birthday.isoformat() if info and info.birthday else None,
            "login_ok": bool(token and token.valid),
        })
    return out


def _user_ref(u) -> dict:
    return {"id": u.pk, "name": u.display_name,
            "portrait": portrait_url(u.main_character_id, 128) if u.main_character_id else None}


def message_out(m: Message, *, vetter_view: bool, viewer) -> dict:
    if vetter_view:
        author = m.author.display_name if m.author else "System"
    elif m.author_id == viewer.pk:
        author = "You"
    else:
        # The candidate never learns who the vetters are.
        author = "Vetters" if m.author_id else "System"
    return {"id": m.pk, "author": author, "mine": m.author_id == viewer.pk,
            "portrait": portrait_url(m.author.main_character_id, 64) if vetter_view and m.author and m.author.main_character_id else None,
            "text": m.text, "internal": m.internal, "event": m.event, "created_at": m.created_at.isoformat()}


def request_out(req: Request, viewer, *, detail: bool = False) -> dict:
    """The candidate's view or the vetter's view of a request. The candidate's view never holds votes, notes, vouches
    or anything that names a vetter."""
    vetter_view = req.user_id != viewer.pk and is_vetter(viewer, req.program)
    p = req.program
    out = {
        "id": req.pk, "status": req.status, "kind": req.kind,
        "program": {"id": p.pk, "name": p.name, "slug": p.slug},
        "created_at": req.created_at.isoformat(), "updated_at": req.updated_at.isoformat(),
        "decided_at": req.decided_at.isoformat() if req.decided_at else None,
        "due_at": req.due_at.isoformat() if req.due_at else None,
        "end_reason": req.end_reason,
    }
    took = has_taken_part(req) if vetter_view else True
    if vetter_view:
        out["user"] = _user_ref(req.user)
        out["invited"] = req.opened_by_id is not None
        out["took_part"] = took
        out["tally"] = tally(req)
        out["my_vote"] = req.votes.filter(voter=viewer).values_list("choice", flat=True).first()
    if detail:
        out["questions"] = [{**q, "answer": req.answers.get(q["id"])} for q in p.questions]
        msgs = req.messages.select_related("author").all()
        out["messages"] = [message_out(m, vetter_view=vetter_view, viewer=viewer) for m in msgs if vetter_view or not m.internal]
        if vetter_view:
            out["opened_by"] = req.opened_by.display_name if req.opened_by else None
            out["vote_refusal"] = vote_refusal(req, viewer)
            out["votes"] = [{"voter": v.voter.display_name, "voter_id": v.voter_id, "choice": v.choice, "note": v.note,
                             "mine": v.voter_id == viewer.pk, "updated_at": v.updated_at.isoformat()}
                            for v in req.votes.select_related("voter")]
            out["vouches"] = [{"voucher": v.voucher.display_name, "note": v.note, "created_at": v.created_at.isoformat()}
                              for v in req.vouches.select_related("voucher")]
            out["stages"] = {f: _group_ref(getattr(p, f)) for f in STAGE_FIELDS}
            out["probation_days"] = p.probation_days
            if not took:
                # Invited and not taken part yet: who they are, and nothing more about them.
                main = req.user.main_character
                out["user"]["corporation"] = main.corporation.name if main and main.corporation else None
                return out
            out["checks"] = checks_summary(req.checks)
            out["checks_at"] = req.checks_at.isoformat() if req.checks_at else None
            out["requirements"] = reqs.checklist(req.user, p.requirements)
            # Live character data only while the request is being decided, like the character sheets themselves.
            out["characters"] = characters_out(req.user) if req.is_open else []
            # Earlier requests and why they ended (e.g. they left the coalition and came back).
            out["history"] = [{"id": r.pk, "status": r.status, "kind": r.kind, "end_reason": r.end_reason,
                               "created_at": r.created_at.isoformat(), "decided_at": r.decided_at.isoformat() if r.decided_at else None}
                              for r in Request.objects.filter(user_id=req.user_id, program=p).exclude(pk=req.pk)]
        else:
            out["needs_answers"] = req.is_open and any(q.get("required") and req.answers.get(q["id"]) in (None, "") for q in p.questions)
    return out


def membership_out(m: Membership) -> dict:
    return {"program": {"id": m.program_id, "name": m.program.name, "slug": m.program.slug}, "stage": m.stage,
            "since": m.since.isoformat(), "probation_until": m.probation_until.isoformat() if m.probation_until else None,
            "revet_at": m.revet_at.isoformat() if m.revet_at else None, "end_reason": m.end_reason,
            "ended_at": m.ended_at.isoformat() if m.ended_at else None}


def me(user) -> dict:
    """The signed-in person's own requests and SIGs, the programs they vet, and requests they may vouch for."""
    mine = Request.objects.filter(user=user).select_related("program")
    memberships = Membership.objects.filter(user=user).select_related("program")
    vets = list(vetter_programs(user))
    vouchable = []
    for m in memberships:
        if m.stage == Membership.Stage.VETTED and m.program.vouches_allowed:
            for r in (Request.objects.filter(program=m.program, status__in=Request.OPEN_STATES, kind=Request.Kind.NEW)
                      .exclude(user=user).select_related("user")):
                vouchable.append({"id": r.pk, "program": m.program.name, "user": _user_ref(r.user),
                                  "vouched": r.vouches.filter(voucher=user).exists()})
    return {
        "requests": [request_out(r, user) for r in mine],
        "memberships": [membership_out(m) for m in memberships],
        "vets": [{"id": p.pk, "name": p.name} for p in vets],
        "is_vetter": bool(vets),
        "vouchable": vouchable,
    }


def _discord_servers(user, program: Program) -> list[dict]:
    """With Discord 1.5.0 or newer: the extra Discord servers (such as the SIG's own) open to this program's Vetted or
    Probation group, which this member may join from their Discord page."""
    if not _plugin_on("discord", "conduit_discord.servers"):
        return []
    from conduit_discord.servers import joinable_servers

    return joinable_servers(user, groups=[program.probation_group_id, program.vetted_group_id])


def join_state(program: Program, user) -> dict:
    """What /p/sigs/join/<slug> shows: their open request, "You're in", why they can't ask, or the form with the
    requirements checklist (sending only works once every requirement passes)."""
    # Anyone with an EVE character can sign in here, so requirements a program keeps off its public page are only
    # given to people who may ask (they see them as their checklist anyway) or are already in it.
    public = {**program_public(program), "id": program.pk, "questions": program.questions, "esi_scopes": program.esi_scopes}
    out = {"program": {**public, "requirements": reqs.describe(program.requirements)}}
    req = open_request(user, program)
    m = membership(user, program)
    if req is not None and req.kind == Request.Kind.NEW:
        return {**out, "state": "requested", "request": request_out(req, user)}
    if m is not None:
        return {**out, "state": "member", "membership": membership_out(m), "discord_servers": _discord_servers(user, program)}
    refusal = ask_refusal(program, user)
    if refusal:
        return {"program": public, "state": "not_eligible", "reason": refusal}
    if program.requirements:
        reqs.queue_warm(user)
    checklist = reqs.checklist(user, program.requirements)
    return {**out, "state": "form", "checklist": checklist, "requirements_met": all(c["ok"] for c in checklist),
            "data_stale": bool(checklist) and reqs.data_stale(user)}


def find_people(q: str, viewer, program: Program) -> list[dict]:
    """Accounts by main character name, for vetters opening a request for someone (invite). Only people the program
    could take (its coalition): it isn't a directory of everyone who ever signed in."""
    q = (q or "").strip()
    if len(q) < PEOPLE_MIN_QUERY:
        return []
    qs = (get_user_model().objects.filter(coalition_q(program), is_active=True, main_character__name__icontains=q).exclude(pk=viewer.pk)
          .select_related("main_character__corporation", "main_character__alliance").order_by("main_character__name")[:10])
    out = []
    for u in qs:
        c = u.main_character
        out.append({**_user_ref(u), "corporation": c.corporation.name if c.corporation else None,
                    "alliance": c.alliance.name if c.alliance else None})
    return out


def rule_options(kind: str, q: str = "", ids: str = "") -> list[dict]:
    """Choices for rule parameters in the plugin's own requirement editor (the core's is for site.manage_access only):
    skills, alliances, corporations, ships, ship classes and items. Nothing about members."""
    from conduit.eve.models import EveAlliance, EveCorporation
    from conduit.sde.models import ItemGroup, ItemType

    ship_category = 6
    wanted = [int(i) for i in (ids or "").split(",") if i.strip().isdigit()]
    q = (q or "").strip()
    if kind == "skill":
        qs = ItemType.objects.filter(group__category_id=16, published=True)
        qs = qs.filter(pk__in=wanted) if wanted else qs.filter(name__icontains=q) if q else qs.none()
        return [{"id": t.pk, "name": t.name, "hint": t.group.name} for t in qs.select_related("group").order_by("name")[:25]]
    if kind in ("corporation", "alliance"):
        model = EveCorporation if kind == "corporation" else EveAlliance
        qs = model.objects.filter(pk__in=wanted) if wanted else model.objects.filter(Q(name__icontains=q) | Q(ticker__iexact=q)) if q else model.objects.none()
        return [{"id": e.pk, "name": e.name, "hint": e.ticker} for e in qs.order_by("name")[:25]]
    if kind in ("ship", "item"):
        qs = ItemType.objects.filter(published=True)
        if kind == "ship":
            qs = qs.filter(group__category_id=ship_category)
        qs = qs.filter(pk__in=wanted) if wanted else qs.filter(name__icontains=q) if len(q) >= 2 else qs.none()
        return [{"id": t.pk, "name": t.name, "hint": t.group.name} for t in qs.select_related("group").order_by("name")[:25]]
    if kind == "ship_group":
        qs = ItemGroup.objects.filter(category_id=ship_category, published=True)
        qs = qs.filter(pk__in=wanted) if wanted else qs.filter(name__icontains=q) if q else qs.none()
        return [{"id": g.pk, "name": g.name, "hint": "ship class"} for g in qs.order_by("name")[:25]]
    raise SigError("type must be skill, corporation, alliance, ship, ship_group or item")
