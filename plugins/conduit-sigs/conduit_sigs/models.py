from django.conf import settings
from django.contrib.auth.models import Group
from django.db import models


class Program(models.Model):
    """One special interest group (SIG) that vets the people who want in, e.g. "Black Ops SIG"."""

    name = models.CharField(max_length=100)
    #: The SIG's own link: /public/p/sigs/<slug>. Lowercase letters, digits and dashes.
    slug = models.SlugField(max_length=40, unique=True)
    #: Whether the public page and the join form take requests. Off: the page says the SIG isn't taking requests.
    link_enabled = models.BooleanField(default=True)
    #: Markdown, shown on the public page and above the questions.
    description = models.TextField(blank=True)
    #: Requests can be opened at all (by candidates, or by vetters for invite-only programs).
    open = models.BooleanField(default=True)

    # Stage groups: moving between them is what changes Discord roles (and anything else that follows groups).
    candidate_group = models.ForeignKey(Group, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    probation_group = models.ForeignKey(Group, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    vetted_group = models.ForeignKey(Group, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    #: Only members of this group (who also hold sigs.vet) review this program's requests.
    vetter_group = models.ForeignKey(Group, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    approvals_needed = models.PositiveSmallIntegerField(default=2)
    #: A single "reject" vote rejects the request.
    veto = models.BooleanField(default=True)
    #: Vetted members of the program may vouch for candidates.
    vouches_allowed = models.BooleanField(default=True)
    #: Vouches a request needs before it can be approved (0: none needed).
    vouches_required = models.PositiveSmallIntegerField(default=0)
    #: [{id, label, help, kind: text|long|yesno|choice, choices: [...], required}]
    questions = models.JSONField(default=list, blank=True)
    #: ESI scopes the SIG asks candidates to have granted, shown to them before they ask (informational).
    esi_scopes = models.JSONField(default=list, blank=True)

    # Who may ask: the coalition (their main character's alliance or corporation), or one of these states or groups.
    # All empty: anyone holding sigs.request.
    allowed_alliances = models.ManyToManyField("eve.EveAlliance", blank=True, related_name="+")
    allowed_corporations = models.ManyToManyField("eve.EveCorporation", blank=True, related_name="+")
    allowed_states = models.ManyToManyField("access.State", blank=True, related_name="+")
    allowed_groups = models.ManyToManyField(Group, blank=True, related_name="+")
    #: Only vetters can open a request for someone.
    invite_only = models.BooleanField(default=False)
    #: What a candidate must meet to ask: a rule set in the format of group requirements (``conduit.access.rules``).
    requirements = models.JSONField(default=dict, blank=True)
    #: List the requirements in words on the public page (off for SIGs that don't want their doctrine skills known).
    show_requirements_public = models.BooleanField(default=True)

    #: Days approved people spend in the probation group before moving to the vetted group (needs probation_group).
    probation_days = models.PositiveIntegerField(default=0)
    #: Vetted members get a new request this many days after being vetted (0: never).
    revet_days = models.PositiveIntegerField(default=0)
    #: Days a re-vet request stays open; not approved by then, they lose the vetted group.
    revet_grace_days = models.PositiveIntegerField(default=14)
    #: Safety brake: one coalition check that would take out more than this share of the program's people (and at
    #: least ``BRAKE_MINIMUM``) takes out nobody and asks the managers to confirm. 0: off.
    brake_percent = models.PositiveSmallIntegerField(default=25)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        permissions = [
            ("request", "Can ask to be vetted for a SIG"),
            ("vet", "Can vet requests (in the program's vetter group)"),
            ("manage_programs", "Can set up SIG programs"),
        ]

    def __str__(self):
        return self.name

    @property
    def has_coalition(self) -> bool:
        return any(m.exists() for m in (self.allowed_alliances, self.allowed_corporations, self.allowed_states, self.allowed_groups))


class Request(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CHECKS = "checks", "Checks running"
        VOTING = "voting", "Voting"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"
        EXPIRED = "expired", "Expired"

    class Kind(models.TextChoices):
        NEW = "new", "New"
        REVET = "revet", "Re-vet"

    OPEN_STATES = (Status.OPEN, Status.CHECKS, Status.VOTING)

    program = models.ForeignKey(Program, on_delete=models.PROTECT, related_name="requests")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sig_requests")
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.NEW)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN, db_index=True)
    #: {question id: answer}
    answers = models.JSONField(default=dict, blank=True)
    #: A vetter who opened it for them (invite only); null when they asked themselves or it's a re-vet.
    opened_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    #: The automatic checks as last run.
    checks = models.JSONField(default=dict, blank=True)
    checks_at = models.DateTimeField(null=True, blank=True)
    #: Re-vet requests: when they expire.
    due_at = models.DateTimeField(null=True, blank=True)
    #: Why it ended other than by a vote: "withdrawn", "expired", "left_coalition", "program_closed".
    end_reason = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_open(self) -> bool:
        return self.status in self.OPEN_STATES


class Vote(models.Model):
    class Choice(models.TextChoices):
        APPROVE = "approve", "Approve"
        REJECT = "reject", "Reject"
        ABSTAIN = "abstain", "Abstain"

    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name="votes")
    voter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    choice = models.CharField(max_length=8, choices=Choice.choices)
    #: Only other vetters see it.
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["request", "voter"], name="sigs_vote_unique")]


class Vouch(models.Model):
    """A vetted member of the program saying they know the candidate. Only vetters see it."""

    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name="vouches")
    voucher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["request", "voucher"], name="sigs_vouch_unique")]


class Message(models.Model):
    """A message on a request. Internal ones are for vetters only; the candidate never sees who wrote to them."""

    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    text = models.TextField()
    internal = models.BooleanField(default=False)
    #: Status changes are logged as messages too ("approved", "withdrawn"...).
    event = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class Membership(models.Model):
    """Someone a program approved: on probation, vetted, or no longer (``ended``)."""

    class Stage(models.TextChoices):
        PROBATION = "probation", "Probation"
        VETTED = "vetted", "Vetted"
        ENDED = "ended", "Ended"

    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sig_memberships")
    stage = models.CharField(max_length=10, choices=Stage.choices, db_index=True)
    request = models.ForeignKey(Request, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    since = models.DateTimeField()
    probation_until = models.DateTimeField(null=True, blank=True)
    vetted_at = models.DateTimeField(null=True, blank=True)
    #: When the next re-vet request opens (null: never).
    revet_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    #: "revet_expired", "left_coalition", "removed".
    end_reason = models.CharField(max_length=20, blank=True)
    #: The program's requirements they no longer meet (the daily check), in words; empty when all is well. Only
    #: flagged to the vetters: nobody is removed for it.
    requirements_failing = models.JSONField(default=list, blank=True)
    flagged_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-since"]
        constraints = [models.UniqueConstraint(fields=["program", "user"], name="sigs_membership_unique")]

    @property
    def active(self) -> bool:
        return self.stage != self.Stage.ENDED


class CorpAllianceHistory(models.Model):
    """A corporation's alliance history from public ESI (``/corporations/{id}/alliancehistory/``), kept for a day.
    Used by the "Days in alliance" rule, which must never call ESI itself."""

    corporation_id = models.BigIntegerField(primary_key=True)
    #: [[start date ISO, alliance id or null], ...], oldest first.
    history = models.JSONField(default=list)
    fetched_at = models.DateTimeField()


class RemovalBatch(models.Model):
    """Removals the safety brake held back, waiting for a manager to confirm. The next check replaces it."""

    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name="removal_batches")
    #: [{"user_id", "name", "main", "alliance", "corporation"}]
    people = models.JSONField(default=list)
    #: How many people the program had when the brake held.
    population = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    #: Replaced by a newer check (or nobody to remove any more) before anyone confirmed it.
    dropped_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def pending(self) -> bool:
        return self.confirmed_at is None and self.dropped_at is None
