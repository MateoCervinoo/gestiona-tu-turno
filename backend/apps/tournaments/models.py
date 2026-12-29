from django.db import models


class Club(models.Model):
    name = models.CharField(max_length=150)
    map_url = models.URLField()
    timezone = models.CharField(max_length=80)
    active = models.BooleanField(default=True)


class Court(models.Model):
    club = models.ForeignKey(Club, on_delete=models.PROTECT, related_name="courts")
    name = models.CharField(max_length=80)
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["club", "name"], name="unique_court_at_club")
        ]


class Opening(models.Model):
    """Weekly club hours, or a replacement for the weekly hours on a local date."""

    club = models.ForeignKey(Club, on_delete=models.PROTECT, related_name="openings")
    weekday = models.PositiveSmallIntegerField(null=True)
    date = models.DateField(null=True)
    start = models.TimeField(null=True)
    end = models.TimeField(null=True)


class SportRule(models.Model):
    kind = models.CharField(max_length=12, choices=[("division", "División"), ("format", "Formato")])


class RuleRevision(models.Model):
    rule = models.ForeignKey(SportRule, on_delete=models.PROTECT, related_name="revisions")
    label = models.CharField(max_length=100)
    active = models.BooleanField(default=True)
    parameters = models.JSONField()
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class Tournament(models.Model):
    scope = models.OneToOneField("organizations.TournamentScope", on_delete=models.PROTECT)
    name = models.CharField(max_length=160)
    timezone = models.CharField(max_length=80)
    dates = models.JSONField()
    price_minor = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3)
    unit = models.CharField(max_length=12, choices=[("player", "Jugador"), ("pair", "Pareja")])
    invitation_hours = models.PositiveIntegerField(default=48)
    payment_hours = models.PositiveIntegerField(default=24)
    policy = models.TextField()
    closes_at = models.DateTimeField(null=True)
    state = models.CharField(max_length=24, default="DRAFT")
    version = models.PositiveIntegerField(default=1)


class CourtWindow(models.Model):
    tournament = models.ForeignKey(Tournament, on_delete=models.PROTECT, related_name="windows")
    court = models.ForeignKey(Court, on_delete=models.PROTECT)
    start = models.DateTimeField()
    end = models.DateTimeField()


class Competition(models.Model):
    tournament = models.ForeignKey(Tournament, on_delete=models.PROTECT, related_name="competitions")
    division = models.ForeignKey(RuleRevision, on_delete=models.PROTECT, related_name="+")
    category = models.ForeignKey("accounts.CatalogValue", on_delete=models.PROTECT)
    format = models.ForeignKey(RuleRevision, on_delete=models.PROTECT, related_name="+")
    capacity = models.PositiveIntegerField()
    price_override = models.PositiveBigIntegerField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tournament", "division", "category"], name="unique_competition")
        ]


class Publication(models.Model):
    tournament = models.ForeignKey(Tournament, on_delete=models.PROTECT, related_name="publications")
    key = models.UUIDField()
    version = models.PositiveIntegerField()
    snapshot = models.JSONField()
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tournament", "key"], name="unique_publication_key")
        ]


class PublishedWindow(models.Model):
    tournament = models.ForeignKey(Tournament, on_delete=models.PROTECT, related_name="published_windows")
    court = models.ForeignKey(Court, on_delete=models.PROTECT)
    start = models.DateTimeField()
    end = models.DateTimeField()


class TournamentChange(models.Model):
    tournament = models.ForeignKey(Tournament, on_delete=models.PROTECT)
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    command = models.CharField(max_length=16)
    reason = models.CharField(max_length=500, blank=True)
    version = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)


class DrawRevision(models.Model):
    competition = models.ForeignKey(Competition, on_delete=models.PROTECT, related_name="draws")
    version = models.PositiveIntegerField()
    key = models.UUIDField()
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    published = models.BooleanField(default=False)
    structure = models.JSONField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["competition", "version"], name="draw_unique_revision"),
            models.UniqueConstraint(fields=["competition", "key"], name="draw_unique_command"),
            models.UniqueConstraint(fields=["competition"], condition=models.Q(published=True), name="draw_one_publication"),
        ]


class CompetitiveMatch(models.Model):
    draw = models.ForeignKey(DrawRevision, related_name="matches", on_delete=models.PROTECT)
    group = models.PositiveSmallIntegerField(null=True)
    round = models.PositiveSmallIntegerField(null=True)
    number = models.PositiveIntegerField()
    format = models.ForeignKey(RuleRevision, on_delete=models.PROTECT)
    left = models.ForeignKey("registrations.Entry", null=True, on_delete=models.PROTECT, related_name="+")
    right = models.ForeignKey("registrations.Entry", null=True, on_delete=models.PROTECT, related_name="+")
    left_source = models.ForeignKey("self", null=True, on_delete=models.PROTECT, related_name="left_descendants")
    right_source = models.ForeignKey("self", null=True, on_delete=models.PROTECT, related_name="right_descendants")
    court = models.ForeignKey(Court, null=True, on_delete=models.PROTECT)
    state = models.CharField(max_length=24, default="WAITING_PARTICIPANTS")
    started_at = models.DateTimeField(null=True)
    ended_at = models.DateTimeField(null=True)
    version = models.PositiveIntegerField(default=0)
    winner = models.ForeignKey("registrations.Entry", null=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["draw", "number"], name="draw_unique_match_number"),
            models.CheckConstraint(condition=~models.Q(left=models.F("right")), name="match_distinct_entries"),
        ]


class MatchParticipant(models.Model):
    match = models.ForeignKey(CompetitiveMatch, on_delete=models.PROTECT, related_name="participants")
    side = models.PositiveSmallIntegerField()
    member = models.ForeignKey("registrations.Participant", on_delete=models.PROTECT)
    player = models.ForeignKey("accounts.Player", on_delete=models.PROTECT)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["match", "player"], name="match_unique_player")]


class ResultRevision(models.Model):
    match = models.ForeignKey(CompetitiveMatch, on_delete=models.PROTECT, related_name="revisions")
    key = models.UUIDField()
    version = models.PositiveIntegerField()
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=500, blank=True)
    state = models.CharField(max_length=24)
    score = models.JSONField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["match", "version"], name="match_unique_revision"),
            models.UniqueConstraint(fields=["match", "key"], name="match_unique_command"),
        ]


class CompetitionFinish(models.Model):
    competition = models.OneToOneField(Competition, on_delete=models.PROTECT, related_name="finish")
    champion = models.ForeignKey("registrations.Entry", on_delete=models.PROTECT, related_name="+")
    runner_up = models.ForeignKey("registrations.Entry", on_delete=models.PROTECT, related_name="+")
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class GroupDecision(models.Model):
    draw = models.ForeignKey(DrawRevision, on_delete=models.PROTECT, related_name="decisions")
    group = models.PositiveSmallIntegerField()
    entries = models.JSONField()
    basis = models.JSONField()
    reason = models.CharField(max_length=500)
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class CorrectionCase(models.Model):
    match = models.ForeignKey(CompetitiveMatch, on_delete=models.PROTECT)
    key = models.UUIDField()
    version = models.PositiveIntegerField()
    proposed = models.JSONField()
    reason = models.CharField(max_length=500)
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["match", "key"], name="correction_case_command")]


class Replacement(models.Model):
    competition = models.ForeignKey(Competition, on_delete=models.PROTECT)
    member = models.ForeignKey("registrations.Participant", on_delete=models.PROTECT, related_name="replacements")
    outgoing = models.ForeignKey("accounts.Player", on_delete=models.PROTECT, related_name="+")
    incoming = models.ForeignKey("accounts.Player", on_delete=models.PROTECT, related_name="+")
    partner = models.ForeignKey("accounts.Player", on_delete=models.PROTECT, related_name="+")
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="+")
    reason = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    incoming_consent = models.DateTimeField(null=True)
    partner_consent = models.DateTimeField(null=True)
    fiscal_required = models.BooleanField()
    fiscal = models.ForeignKey("accounts.User", on_delete=models.PROTECT, null=True, related_name="+")
    applied_at = models.DateTimeField(null=True)
    key = models.UUIDField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["competition", "key"], name="replacement_command")]


class CorrectionDecision(models.Model):
    case = models.OneToOneField(CorrectionCase, on_delete=models.PROTECT, related_name="decision")
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    reason = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)


class GroupSlotPlan(models.Model):
    resolved = models.BooleanField(default=False)
    draw = models.OneToOneField(DrawRevision, on_delete=models.PROTECT, related_name="slot_plan")
    positions = models.JSONField()
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class ScheduleRevision(models.Model):
    tournament = models.ForeignKey(Tournament, on_delete=models.PROTECT, related_name="schedules")
    version = models.PositiveIntegerField()
    official = models.BooleanField(default=False)
    settings = models.JSONField()
    assignments = models.JSONField()
    reason = models.CharField(max_length=500, blank=True)
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tournament", "version"], name="schedule_revision_version")]


class ScheduleExtension(models.Model):
    window = models.OneToOneField(PublishedWindow, on_delete=models.PROTECT, related_name="extension")
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    reason = models.CharField(max_length=500)
    key = models.UUIDField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
