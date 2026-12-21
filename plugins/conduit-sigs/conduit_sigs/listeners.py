"""Take people out of a program as soon as their main character leaves its alliances and corporations.

Only for things one person does (picking another main, removing a character) or an administrator does to one
account (moving a character). Not for ``user.state_changed``: the core's affiliation update recomputes everyone's
state one person at a time, so when a whole corporation drops out of an alliance (or ESI answers nonsense) each of
its members would be taken out one by one here, and the safety brake, which only sees a full run, would never get
the chance to hold them. Those changes are left to the 30-minute check, where the brake applies.
"""

from conduit.events import bus


@bus.on("character.main_changed", "character.moved", "character.removed")
def recheck(event):
    from conduit.plugins.services import is_enabled

    from .models import Membership, Request

    if not is_enabled("sigs"):
        return
    user_ids = {event.payload.get("user_id"), event.payload.get("from_user_id")} - {None}
    for user_id in user_ids:
        if (Membership.objects.filter(user_id=user_id).exclude(stage=Membership.Stage.ENDED).exists()
                or Request.objects.filter(user_id=user_id, status__in=Request.OPEN_STATES).exists()):
            from . import services

            services.check_coalition(user_ids=[user_id])
