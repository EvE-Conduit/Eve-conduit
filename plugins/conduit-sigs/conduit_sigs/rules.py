"""Group rule: vetted for a SIG program, so a smart group, Mumble or TeamSpeak can follow vetting too."""

from conduit.access.rules import Param, register_rule


def _programs():
    from .models import Program

    return [(str(pk), name) for pk, name in Program.objects.order_by("name").values_list("pk", "name")]


def _vetted(user, p):
    from .services import is_vetted

    return is_vetted(user, int(p["program"]), include_probation=p["probation"])


def _explain(p):
    from .models import Program

    name = Program.objects.filter(pk=int(p["program"])).values_list("name", flat=True).first() or f"#{p['program']} (deleted)"
    return f"Vetted for {name}" + (" (probation counts)" if p["probation"] else "")


register_rule(
    "sigs_vetted", "Vetted for SIG", _vetted, plugin="sigs", category="SIGs",
    params=(
        Param("program", "choice", "Program", choices=_programs),
        Param("probation", "bool", "People still on probation count too", default=False),
    ),
    description="Approved by the program's vetters and not ended since (re-vet expired, left the coalition).",
    explain=_explain,
)


CHARACTER_SCOPES = (("main", "Main character"), ("any", "Any character"))
AGE_SCOPES = (("main", "Main character"), ("oldest", "Oldest character"))


def _days_in_alliance(user, p):
    from .requirements import best_days_in_alliance

    v = best_days_in_alliance(user, p)
    return v is not None and v >= p["days"]


def _explain_days(p):
    from conduit.access.rules import _alliance_names

    who = "their main" if p["scope"] == "main" else "any character"
    return f"In {_alliance_names(p['alliances'])} for at least {p['days']} days without a break ({who})"


def _character_age(user, p):
    from .requirements import character_age_days

    v = character_age_days(user, p)
    return v is not None and v >= p["days"]


register_rule(
    "sigs_days_in_alliance", "Days in alliance", _days_in_alliance, plugin="sigs", category="Affiliation",
    params=(
        Param("alliances", "alliance", "In any of", multiple=True,
              help="Pick our alliance for days in the alliance, or every coalition alliance for days in the coalition."),
        Param("days", "int", "For at least (days)", default=30, min=0, max=10000),
        Param("scope", "choice", "Characters", choices=CHARACTER_SCOPES, default="main"),
    ),
    description="Unbroken time up to now in those alliances, counting moves between them, from the character's "
                "corporation history and each corporation's public alliance history. Unknown until that is fetched.",
    explain=_explain_days,
)

register_rule(
    "sigs_character_age", "Character age", _character_age, plugin="sigs", category="Character",
    params=(
        Param("days", "int", "At least (days old)", default=365, min=0, max=10000),
        Param("scope", "choice", "Character", choices=AGE_SCOPES, default="main"),
    ),
    description="From the character's birthday (synced with the character sheet).",
    explain=lambda p: f"{'Main' if p['scope'] == 'main' else 'Oldest'} character at least {p['days']} days old",
)
