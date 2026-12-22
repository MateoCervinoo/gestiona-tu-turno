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
