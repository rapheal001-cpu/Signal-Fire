from django.db.models import Q
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from accounts.models import User
from .models import (
    DirectChat,
    DirectMessage,
    GroupChat,
    GroupMember,
    GroupMessage,
)


# ─── User Mini Serializer ──────────────────────────────────
class ChatUserSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["identifier", "email", "display_name", "username"]


# ════════════════════════════════════════════════════════════
#  DIRECT CHAT
# ════════════════════════════════════════════════════════════

class DirectChatListSerializer(serializers.ModelSerializer):
    other_user = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = DirectChat
        fields = [
            "identifier",
            "other_user",
            "last_message",
            "unread_count",
            "updated_at",
        ]

    @extend_schema_field(ChatUserSerializer)
    def get_other_user(self, obj):
        request_user = self.context["request"].user
        other = obj.receiver if request_user == obj.sender else obj.sender
        return ChatUserSerializer(other).data

    @extend_schema_field(dict)
    def get_last_message(self, obj):
        msg = obj.messages.filter(is_deleted=False).order_by("-created_at").first()
        if not msg:
            return None
        return {
            "content": msg.content[:50] if msg.content else f"[{msg.message_type}]",
            "message_type": msg.message_type,
            "sender_email": msg.sender.email,
            "created_at": msg.created_at,
        }

    @extend_schema_field(int)
    def get_unread_count(self, obj):
        request_user = self.context["request"].user
        last_read = obj.read_statuses.filter(user=request_user).first()
        if last_read and last_read.last_read_message:
            return (
                obj.messages.exclude(sender=request_user)
                .filter(
                    is_deleted=False,
                    created_at__gt=last_read.last_read_message.created_at,
                )
                .count()
            )
        return (
            obj.messages.exclude(sender=request_user).filter(is_deleted=False).count()
        )


class DirectChatCreateSerializer(serializers.ModelSerializer):
    receiver_email = serializers.EmailField(write_only=True)

    class Meta:
        model = DirectChat
        fields = ["identifier", "receiver_email", "created_at"]
        read_only_fields = ["identifier", "created_at"]

    def validate_receiver_email(self, value):
        request_user = self.context["request"].user
        try:
            self.receiver = User.objects.get(email=value.lower().strip())
        except User.DoesNotExist:
            raise serializers.ValidationError("No user found with this email.")

        if self.receiver == request_user:
            raise serializers.ValidationError("You cannot start a chat with yourself.")

        existing = DirectChat.objects.filter(
            Q(sender=request_user, receiver=self.receiver)
            | Q(sender=self.receiver, receiver=request_user)
        ).first()

        if existing:
            raise serializers.ValidationError(
                {"detail": "Chat already exists.", "chat_id": str(existing.identifier)}
            )

        return value

    def create(self, validated_data):
        return DirectChat.objects.create(
            sender=self.context["request"].user,
            receiver=self.receiver,
        )


class DirectMessageSerializer(serializers.ModelSerializer):
    sender = ChatUserSerializer(read_only=True)
    reply_to = serializers.SerializerMethodField()

    class Meta:
        model = DirectMessage
        fields = [
            "identifier",
            "sender",
            "content",
            "message_type",
            "image",
            "file",
            "file_name",
            "file_size",
            "reply_to",
            "is_edited",
            "is_deleted",
            "created_at",
        ]
        read_only_fields = [
            "identifier",
            "sender",
            "message_type",
            "is_edited",
            "created_at",
        ]

    @extend_schema_field(dict)
    def get_reply_to(self, obj):
        if obj.reply_to:
            return {
                "id": str(obj.reply_to.identifier),
                "sender": obj.reply_to.sender.email,
                "content": (
                    obj.reply_to.content[:30]
                    if obj.reply_to.content
                    else f"[{obj.reply_to.message_type}]"
                ),
            }
        return None


class DirectMessageCreateSerializer(serializers.ModelSerializer):
    reply_to_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = DirectMessage
        fields = ["content", "image", "file", "reply_to_id"]

    def validate(self, attrs):
        if (
            not attrs.get("content")
            and not attrs.get("image")
            and not attrs.get("file")
        ):
            raise serializers.ValidationError(
                "Message must contain text, image, or file."
            )
        return attrs

    def create(self, validated_data):
        reply_to_id = validated_data.pop("reply_to_id", None)
        reply_to = None

        if reply_to_id:
            try:
                reply_to = DirectMessage.objects.get(
                    identifier=reply_to_id, chat=self.context["chat"]
                )
            except DirectMessage.DoesNotExist:
                pass

        return DirectMessage.objects.create(
            chat=self.context["chat"],
            sender=self.context["request"].user,
            reply_to=reply_to,
            **validated_data,
        )


# ════════════════════════════════════════════════════════════
#  GROUP CHAT
# ════════════════════════════════════════════════════════════

class GroupMemberSerializer(serializers.ModelSerializer):
    user = ChatUserSerializer(read_only=True)

    class Meta:
        model = GroupMember
        fields = ["user", "role", "is_active", "joined_at"]


class GroupChatListSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(read_only=True)
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = GroupChat
        fields = [
            "identifier",
            "name",
            "avatar",
            "member_count",
            "last_message",
            "unread_count",
            "updated_at",
        ]

    @extend_schema_field(dict)
    def get_last_message(self, obj):
        msg = obj.messages.filter(is_deleted=False).order_by("-created_at").first()
        if not msg:
            return None
        return {
            "content": msg.content[:50] if msg.content else f"[{msg.message_type}]",
            "sender": msg.sender.email,
            "created_at": msg.created_at,
        }

    @extend_schema_field(int)
    def get_unread_count(self, obj):
        request_user = self.context["request"].user
        membership = obj.members.filter(user=request_user, is_active=True).first()
        if not membership or not membership.last_read_at:
            return obj.messages.filter(is_deleted=False).count()
        return obj.messages.filter(
            is_deleted=False, created_at__gt=membership.last_read_at
        ).count()


class GroupChatDetailSerializer(serializers.ModelSerializer):
    creator = ChatUserSerializer(read_only=True)
    members = serializers.SerializerMethodField()
    is_admin = serializers.SerializerMethodField()

    class Meta:
        model = GroupChat
        fields = [
            "identifier",
            "name",
            "description",
            "avatar",
            "creator",
            "members",
            "is_admin",
            "created_at",
            "updated_at",
        ]

    @extend_schema_field(GroupMemberSerializer(many=True))
    def get_members(self, obj):
        members = obj.members.filter(is_active=True)
        return GroupMemberSerializer(members, many=True).data

    @extend_schema_field(bool)
    def get_is_admin(self, obj):
        request_user = self.context["request"].user
        return obj.members.filter(
            user=request_user, role=GroupMember.Role.ADMIN, is_active=True
        ).exists()


class GroupChatCreateSerializer(serializers.ModelSerializer):
    member_emails = serializers.ListField(
        child=serializers.EmailField(),
        write_only=True,
        required=False,
    )

    class Meta:
        model = GroupChat
        fields = [
            "identifier",
            "name",
            "description",
            "avatar",
            "member_emails",
            "created_at",
        ]
        read_only_fields = ["identifier", "created_at"]

    def create(self, validated_data):
        member_emails = validated_data.pop("member_emails", [])
        request_user = self.context["request"].user

        group = GroupChat.objects.create(creator=request_user, **validated_data)

        GroupMember.objects.create(
            group=group, user=request_user, role=GroupMember.Role.ADMIN
        )

        for email in set(member_emails):
            email = email.lower().strip()
            if email == request_user.email:
                continue
            try:
                user = User.objects.get(email=email)
                GroupMember.objects.get_or_create(
                    group=group, user=user, defaults={"role": GroupMember.Role.MEMBER}
                )
            except User.DoesNotExist:
                pass

        return group


class GroupMessageSerializer(serializers.ModelSerializer):
    sender = ChatUserSerializer(read_only=True)
    reply_to = serializers.SerializerMethodField()
    read_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = GroupMessage
        fields = [
            "identifier",
            "sender",
            "content",
            "message_type",
            "image",
            "file",
            "file_name",
            "file_size",
            "reply_to",
            "read_count",
            "is_edited",
            "is_deleted",
            "created_at",
        ]

    @extend_schema_field(dict)
    def get_reply_to(self, obj):
        if obj.reply_to:
            return {
                "id": str(obj.reply_to.identifier),
                "sender": obj.reply_to.sender.email,
                "content": (
                    obj.reply_to.content[:30]
                    if obj.reply_to.content
                    else f"[{obj.reply_to.message_type}]"
                ),
            }
        return None


class GroupMessageCreateSerializer(serializers.ModelSerializer):
    reply_to_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = GroupMessage
        fields = ["content", "image", "file", "reply_to_id"]

    def validate(self, attrs):
        if (
            not attrs.get("content")
            and not attrs.get("image")
            and not attrs.get("file")
        ):
            raise serializers.ValidationError(
                "Message must contain text, image, or file."
            )
        return attrs

    def create(self, validated_data):
        reply_to_id = validated_data.pop("reply_to_id", None)
        reply_to = None

        if reply_to_id:
            try:
                reply_to = GroupMessage.objects.get(
                    identifier=reply_to_id, group=self.context["group"]
                )
            except GroupMessage.DoesNotExist:
                pass

        return GroupMessage.objects.create(
            group=self.context["group"],
            sender=self.context["request"].user,
            reply_to=reply_to,
            **validated_data,
        )


class AddGroupMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        try:
            self.user = User.objects.get(email=value.lower().strip())
        except User.DoesNotExist:
            raise serializers.ValidationError("User not found.")
        return value

    def create(self, validated_data):
        group = self.context["group"]
        member, created = GroupMember.objects.get_or_create(
            group=group, user=self.user, defaults={"role": GroupMember.Role.MEMBER}
        )
        if not created:
            member.is_active = True
            member.save()
        return member