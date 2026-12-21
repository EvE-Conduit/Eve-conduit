"""What a candidate must meet to ask: rule sets limited to rule types that reveal nothing about our members, and the
two rules this plugin adds (days in alliance, character age).

"Days in alliance" is worked out from the character's corporation history (synced by the core) and each of those
corporations' alliance history (public ESI, kept a day in ``CorpAllianceHistory``). Rules are evaluated in web
requests, so they never call ESI: missing data counts as "unknown" (the rule fails, saying so) and
``warm_alliance_history`` fetches it in the background.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from conduit.access import rules as core_rules
from django.utils import timezone
from django.utils.dateparse import parse_datetime

log = logging.getLogger(__name__)

#: Rule types program managers (sigs.manage_programs) may use. None of them tells anyone who is in our groups or
#: what our members own. Someone with site.manage_access may use every rule type.
ALLOWED_TYPES = (
    "skill", "total_sp", "skillplan_complete", "doctrine_can_fly", "capitals_can_fly", "character_count", "account_age",
    "main_alliance", "main_corporation", "fleets_attended", "sigs_days_in_alliance", "sigs_character_age",
)
FRESH_FOR = timedelta(hours=24)
#: NPC corporations have no alliance history worth asking for.
NPC_CORPS = range(1_000_000, 2_000_000)


class RequirementsError(ValueError):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def allowed_types(user) -> list:
    """The registered rule types ``user`` may put on a program (rule types of plugins not installed are left out)."""
    types = core_rules.RULE_TYPES
    if user.has_perm("site.manage_access"):
        return sorted(types.values(), key=lambda t: (t.category, t.label))
    return sorted((types[k] for k in ALLOWED_TYPES if k in types), key=lambda t: (t.category, t.label))


def clean_requirements(raw, by, current: dict | None = None) -> dict:
    """Validate a rule set and hold managers to the allowed types. A rule set left as it was is kept, so a manager
    can change other things on a program an administrator gave wider rules."""
    try:
        ruleset = core_rules.validate_ruleset(raw)
    except core_rules.RuleError as exc:
        raise RequirementsError(f"Requirements: {exc}") from None
    if current is not None and ruleset == (current or {}):
        return ruleset
    if not by.has_perm("site.manage_access"):
        allowed = {t.key for t in allowed_types(by)}
        for r in ruleset.get("rules", []):
            if r["type"] not in allowed:
                label = core_rules.RULE_TYPES[r["type"]].label
                raise RequirementsError(f"“{label}” can only be used by someone who manages access", 403)
    return ruleset


# --- alliance history ------------------------------------------------------------------------------------------


def _dt(v) -> datetime:
    return v if isinstance(v, datetime) else parse_datetime(v)


def fetch_alliance_history(corporation_id: int) -> list | None:
    """Ask public ESI and store the answer. None when ESI can't answer."""
    from conduit.esi.client import esi
    from conduit.esi.exceptions import EsiBackoff, EsiError

    from .models import CorpAllianceHistory

    try:
        data = esi().get(f"/corporations/{corporation_id}/alliancehistory/").data or []
    except (EsiError, EsiBackoff):
        log.warning("Couldn't read the alliance history of corporation %s", corporation_id, exc_info=True)
        return None
    rows = sorted(([r["start_date"], r.get("alliance_id")] for r in data if r.get("start_date")), key=lambda r: _dt(r[0]))
    CorpAllianceHistory.objects.update_or_create(corporation_id=corporation_id, defaults={"history": rows, "fetched_at": timezone.now()})
    return rows


def _corps_of(user) -> set[int]:
    from conduit.accounts.models import Character
    from conduit.sheet.overview.models import CorporationHistory

    corps = set(CorporationHistory.objects.filter(character__user=user).values_list("corporation_id", flat=True))
    corps |= {c for c in Character.objects.filter(user=user).values_list("corporation_id", flat=True) if c}
    return {c for c in corps if c not in NPC_CORPS}


def warm_alliance_history(user) -> int:
    """Fetch the alliance history of every corporation the user's characters were in that isn't fresh. Runs in a
    Celery task (``tasks.warm``), never in a web request."""
    from .models import CorpAllianceHistory

    corps = _corps_of(user)
    fresh = set(CorpAllianceHistory.objects.filter(corporation_id__in=corps, fetched_at__gt=timezone.now() - FRESH_FOR)
                .values_list("corporation_id", flat=True))
    n = 0
    for corp in sorted(corps - fresh):
        if fetch_alliance_history(corp) is not None:
            n += 1
    return n


def queue_warm(user) -> None:
    """Warm the cache after the web request is done (and only if something is missing or old)."""
    from django.db import transaction

    from .models import CorpAllianceHistory

    corps = _corps_of(user)
    if not corps:
        return
    fresh = CorpAllianceHistory.objects.filter(corporation_id__in=corps, fetched_at__gt=timezone.now() - FRESH_FOR).count()
    if fresh < len(corps):
        from .tasks import warm

        transaction.on_commit(lambda: warm.delay(user.pk))


def _alliance_at(history: list, when: datetime):
    """The alliance a corporation was in at ``when`` (None: none), from its history (oldest first)."""
    current = None
    for start, alliance in history:
        if _dt(start) <= when:
            current = alliance
        else:
            break
    return current


def days_in_alliances(character, alliances: set[int], now: datetime | None = None) -> int | None:
    """How long ``character`` has been in one of ``alliances`` without a break, up to now, in days. Moving between
    corporations or between those alliances doesn't break it; a moment outside them does. None: not known yet (an
    alliance history isn't fetched)."""
    from conduit.sheet.overview.models import CorporationHistory

    from .models import CorpAllianceHistory

    now = now or timezone.now()
    stints = list(CorporationHistory.objects.filter(character=character, is_deleted=False).order_by("start_date")
                  .values_list("start_date", "corporation_id"))
    if not stints:
        return None  # the corporation history isn't synced: no way to tell how long
    histories = {h.corporation_id: h.history for h in CorpAllianceHistory.objects.filter(corporation_id__in={c for _, c in stints})}
    # Walk back from now through each corporation stint, and through the alliance changes inside it.
    since = now
    for i in range(len(stints) - 1, -1, -1):
        start, corp = stints[i]
        end = now if i == len(stints) - 1 else stints[i + 1][0]
        if corp in NPC_CORPS:
            return max(0, (now - end).days)
        history = histories.get(corp)
        if history is None:
            return None
        # Points inside [start, end) where the alliance may change, newest first.
        points = [end] + sorted((_dt(s) for s, _ in history if (start is None or _dt(s) > start) and _dt(s) < end), reverse=True)
        segment_starts = points[1:] + [start]
        for seg_start, seg_end in zip(segment_starts, points):
            probe = seg_end - timedelta(seconds=1)
            if _alliance_at(history, probe) not in alliances:
                return max(0, (now - seg_end).days)
            since = seg_start
    return max(0, (now - since).days)


def _characters(user, scope: str):
    from conduit.accounts.models import Character

    qs = Character.objects.filter(user=user).select_related("info")
    if scope == "main":
        return [c for c in qs if c.pk == user.main_character_id]
    return list(qs)


def best_days_in_alliance(user, p: dict) -> int | None:
    values = [days_in_alliances(c, set(p["alliances"])) for c in _characters(user, p["scope"])]
    known = [v for v in values if v is not None]
    if known:
        return max(known)
    return None


def character_age_days(user, p: dict) -> int | None:
    chars = _characters(user, p["scope"] if p["scope"] == "main" else "any")
    births = [c.info.birthday for c in chars if getattr(c, "info", None) and c.info.birthday]
    if not births:
        return None
    return (timezone.now() - min(births)).days


def value_text(rule: dict, user) -> str:
    """The candidate's own number for the two rules of this plugin, e.g. "34 of 90 days"."""
    p = rule.get("params") or {}
    if rule.get("type") == "sigs_days_in_alliance":
        v = best_days_in_alliance(user, p)
        return "Not known yet: the alliance history is being fetched, look again in a minute" if v is None else f"{v} of {p['days']} days"
    if rule.get("type") == "sigs_character_age":
        v = character_age_days(user, p)
        return "Not known yet: the character's birthday hasn't been synced" if v is None else f"{v} of {p['days']} days"
    return ""


def checklist(user, ruleset: dict | None) -> list[dict]:
    """Each requirement in words, whether the user meets it, and their own number where there is one."""
    rules = (ruleset or {}).get("rules") or []
    out = []
    for rule, item in zip(rules, core_rules.check_ruleset(user, ruleset)):
        out.append({**item, "value": value_text(rule, user)})
    return out


def passes(user, ruleset: dict | None) -> bool:
    return core_rules.evaluate_ruleset(user, ruleset)


def describe(ruleset: dict | None) -> str:
    return core_rules.describe_ruleset(ruleset)


def data_stale(user) -> bool:
    """The synced skills are older than a day (or missing): skill checks may be out of date."""
    from conduit.accounts.models import Character
    from conduit.sheet.skills.models import SkillSummary

    chars = list(Character.objects.filter(user=user).values_list("pk", flat=True))
    if not chars:
        return True
    times = list(SkillSummary.objects.filter(character_id__in=chars).values_list("updated_at", flat=True))
    return len(times) < len(chars) or min(times) < timezone.now() - timedelta(days=1)
