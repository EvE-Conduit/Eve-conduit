"""Plugin declaration. Keep this file free of Django model imports."""

from celery.schedules import crontab
from conduit.plugins import NavItem, Plugin


class SigsPlugin(Plugin):
    id = "sigs"
    name = "SIGs"
    version = "1.0.2"
    description = ("Special interest groups open to the coalition: requests reviewed by several vetters with automatic "
                   "checks and vouches, stage groups that move people through Discord access, probation and re-vetting.")
    author = "EvE Conduit"
    url = "https://github.com/EvE-Conduit/plugins/tree/main/conduit-sigs"
    app = "conduit_sigs.apps.SigsConfig"
    api = "conduit_sigs.api:router"
    # Each SIG's own link: /public/p/sigs/<slug>, a page anyone can open, read only.
    public_api = "conduit_sigs.public_api:router"
    public_pages = True
    frontend = "conduit_sigs/plugin.js"
    # Candidates are mostly pilots of other coalition alliances, signed in as guests: they need the pages. Asking
    # still needs sigs.request (given to the states an administrator picks) and the program's own coalition list.
    members_only = False
    # Where its permissions show in Administration's permission picker (EvE Conduit 0.5.19+).
    permission_tiers = {"request": "member", "vet": "hr", "manage_programs": "director"}
    nav = (
        NavItem("SIGs", "", "shield-check"),
        NavItem("Programs", "programs", "wrench", permission="sigs.manage_programs"),
    )
    # A program's vetters may read a candidate's character sheets while that candidate's request is open.
    sheet_access = ("conduit_sigs.services:vetter_can_view",)
    group_rules = ("conduit_sigs.rules",)
    periodic_tasks = {
        # Probation ends, re-vets fall due and expire.
        "tick": {"task": "conduit_sigs.tasks.tick", "schedule": 3600.0},
        # Everyone in a program still has their main in the coalition. Every 30 minutes, like the core's affiliation
        # update it follows; the events in listeners.py catch most changes straight away.
        "coalition": {"task": "conduit_sigs.tasks.check_coalition", "schedule": 1800.0},
        # Vetted members who no longer meet the requirements are flagged to the vetters (nobody is removed for it).
        "requirements": {"task": "conduit_sigs.tasks.check_requirements", "schedule": crontab(hour=7, minute=40)},
    }
