from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import User, VerificationCode, Notification


# ─── User Admin ────────────────────────────────────────────
@admin.register(User)
class UserAdmin(ModelAdmin):
    list_display = [
        "email",
        "display_name",
        "username",
        "phone_number",
        "is_email_verified",
        "is_active",
        "is_staff",
        "date_joined",
        "password_status",
    ]

    list_filter = [
        "is_email_verified",
        "is_active",
        "is_staff",
        "is_superuser",
        "date_joined",
    ]

    search_fields = [
        "email",
        "first_name",
        "last_name",
        "username",
        "phone_number",
    ]

    ordering = ["-date_joined"]

    readonly_fields = [
        "identifier",
        "date_joined",
        "last_login",
    ]

    fieldsets = (
        (
            _("Profile"),
            {
                "classes": ["tab"],
                "fields": (
                    "identifier",
                    "first_name",
                    "last_name",
                    "username",
                ),
            },
        ),
        (
            _("Contact"),
            {
                "classes": ["tab"],
                "fields": (
                    "email",
                    "phone_number",
                    "is_email_verified",
                ),
            },
        ),
        (
            _("Permissions"),
            {
                "classes": ["tab"],
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (
            _("Important Dates"),
            {
                "classes": ["tab"],
                "fields": (
                    "last_login",
                    "date_joined",
                ),
            },
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ["wide"],
                "fields": (
                    "email",
                    "password1",
                    "password2",
                    "is_email_verified",
                ),
            },
        ),
    )

    @display(description=_("Name"), ordering="first_name")
    def display_name(self, obj):
        if obj.first_name or obj.last_name:
            return f"{obj.first_name} {obj.last_name}".strip()
        return "-"

    @display(description=_("Has Password"), boolean=True)
    def password_status(self, obj):
        return obj.has_usable_password()


# ─── Verification Code Admin ───────────────────────────────
@admin.register(VerificationCode)
class VerificationCodeAdmin(ModelAdmin):
    list_display = [
        "user_email",
        "code",
        "is_used",
        "expired_status",
        "created_at",
        "expires_at",
    ]

    list_filter = [
        "is_used",
        "created_at",
        "expires_at",
    ]

    search_fields = [
        "user__email",
        "code",
    ]

    readonly_fields = [
        "user",
        "code",
        "created_at",
        "expires_at",
        "is_used",
        "is_expired",
    ]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "user",
                    "code",
                    "is_used",
                    "is_expired",
                    "created_at",
                    "expires_at",
                ),
            },
        ),
    )

    def has_add_permission(self, request):
        return False

    @display(description=_("User"), ordering="user__email")
    def user_email(self, obj):
        return obj.user.email

    @display(description=_("Status"), boolean=True)
    def expired_status(self, obj):
        return not obj.is_expired


# ─── Notification Admin ────────────────────────────────────
@admin.register(Notification)
class NotificationAdmin(ModelAdmin):
    list_display = [
        "user_email",
        "message_preview",
        "is_read",
        "created_at",
    ]

    list_filter = [
        "is_read",
        "created_at",
    ]

    search_fields = [
        "user__email",
        "message",
    ]

    list_editable = ["is_read"]

    readonly_fields = ["created_at"]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "user",
                    "message",
                    "is_read",
                    "created_at",
                ),
            },
        ),
    )

    @display(description=_("User"), ordering="user__email")
    def user_email(self, obj):
        return obj.user.email

    @display(description=_("Message"))
    def message_preview(self, obj):
        return obj.message[:50] + "..." if len(obj.message) > 50 else obj.message
