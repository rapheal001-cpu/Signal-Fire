import uuid
from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser,
    PermissionsMixin,
    BaseUserManager,
)
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from phonenumber_field.modelfields import PhoneNumberField
from signal_fire.utils import generate_code, _generate_expiry


# ─── Manager ───────────────────────────────────────────────
class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_("Email is required"))

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)

        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_email_verified", True)
        
        return self.create_user(email, password, **extra_fields)


# ─── User Model ────────────────────────────────────────────
class User(AbstractBaseUser, PermissionsMixin):
    identifier = models.UUIDField(
        default=uuid.uuid4, editable=False, verbose_name=_("Identifier")
    )
    first_name = models.CharField(
        max_length=30, blank=True, verbose_name=_("First Name")
    )
    last_name = models.CharField(max_length=30, blank=True, verbose_name=_("Last Name"))
    username = models.CharField(
        max_length=10, unique=True, null=True, blank=True, verbose_name=_("Username")
    )
    email = models.EmailField(
        max_length=254, unique=True, verbose_name=_("Email Address")
    )
    phone_number = PhoneNumberField(
        unique=True, null=True, blank=True, verbose_name=_("Phone Number")
    )
    is_email_verified = models.BooleanField(
        default=False, verbose_name=_("Email Verified")
    )

    date_joined = models.DateTimeField(auto_now_add=True, verbose_name=_("Date Joined"))
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))
    is_staff = models.BooleanField(default=False, verbose_name=_("Is Staff"))

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]
        verbose_name = _("User")
        verbose_name_plural = _("Users")
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["username"]),
            models.Index(fields=["phone_number"]),
        ]

    def __str__(self):
        return self.email

    @property
    def display_name(self):
        if self.first_name or self.last_name:
            return f"{self.first_name} {self.last_name}".strip()
        return self.email

    def verify_email(self):
        """Call this after OTP confirmation."""
        self.is_email_verified = True
        self.save(update_fields=["is_email_verified"])


# ─── Verification Code Model ───────────────────────────────
class VerificationCode(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="verification_code",
        verbose_name=_("User"),
    )
    code = models.CharField(
        max_length=6, default=generate_code, verbose_name=_("Verification Code")
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    expires_at = models.DateTimeField(
        default=_generate_expiry, verbose_name=_("Expires At")
    )
    is_used = models.BooleanField(default=False, verbose_name=_("Is Used"))

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    def mark_used(self):
        self.is_used = True
        self.save(update_fields=["is_used"])

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("Verification Code")
        verbose_name_plural = _("Verification Codes")

    def __str__(self):
        return f"Code for {self.user.email}"


# ─── Notification Model ────────────────────────────────────
class Notification(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name=_("User"),
    )
    message = models.TextField(verbose_name=_("Message"))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    is_read = models.BooleanField(default=False, verbose_name=_("Is Read"))

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("Notification")
        verbose_name_plural = _("Notifications")
