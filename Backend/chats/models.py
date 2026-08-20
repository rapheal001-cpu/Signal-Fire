import uuid
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from accounts.models import User


# ─── Abstract Base for Messages ────────────────────────────
class BaseMessage(models.Model):
    class MessageType(models.TextChoices):
        TEXT = "text", _("Text")
        IMAGE = "image", _("Image")
        FILE = "file", _("File")

    identifier = models.UUIDField(default=uuid.uuid4, editable=False)
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name=_("Sender"),
    )
    content = models.TextField(blank=True, verbose_name=_("Message Text"))

    message_type = models.CharField(
        max_length=10,
        choices=MessageType.choices,
        default=MessageType.TEXT,
        verbose_name=_("Message Type"),
    )

    # Image (photos displayed inline like WhatsApp)
    image = models.ImageField(
        upload_to="chat_images/%Y/%m/%d/",
        blank=True,
        null=True,
        verbose_name=_("Image"),
    )

    # File (PDFs, docs, audio, etc.)
    file = models.FileField(
        upload_to="chat_files/%Y/%m/%d/",
        blank=True,
        null=True,
        verbose_name=_("File"),
    )
    file_name = models.CharField(
        max_length=255, blank=True, verbose_name=_("File Name")
    )
    file_size = models.PositiveIntegerField(
        null=True, blank=True, verbose_name=_("File Size (bytes)")
    )

    # Reply to another message
    reply_to = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replies",
        verbose_name=_("Reply To"),
    )

    # Soft delete
    is_deleted = models.BooleanField(default=False, verbose_name=_("Deleted"))
    deleted_at = models.DateTimeField(null=True, blank=True)

    # Edit tracking
    is_edited = models.BooleanField(default=False, verbose_name=_("Edited"))
    edited_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Sent At"))
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def __str__(self):
        preview = self.content[:30] if self.content else f"[{self.message_type}]"
        return f"{self.sender.email}: {preview}"

    def clean(self):
        # Must have at least text, image, or file
        if not self.content and not self.image and not self.file:
            raise ValidationError(
                _("A message must contain text, an image, or a file.")
            )

    def save(self, *args, **kwargs):
        # Auto-detect message type
        if self.image:
            self.message_type = self.MessageType.IMAGE
        elif self.file:
            self.message_type = self.MessageType.FILE
        elif self.content:
            self.message_type = self.MessageType.TEXT

        # Extract file metadata
        if self.file and not self.file_name:
            self.file_name = self.file.name.split("/")[-1]
        if self.file and not self.file_size:
            self.file_size = self.file.size

        super().save(*args, **kwargs)


# ════════════════════════════════════════════════════════════
#  DIRECT CHAT (1-to-1 like WhatsApp private chat)
# ════════════════════════════════════════════════════════════

class DirectChat(models.Model):
    identifier = models.UUIDField(default=uuid.uuid4, editable=False)
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sent_messages",
        verbose_name=_("Sender"),
    )
    receiver = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="received_messages",
        verbose_name=_("Receiver"),
    )
    is_active = models.BooleanField(default=True, verbose_name=_("Active"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ["sender", "receiver"]
        ordering = ["updated_at"]
        verbose_name = _("Direct Chat")
        verbose_name_plural = _("Direct Chats")
        indexes = [
            models.Index(fields=["sender", "is_active"]),
            models.Index(fields=["receiver", "is_active"]),
            models.Index(fields=["updated_at"]),
        ]

    def __str__(self):
        return f"DM: {self.sender.email} & {self.receiver.email}"

    def save(self, *args, **kwargs):
        if self.sender.id and self.receiver.id and self.sender.id > self.receiver.id:
            self.sender, self.receiver = self.receiver, self.sender
        super().save(*args, **kwargs)

    def get_other_user(self, current_user):
        """Return the other participant."""
        return self.receiver if current_user == self.sender else self.sender

    @property
    def last_message(self):
        return self.messages.filter(is_deleted=False).first()

    @property
    def display_name(self, for_user=None):
        """Return the other person's name"""
        other = self.get_other_user(for_user) if for_user else self.user_2
        return other.display_name if hasattr(other, "display_name") else other.email


class DirectMessage(BaseMessage):
    chat = models.ForeignKey(
        DirectChat,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name=_("Chat"),
    )

    class Meta(BaseMessage.Meta):
        verbose_name = _("Direct Message")
        verbose_name_plural = _("Direct Messages")
        indexes = [
            models.Index(fields=["chat", "created_at"]),
            models.Index(fields=["sender", "created_at"]),
        ]


class DirectMessageRead(models.Model):
    """Tracks the last message each user has read in a direct chat."""

    chat = models.ForeignKey(
        DirectChat,
        on_delete=models.CASCADE,
        related_name="read_statuses",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="direct_read_statuses",
    )
    last_read_message = models.ForeignKey(
        DirectMessage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ["chat", "user"]
        verbose_name = _("Direct Read Status")
        verbose_name_plural = _("Direct Read Statuses")

    def __str__(self):
        return f"{self.user.email} read up to {self.last_read_message}"


# ════════════════════════════════════════════════════════════
#  GROUP CHAT (WhatsApp-style groups with members)
# ════════════════════════════════════════════════════════════

class GroupChat(models.Model):
    identifier = models.UUIDField(default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name=_("Group Name"))
    description = models.TextField(blank=True, verbose_name=_("Description"))
    avatar = models.ImageField(
        upload_to="group_avatars/%Y/%m/",
        blank=True,
        null=True,
        verbose_name=_("Group Avatar"),
    )
    creator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="group_creator",
        verbose_name=_("Creator"),
    )

    is_active = models.BooleanField(default=True, verbose_name=_("Active"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = _("Group Chat")
        verbose_name_plural = _("Group Chats")

    def __str__(self):
        return self.name

    @property
    def member_count(self):
        return self.members.filter(is_active=True).count()

    @property
    def last_message(self):
        return self.messages.filter(is_deleted=False).first()


class GroupMember(models.Model):
    class Role(models.TextChoices):
        ADMIN = "admin", _("Admin")
        MEMBER = "member", _("Member")

    group = models.ForeignKey(
        GroupChat,
        on_delete=models.CASCADE,
        related_name="members",
        verbose_name=_("Group"),
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="group_memberships",
        verbose_name=_("User"),
    )
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.MEMBER,
        verbose_name=_("Role"),
    )
    
    is_active = models.BooleanField(default=True, verbose_name=_("Active"))
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Joined At"))
    last_read_at = models.DateTimeField(null=True, blank=True, verbose_name=_("Last Read At"))

    class Meta:
        unique_together = ["group", "user"]
        ordering = ["joined_at"]
        verbose_name = _("Group Member")
        verbose_name_plural = _("Group Members")

    def __str__(self):
        return f"{self.user.email} in {self.group.name}"


class GroupMessage(BaseMessage):
    group = models.ForeignKey(
        GroupChat,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name=_("Group"),
    )
    read_count = models.PositiveIntegerField(default=0, verbose_name=_("Read Count"))

    class Meta(BaseMessage.Meta):
        verbose_name = _("Group Message")
        verbose_name_plural = _("Group Messages")
        indexes = [
            models.Index(fields=["group", "created_at"]),
            models.Index(fields=["sender", "created_at"]),
        ]


class GroupMessageRead(models.Model):
    """Tracks which users have read which group messages."""

    message = models.ForeignKey(
        GroupMessage,
        on_delete=models.CASCADE,
        related_name="read_by",
        verbose_name=_("Message"),
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="group_read_receipts",
        verbose_name=_("User"),
    )
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["message", "user"]
        verbose_name = _("Group Read Receipt")
        verbose_name_plural = _("Group Read Receipts")

    def __str__(self):
        return f"{self.user.email} read msg in {self.message.group.name}"
