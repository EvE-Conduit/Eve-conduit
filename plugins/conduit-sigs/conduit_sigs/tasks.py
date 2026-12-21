from celery import shared_task


@shared_task(ignore_result=True)
def tick():
    from conduit.plugins.services import is_enabled

    from . import services

    if is_enabled("sigs"):
        services.tick()


@shared_task(ignore_result=True)
def check_coalition():
    from conduit.plugins.services import is_enabled

    from . import services

    if is_enabled("sigs"):
        services.check_coalition()


@shared_task(ignore_result=True)
def warm(user_id: int):
    """Fetch the corporation alliance histories the "Days in alliance" rule needs for one person."""
    from conduit.accounts.models import User

    from .requirements import warm_alliance_history

    user = User.objects.filter(pk=user_id).first()
    if user is not None:
        warm_alliance_history(user)


@shared_task(ignore_result=True)
def check_requirements():
    from conduit.plugins.services import is_enabled

    from . import services

    if is_enabled("sigs"):
        services.check_requirements()
