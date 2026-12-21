from celery import shared_task


#: A sync that couldn't reach Discord (or was rate limited, or hit an error on Discord's side) is tried again after
#: 1, 2, 4, 8 and 15 minutes; after that the 6-hourly full sync has it. Without this, someone who lost a group while
#: Discord was busy kept its role until then.
RETRIES = 5


def _backoff(retries: int) -> int:
    return min(60 * 2 ** retries, 900)


@shared_task(ignore_result=True, bind=True, max_retries=RETRIES)
def sync_user(self, user_id: int):
    from conduit.accounts.models import User
    from conduit.plugins.services import is_enabled

    from . import services

    from .discord_api import allow_waiting

    user = User.objects.filter(pk=user_id).select_related("main_character__corporation", "main_character__alliance").first()
    if user is None or not is_enabled("discord"):
        return
    with allow_waiting():
        _error, again = services.sync_user_result(user)
    # Not when tasks run inline (no Redis): a retry would run straight away, inside the request.
    if again and not self.request.is_eager and self.request.retries < RETRIES:
        raise self.retry(countdown=_backoff(self.request.retries))


@shared_task(ignore_result=True)
def sync_all():
    from conduit.plugins.services import is_enabled

    from . import services

    from .discord_api import allow_waiting

    if is_enabled("discord"):
        with allow_waiting():
            return services.sync_all()


@shared_task(ignore_result=True, bind=True, max_retries=RETRIES)
def sync_server(self, server_id: int):
    """Everyone who joined one extra server from here (after its role mappings changed). Tried again like
    ``sync_user`` when Discord couldn't be reached for some of them."""
    from conduit.plugins.services import is_enabled

    from . import servers
    from .discord_api import allow_waiting
    from .models import ExtraServer

    server = ExtraServer.objects.filter(pk=server_id).first()
    if server is None or not is_enabled("discord"):
        return
    with allow_waiting():
        result = servers.sync_server(server)
    if result["again"] and not self.request.is_eager and self.request.retries < RETRIES:
        raise self.retry(countdown=_backoff(self.request.retries))
    return result


@shared_task(ignore_result=True)
def end_guest_stays():
    """Remove guests whose temporary link ran out or was withdrawn."""
    from conduit.plugins.services import is_enabled

    from . import guests

    from .discord_api import allow_waiting

    if is_enabled("discord"):
        with allow_waiting():
            return guests.end_due()


@shared_task(ignore_result=True, bind=True, max_retries=5)
def undo_guest_channels(self):
    """Put the channel settings back to what they were before the bot changed them (finishing what the button
    started when Discord rate limited it)."""
    from conduit.plugins.services import is_enabled

    from . import guests
    from .discord_api import DiscordError, allow_waiting
    from .models import DiscordSettings

    if not is_enabled("discord"):
        return
    try:
        with allow_waiting():
            return guests.undo_channel_changes(DiscordSettings.load())
    except DiscordError as exc:
        raise self.retry(countdown=60, exc=exc) from None


@shared_task(ignore_result=True, bind=True, max_retries=5)
def hide_guest_channels(self):
    """Does nothing: the bot no longer changes roles' channel settings. Kept for jobs queued by an older version."""
