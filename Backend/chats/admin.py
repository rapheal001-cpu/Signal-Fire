from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display
from .models import (
    DirectChat,
    DirectMessage,
    DirectMessageRead,
    GroupChat,
    GroupMember,
    GroupMessage,
    GroupMessageRead,
)


# ─── Direct Chat ───────────────────────────────────────────
@admin.register(DirectChat)
class DirectChatAdmin(ModelAdmin):
    list_display = [
        "participants",
        "is_active",
        "message_count",
        "created_at",
        "updated_at",
    ]
    list_filter = ["is_active", "created_at"]
    search_fields = [
        "sender__email",
        "receiver__email",
        "sender__first_name",
        "receiver__first_name",
    ]
    readonly_fields = ["identifier", "created_at", "updated_at"]
    date_hierarchy = "created_at"

    fieldsets = (
        (_("Participants"), {"fields": ("sender", "receiver")}),
        (_("Status"), {"fields": ("is_active",)}),
        (_("Metadata"), {"fields": ("identifier", "created_at", "updated_at")}),
    )

    @display(description=_("Participants"))
    def participants(self, obj):
        return f"{obj.sender.email} ↔ {obj.receiver.email}"

    @display(description=_("Messages"))
    def message_count(self, obj):
        return obj.messages.filter(is_deleted=False).count()


# ─── Direct Message ────────────────────────────────────────
@admin.register(DirectMessage)
class DirectMessageAdmin(ModelAdmin):
    list_display = [
        "sender",
        "chat_link",
        "message_type",
        "content_preview",
        "has_caption",
        "is_deleted",
        "created_at",
    ]
    list_filter = ["message_type", "is_deleted", "is_edited", "created_at"]
    search_fields = ["content", "sender__email", "sender__first_name"]
    readonly_fields = [
        "identifier",
        "message_type",
        "file_name",
        "file_size",
        "created_at",
        "updated_at",
    ]
    date_hierarchy = "created_at"

    fieldsets = (
        (_("Sender & Chat"), {"fields": ("chat", "sender")}),
        (
            _("Content"),
            {
                "fields": (
                    "message_type",
                    "content",
                    "image",
                    "file",
                    "file_name",
                    "file_size",
                )
            },
        ),
        (_("Reply"), {"fields": ("reply_to",)}),
        (
            _("Status"),
            {"fields": ("is_deleted", "deleted_at", "is_edited", "edited_at")},
        ),
        (_("Metadata"), {"fields": ("identifier", "created_at", "updated_at")}),
    )

    @display(description=_("Chat"))
    def chat_link(self, obj):
        return f"DM #{obj.chat.identifier}"

    @display(description=_("Content"), ordering="content")
    def content_preview(self, obj):
        if obj.is_deleted:
            return format_html('<span style="color:#ef4444;">[Deleted]</span>')
        if obj.image and obj.file:
            return "[Image + File]"
        if obj.image:
            return "[Image]" + (f": {obj.content[:25]}" if obj.content else "")
        if obj.file:
            return f"[File: {obj.file_name}]"
        return obj.content[:50] if obj.content else "-"

    @display(description=_("Has Caption"), boolean=True)
    def has_caption(self, obj):
        return bool(obj.content) and (bool(obj.image) or bool(obj.file))


# ─── Group Chat ────────────────────────────────────────────
@admin.register(GroupChat)
class GroupChatAdmin(ModelAdmin):
    list_display = ["name", "member_count", "creator", "is_active", "created_at"]
    list_filter = ["is_active", "created_at"]
    search_fields = ["name", "description", "creator__email"]
    readonly_fields = ["identifier", "created_at", "updated_at"]
    date_hierarchy = "created_at"

    fieldsets = (
        (_("Group Info"), {"fields": ("name", "description", "avatar")}),
        (_("Creator"), {"fields": ("creator",)}),
        (_("Status"), {"fields": ("is_active",)}),
        (_("Metadata"), {"fields": ("identifier", "created_at", "updated_at")}),
    )

    @display(description=_("Members"))
    def member_count(self, obj):
        return obj.members.filter(is_active=True).count()


# ─── Group Member ──────────────────────────────────────────
@admin.register(GroupMember)
class GroupMemberAdmin(ModelAdmin):
    list_display = ["user", "group", "role", "is_active", "is_muted", "joined_at"]
    list_filter = ["role", "is_active", "is_muted", "joined_at"]
    list_editable = ["role", "is_active"]
    search_fields = ["user__email", "group__name"]
    autocomplete_fields = ["user", "group"]


# ─── Group Message ───────────────────────────────────────────
@admin.register(GroupMessage)
class GroupMessageAdmin(ModelAdmin):
    list_display = [
        "sender",
        "group",
        "message_type",
        "content_preview",
        "read_count",
        "is_deleted",
        "created_at",
    ]
    list_filter = ["message_type", "is_deleted", "is_edited", "created_at"]
    search_fields = ["content", "sender__email", "group__name"]
    readonly_fields = [
        "identifier",
        "message_type",
        "file_name",
        "file_size",
        "read_count",
        "created_at",
        "updated_at",
    ]
    date_hierarchy = "created_at"

    fieldsets = (
        (_("Sender & Group"), {"fields": ("group", "sender")}),
        (
            _("Content"),
            {
                "fields": (
                    "message_type",
                    "content",
                    "image",
                    "file",
                    "file_name",
                    "file_size",
                )
            },
        ),
        (_("Reply"), {"fields": ("reply_to",)}),
        (
            _("Status"),
            {
                "fields": (
                    "is_deleted",
                    "deleted_at",
                    "is_edited",
                    "edited_at",
                    "read_count",
                )
            },
        ),
        (_("Metadata"), {"fields": ("identifier", "created_at", "updated_at")}),
    )

    @display(description=_("Content"), ordering="content")
    def content_preview(self, obj):
        if obj.is_deleted:
            return format_html('<span style="color:#ef4444;">[Deleted]</span>')
        if obj.image and obj.file:
            return "[Image + File]"
        if obj.image:
            return "[Image]" + (f": {obj.content[:25]}" if obj.content else "")
        if obj.file:
            return f"[File: {obj.file_name}]"
        return obj.content[:50] if obj.content else "-"


# ─── Read Receipts ─────────────────────────────────────────
@admin.register(DirectMessageRead)
class DirectMessageReadAdmin(ModelAdmin):
    list_display = ["chat", "user", "last_read_message", "updated_at"]
    list_filter = ["updated_at"]
    search_fields = ["chat__sender__email", "chat__receiver__email", "user__email"]
    autocomplete_fields = ["chat", "user", "last_read_message"]
    readonly_fields = ["updated_at"]


@admin.register(GroupMessageRead)
class GroupMessageReadAdmin(ModelAdmin):
    list_display = ["message", "user", "read_at"]
    list_filter = ["read_at"]
    search_fields = ["message__content", "user__email", "message__group__name"]
    autocomplete_fields = ["message", "user"]
    readonly_fields = ["read_at"]
