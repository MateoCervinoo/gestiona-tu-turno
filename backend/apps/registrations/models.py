from django.db import models


class Entry(models.Model):
    publication = models.ForeignKey("tournaments.Publication", on_delete=models.PROTECT)
    agreed_publication = models.ForeignKey(
        "tournaments.Publication", related_name="+", null=True, on_delete=models.PROTECT
    )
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
    recipient = models.ForeignKey("accounts.Player", null=True, on_delete=models.PROTECT)
    participant = models.ForeignKey(Participant, on_delete=models.PROTECT)
    event = models.CharField(max_length=100)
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


class BankAccount(models.Model):
    organization = models.OneToOneField(
        "organizations.Organization", on_delete=models.PROTECT
    )
    holder = models.CharField(max_length=160)
    alias = models.CharField(max_length=80, blank=True)
    account_number = models.CharField(max_length=22, blank=True)


class Transfer(models.Model):
    entry = models.ForeignKey(Entry, related_name="transfers", on_delete=models.PROTECT)
    payer = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    submitted_by = models.ForeignKey(
        "accounts.User", null=True, related_name="+", on_delete=models.PROTECT
    )
    submission_reason = models.CharField(max_length=500, blank=True)
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    reference = models.CharField(max_length=100)
    proof = models.BinaryField()
    content_type = models.CharField(max_length=32)
    key = models.UUIDField()
    status = models.CharField(max_length=16, default="PENDING")
    late = models.BooleanField(default=False)
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewer = models.ForeignKey(
        "accounts.User", related_name="+", null=True, on_delete=models.PROTECT
    )
    reviewed_at = models.DateTimeField(null=True)
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["entry", "key"], name="transfer_request_once"
            ),
            models.UniqueConstraint(
                fields=["organization", "reference"],
                condition=models.Q(status="APPROVED"),
                name="verified_bank_reference_once",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="transfer_positive"
            ),
        ]


class Refund(models.Model):
    transfer = models.ForeignKey(
        Transfer, related_name="refunds", on_delete=models.PROTECT
    )
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=22, decimal_places=2)
    reason = models.TextField()
    key = models.UUIDField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["transfer", "key"], name="refund_request_once"
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gt=0), name="refund_positive"
            ),
        ]


class BankChange(models.Model):
    account = models.ForeignKey(BankAccount, on_delete=models.PROTECT)
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=500)


class PaymentMail(models.Model):
    notice = models.OneToOneField(Notice, on_delete=models.PROTECT)
    message = models.TextField()
    delivered_at = models.DateTimeField(null=True)
