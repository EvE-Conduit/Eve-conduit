"""Mounted at /api/p/sigs/. Only reachable while the plugin is enabled.

Candidates (often guests from other coalition alliances) use /me, /join/<slug> and their own requests. Vetters
see only the programs whose vetter group they are in; every request route checks that again. Managers
(sigs.manage_programs) set programs up.
"""

from conduit.permissions import require_perm
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from ninja import Router, Schema
from ninja.errors import HttpError
from ninja.security import django_auth

from . import requirements as reqs
from . import services
from .models import Program, RemovalBatch, Request
from .services import MANAGE_PERM, SigError

router = Router(tags=["sigs"], auth=django_auth)


def _run(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except SigError as exc:
        raise HttpError(exc.status, str(exc)) from None


def _visible_request(request, request_id: int) -> Request:
    """The candidate's own request, or one in a program the viewer vets. Anything else is "not found"."""
    req = get_object_or_404(Request.objects.select_related("program", "user", "opened_by"), pk=request_id)
    if req.user_id != request.user.pk and not services.is_vetter(request.user, req.program):
        raise HttpError(404, "Not found")
    return req


def _vetted_request(request, request_id: int) -> Request:
    req = _visible_request(request, request_id)
    if req.user_id == request.user.pk:
        raise HttpError(403, "That's your own request")
    return req


def _joinable(slug: str) -> Program:
    p = Program.objects.filter(slug=(slug or "").lower()).first()
    if p is None or not p.link_enabled:
        raise HttpError(404, "This SIG isn't taking requests")
    return p


# --- candidates ------------------------------------------------------------------------------------------------


@router.get("/me")
def me(request):
    return services.me(request.user)


@router.get("/join/{slug}")
def join(request, slug: str):
    """The one program behind a SIG's link: the form, their open request, "You're in", or why they can't ask."""
    return services.join_state(_joinable(slug), request.user)


class AskIn(Schema):
    answers: dict = {}


@router.post("/join/{slug}")
def ask(request, slug: str, payload: AskIn):
    req = _run(services.ask, request.user, _joinable(slug), payload.answers)
    return services.request_out(req, request.user, detail=True)


@router.get("/requests/{request_id}")
def get_request(request, request_id: int):
    return services.request_out(_visible_request(request, request_id), request.user, detail=True)


@router.put("/requests/{request_id}/answers")
def save_answers(request, request_id: int, payload: AskIn):
    req = _visible_request(request, request_id)
    _run(services.save_answers, req, request.user, payload.answers)
    return services.request_out(req, request.user, detail=True)


@router.post("/requests/{request_id}/withdraw")
def withdraw(request, request_id: int):
    req = _visible_request(request, request_id)
    _run(services.withdraw, request.user, req)
    return services.request_out(req, request.user, detail=True)


class MessageIn(Schema):
    text: str
    internal: bool = False


@router.post("/requests/{request_id}/messages")
def add_message(request, request_id: int, payload: MessageIn):
    req = _visible_request(request, request_id)
    _run(services.message, req, request.user, payload.text, payload.internal)
    return services.request_out(req, request.user, detail=True)


# --- vouching (vetted members) ------------------------------------------------------------------------------------


class VouchIn(Schema):
    note: str = ""


@router.post("/requests/{request_id}/vouch")
def vouch(request, request_id: int, payload: VouchIn):
    req = get_object_or_404(Request.objects.select_related("program", "user"), pk=request_id)
    if not services.can_vouch(request.user, req.program):
        raise HttpError(404, "Not found")
    _run(services.vouch, req, request.user, payload.note, request=request)
    return {"ok": True}


# --- vetters -----------------------------------------------------------------------------------------------------


@router.get("/queue")
def queue(request, status: str = "open", program: int | None = None, q: str = ""):
    programs = services.vetter_programs(request.user)
    if not programs.exists():
        raise HttpError(403, "You don't vet any SIG")
    base = Request.objects.filter(program__in=programs)
    qs = base.select_related("program", "user")
    if program:
        qs = qs.filter(program_id=program)
    if status == "open":
        qs = qs.filter(status__in=Request.OPEN_STATES)
    elif status == "todo":
        qs = qs.filter(status__in=Request.OPEN_STATES).exclude(votes__voter=request.user).exclude(user=request.user)
    elif status in Request.Status.values:
        qs = qs.filter(status=status)
    if q.strip():
        # By main character name. Other characters' names only find open requests the person has taken part in, while
        # their characters are shown anyway: otherwise the search would say who owns any alt.
        q = q.strip()
        alts = Q(status__in=Request.OPEN_STATES, user__characters__name__icontains=q) & services.took_part_q()
        qs = qs.filter(Q(user__main_character__name__icontains=q) | alts).distinct()
    counts = dict(base.values_list("status").annotate(n=Count("id")))
    return {
        "items": [services.request_out(r, request.user) for r in qs[:500]],
        "counts": {
            "open": sum(counts.get(s, 0) for s in Request.OPEN_STATES),
            "todo": base.filter(status__in=Request.OPEN_STATES).exclude(votes__voter=request.user).exclude(user=request.user).count(),
            **{s: counts.get(s, 0) for s in ("approved", "rejected", "withdrawn", "expired")},
        },
        "programs": [{"id": p.pk, "name": p.name, "slug": p.slug, "invite_only": p.invite_only} for p in programs],
        "flags": services.flags_for(request.user),
    }


class VoteIn(Schema):
    choice: str
    note: str = ""


@router.post("/requests/{request_id}/vote")
def vote(request, request_id: int, payload: VoteIn):
    req = _vetted_request(request, request_id)
    _run(services.vote, req, request.user, payload.choice, payload.note, request=request)
    return services.request_out(req, request.user, detail=True)


@router.post("/requests/{request_id}/checks")
def rerun_checks(request, request_id: int):
    req = _vetted_request(request, request_id)
    _run(services.rerun_checks, req, request.user)
    return services.request_out(req, request.user, detail=True)


@router.get("/requests/{request_id}/checks/{check}")
def check_evidence(request, request_id: int, check: str):
    req = _vetted_request(request, request_id)
    return _run(services.check_evidence, req, check, request.user, request=request)


@router.get("/programs/{program_id}/people")
def people(request, program_id: int, q: str = ""):
    p = get_object_or_404(Program, pk=program_id)
    if not services.is_vetter(request.user, p):
        raise HttpError(404, "Not found")
    return services.find_people(q, request.user, p)


class InviteIn(Schema):
    user_id: int


@router.post("/programs/{program_id}/invite")
def invite(request, program_id: int, payload: InviteIn):
    p = get_object_or_404(Program, pk=program_id)
    if not services.is_vetter(request.user, p):
        raise HttpError(404, "Not found")
    user = get_object_or_404(get_user_model(), pk=payload.user_id)
    req = _run(services.invite, p, user, request.user, request=request)
    return services.request_out(req, request.user, detail=True)


# --- managers ------------------------------------------------------------------------------------------------------


@router.get("/programs")
@require_perm(MANAGE_PERM)
def programs(request):
    from conduit.access.models import State

    return {
        "programs": [services.program_out(p, admin=True) for p in Program.objects.select_related(
            "candidate_group", "probation_group", "vetted_group", "vetter_group")],
        "groups": [{"id": g.pk, "name": g.name} for g in Group.objects.order_by("name")],
        "states": [{"id": s.pk, "name": s.name} for s in State.objects.order_by("-priority")],
        "manages_access": request.user.has_perm("site.manage_access"),
    }


@router.get("/entities")
@require_perm(MANAGE_PERM)
def entities(request, q: str = ""):
    return services.find_entities(q)


@router.get("/rule-types")
@require_perm(MANAGE_PERM)
def rule_types(request):
    """The rule types this manager may use in a program's requirements (the core's list is for site.manage_access)."""
    return [t.spec() for t in reqs.allowed_types(request.user)]


@router.get("/rule-options")
@require_perm(MANAGE_PERM)
def rule_options(request, type: str, q: str = "", ids: str = ""):
    return _run(services.rule_options, type, q, ids)


class ProgramIn(Schema):
    name: str
    slug: str
    description: str = ""
    open: bool = True
    link_enabled: bool = True
    candidate_group: int | None = None
    probation_group: int | None = None
    vetted_group: int | None = None
    vetter_group: int | None = None
    approvals_needed: int = 2
    veto: bool = True
    vouches_allowed: bool = True
    vouches_required: int = 0
    questions: list[dict] = []
    esi_scopes: list[str] = []
    requirements: dict = {}
    show_requirements_public: bool = True
    allowed_alliances: list[int] = []
    allowed_corporations: list[int] = []
    allowed_states: list[int] = []
    allowed_groups: list[int] = []
    invite_only: bool = False
    probation_days: int = 0
    revet_days: int = 0
    revet_grace_days: int = 14
    brake_percent: int = 25


@router.post("/programs")
@require_perm(MANAGE_PERM)
def create_program(request, payload: ProgramIn):
    p = _run(services.save_program, None, payload.dict(), request.user, request=request)
    return services.program_out(p, admin=True)


@router.put("/programs/{program_id}")
@require_perm(MANAGE_PERM)
def update_program(request, program_id: int, payload: ProgramIn):
    p = _run(services.save_program, get_object_or_404(Program, pk=program_id), payload.dict(), request.user, request=request)
    return services.program_out(p, admin=True)


class LinkIn(Schema):
    enabled: bool | None = None
    slug: str | None = None


@router.put("/programs/{program_id}/link")
@require_perm(MANAGE_PERM)
def set_link(request, program_id: int, payload: LinkIn):
    p = _run(services.set_link, get_object_or_404(Program, pk=program_id), request.user, enabled=payload.enabled,
             slug=payload.slug, request=request)
    return services.program_out(p, admin=True)


@router.delete("/programs/{program_id}")
@require_perm(MANAGE_PERM)
def delete_program(request, program_id: int):
    _run(services.delete_program, get_object_or_404(Program, pk=program_id), request.user, request=request)
    return {"ok": True}


@router.post("/batches/{batch_id}/confirm")
@require_perm(MANAGE_PERM)
def confirm_batch(request, batch_id: int):
    """Confirm the removals the safety brake held back."""
    batch = get_object_or_404(RemovalBatch.objects.select_related("program"), pk=batch_id)
    return {"removed": _run(services.confirm_batch, batch, request.user, request=request)}

