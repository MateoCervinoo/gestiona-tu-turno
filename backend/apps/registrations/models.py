from django.db import models


class Entry(models.Model):
    publication = models.ForeignKey("tournaments.Publication", on_delete=models.PROTECT)
    competition = models.PositiveBigIntegerField()
    creator = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    state = models.CharField(max_length=24, default="WAITING_PARTNER")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True)
    availability_locked_at = models.DateTimeField(null=True)
    reserved_until = models.DateTimeField(null=True)


class Participant(models.Model):
    entry = models.ForeignKey(
        Entry, on_delete=models.PROTECT, related_name="participants"
    )
    email = models.EmailField()
    player = models.ForeignKey("accounts.Player", null=True, on_delete=models.PROTECT)
    token_digest = models.CharField(max_length=64, null=True, unique=True)
    consented_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["entry", "email"], name="entry_distinct_email"
            )
        ]


class Notice(models.Model):
    participant = models.ForeignKey(Participant, on_delete=models.PROTECT)
    event = models.CharField(max_length=24)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["participant", "event"], name="entry_notice_once"
            )
        ]


class Review(models.Model):
    entry = models.ForeignKey(Entry, on_delete=models.PROTECT, related_name="reviews")
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    action = models.CharField(max_length=32)
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class Availability(models.Model):
    participant = models.ForeignKey(
        Participant, on_delete=models.PROTECT, related_name="availability"
    )
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    blocks = models.JSONField()
    clubs = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)


class SportingRecord(models.Model):
    participant = models.ForeignKey(Participant, on_delete=models.PROTECT)
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    kind = models.CharField(max_length=12)
    category = models.ForeignKey(
        "accounts.CatalogValue", null=True, on_delete=models.PROTECT
    )
    tag = models.CharField(max_length=80, blank=True)
    text = models.TextField()
    reason = models.TextField()
    previous = models.OneToOneField(
        "self", null=True, related_name="replacement", on_delete=models.PROTECT
    )
    created_at = models.DateTimeField(auto_now_add=True)


class FiscalCase(models.Model):
    entry = models.ForeignKey(Entry, on_delete=models.PROTECT, related_name="cases")
    assigned = models.ForeignKey("accounts.User", null=True, on_delete=models.PROTECT)
    status = models.CharField(max_length=24, default="REQUESTED")
    opened_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True)
    review_of = models.ForeignKey("self", null=True, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["entry"],
                condition=models.Q(resolved_at=None),
                name="one_open_case_per_entry",
            )
        ]


class Alternative(models.Model):
    original = models.ForeignKey(
        Entry, on_delete=models.PROTECT, related_name="alternatives"
    )
    replacement = models.OneToOneField(
        Entry, on_delete=models.PROTECT, related_name="proposal"
    )
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class AvailabilityRequest(models.Model):
    participant = models.ForeignKey(Participant, on_delete=models.PROTECT)
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    blocks = models.JSONField()
    clubs = models.JSONField()
    status = models.CharField(max_length=12, default="PENDING")
    reviewer = models.ForeignKey(
        "accounts.User", null=True, related_name="+", on_delete=models.PROTECT
    )
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True)


class RevisionConsent(models.Model):
    participant = models.ForeignKey(
        Participant, on_delete=models.PROTECT, related_name="revision_consents"
    )
    publication = models.ForeignKey("tournaments.Publication", on_delete=models.PROTECT)
    accepted_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["participant", "publication"], name="one_consent_per_revision"
            )
        ]
