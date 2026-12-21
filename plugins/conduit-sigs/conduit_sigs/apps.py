from django.apps import AppConfig


class SigsConfig(AppConfig):
    name = "conduit_sigs"
    label = "sigs"
    verbose_name = "SIGs"

    def ready(self):
        from conduit.events import bus
        from conduit.notify.services import register_category

        from . import listeners  # noqa: F401  (leaving the coalition takes people out at once)

        register_category("p.sigs", "SIGs")
        # They name the people asking, so they only go to webhooks that pick them by name (private).
        bus.register("sigs.requested", "SIG access requested", "Someone asked to join a SIG, or a vetter opened a request for them",
                     plugin="sigs", private=True, alert=True, manage="sigs.manage_programs")
        bus.register("sigs.decided", "SIG request decided", "A SIG vetting request was approved, rejected or ended",
                     plugin="sigs", private=True)
        bus.register("sigs.revet_due", "SIG re-vet due", "A vetted SIG member's re-vet request was opened",
                     plugin="sigs", private=True)
