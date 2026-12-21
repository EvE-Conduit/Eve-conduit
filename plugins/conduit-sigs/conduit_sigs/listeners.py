"""Take people out of a program as soon as their main character leaves its alliances and corporations."""

from conduit.events import bus


@bus.on("user.state_changed", "character.main_changed", "character.moved", "character.removed")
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
