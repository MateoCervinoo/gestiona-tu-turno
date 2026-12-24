from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower


class UserManager(BaseUserManager):
    def create_user(self, email, password=None):
        if not email:
            raise ValueError("Se requiere un email")
        user = self.model(email=email.strip().lower())
        user.set_password(password)
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    email = models.EmailField(unique=True)
    dev_alias = models.CharField(max_length=32, null=True, unique=True, editable=False)
    last_context = models.JSONField(default=dict, blank=True, editable=False)
    USERNAME_FIELD = "email"
    objects = UserManager()
    class Meta:
        constraints = [models.UniqueConstraint(Lower("email"), name="account_email_ci_unique")]

    verified_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_active(self):
        return self.verified_at is not None


class AccountLink(models.Model):
    class Purpose(models.TextChoices):
        ACTIVATE = "activate", "Activación"
        RECOVER = "recover", "Recuperación"

    user = models.ForeignKey(User, on_delete=models.PROTECT)
    purpose = models.CharField(max_length=8, choices=Purpose.choices)
    digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True)


class CatalogValue(models.Model):
    kind = models.CharField(max_length=12, choices=[("gender", "Género"), ("category", "Categoría")])
    label = models.CharField(max_length=80)
    position = models.PositiveIntegerField()
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["kind", "label"], name="identity_value_unique")]


class Player(models.Model):
    user = models.OneToOneField(User, on_delete=models.PROTECT)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=40)
    birth_date = models.DateField()
    gender = models.ForeignKey(CatalogValue, on_delete=models.PROTECT, related_name="+")
    category = models.ForeignKey(CatalogValue, null=True, on_delete=models.PROTECT, related_name="+")
    photo = models.URLField(blank=True)


class IdentityCorrection(models.Model):
    player = models.ForeignKey(Player, on_delete=models.PROTECT)
    actor = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=500)
    fields_changed = models.CharField(max_length=40)


class CatalogRevision(models.Model):
    value = models.ForeignKey(CatalogValue, on_delete=models.PROTECT, related_name="revisions")
    label = models.CharField(max_length=80)
    position = models.PositiveIntegerField()
    active = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)
    actor = models.ForeignKey(User, null=True, on_delete=models.PROTECT)
