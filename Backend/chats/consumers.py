import json
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import TokenError

from accounts.models import User
from .models import (
    DirectChat,
    DirectMessage,
    DirectMessageRead,
    GroupChat,
    GroupMember,
    GroupMessage,
    GroupMessageRead,
)


class JWTAuthMixin:
    async def get_user_from_token(self, token):
        try:
            validated = AccessToken(token)
            user = await database_sync_to_async(User.objects.get)(
                id=validated["user_id"]
            )
            return user
        except (TokenError, User.DoesNotExist):
            return AnonymousUser()


# ════════════════════════════════════════════════════════════
#  DIRECT CHAT CONSUMER
# ════════════════════════════════════════════════════════════
class DirectChatConsumer(JWTAuthMixin, AsyncWebsocketConsumer):
    async def connect(self):
        self.chat_id = self.scope["url_route"]["kwargs"]["chat_id"]
        self.token = self.scope["query_string"].decode().split("token=")[-1]
        self.user = await self.get_user_from_token(self.token)

        if self.user.is_anonymous:
            await self.close(code=4001)
            return

        # Verify user is either sender OR receiver in this chat
        self.chat = await self.get_direct_chat(self.chat_id, self.user)
        if not self.chat:
            await self.close(code=4003)
            return

        self.room_group_name = f"direct_{self.chat_id}"
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        # Mark all messages as read when opening chat
        await self.mark_direct_messages_read()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        msg_type = data.get("type", "message")

        if msg_type == "message":
            await self.handle_message(data)
        elif msg_type == "typing":
            await self.handle_typing(data)
        elif msg_type == "read":
            await self.handle_read_receipt(data)

    async def handle_message(self, data):
        content = data.get("content", "").strip()
        reply_to_id = data.get("reply_to")

        message = await self.create_direct_message(
            chat=self.chat,
            sender=self.user,
            content=content,
            reply_to_id=reply_to_id,
        )

        # Get the other person (receiver) for the payload
        receiver = await self.get_other_user(self.chat, self.user)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "message": {
                    "id": str(message.identifier),
                    "sender": {
                        "email": self.user.email,
                        "display_name": self.user.display_name,
                    },
                    "receiver": {
                        "email": receiver.email,
                        "display_name": receiver.display_name,
                    },
                    "content": message.content,
                    "message_type": message.message_type,
                    "image": message.image.url if message.image else None,
                    "file": message.file.url if message.file else None,
                    "file_name": message.file_name,
                    "file_size": message.file_size,
                    "reply_to": (
                        str(message.reply_to.identifier) if message.reply_to else None
                    ),
                    "created_at": message.created_at.isoformat(),
                },
            },
        )

    async def handle_typing(self, data):
        is_typing = data.get("is_typing", False)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "typing_indicator",
                "user": {
                    "email": self.user.email,
                    "display_name": self.user.display_name,
                },
                "is_typing": is_typing,
            },
        )

    async def handle_read_receipt(self, data):
        message_id = data.get("message_id")
        await self.mark_direct_message_read(message_id)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "read_receipt",
                "user": {"email": self.user.email},
                "message_id": message_id,
            },
        )

    # ─── Group Handlers ────────────────────────────────────
    async def chat_message(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "message",
                    "data": event["message"],
                }
            )
        )

    async def typing_indicator(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "typing",
                    "data": event["data"],
                }
            )
        )

    async def read_receipt(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "read",
                    "data": event["data"],
                }
            )
        )

    # ─── Database Helpers ──────────────────────────────────
    @database_sync_to_async
    def get_direct_chat(self, chat_id, user):
        """Check if user is sender OR receiver."""
        try:
            chat = DirectChat.objects.get(identifier=chat_id, is_active=True)
            if user == chat.sender or user == chat.receiver:
                return chat
        except DirectChat.DoesNotExist:
            pass
        return None

    @database_sync_to_async
    def get_other_user(self, chat, current_user):
        """Return the receiver if current user is sender, and vice versa."""
        return chat.receiver if current_user == chat.sender else chat.sender

    @database_sync_to_async
    def create_direct_message(self, chat, sender, content, reply_to_id=None):
        reply_to = None
        if reply_to_id:
            try:
                reply_to = DirectMessage.objects.get(identifier=reply_to_id, chat=chat)
            except DirectMessage.DoesNotExist:
                pass

        return DirectMessage.objects.create(
            chat=chat,
            sender=sender,
            content=content,
            reply_to=reply_to,
        )

    @database_sync_to_async
    def mark_direct_messages_read(self):
        last_msg = (
            DirectMessage.objects.filter(chat=self.chat).order_by("-created_at").first()
        )
        if last_msg:
            DirectMessageRead.objects.update_or_create(
                chat=self.chat,
                user=self.user,
                defaults={"last_read_message": last_msg},
            )

    @database_sync_to_async
    def mark_direct_message_read(self, message_id):
        try:
            msg = DirectMessage.objects.get(identifier=message_id, chat=self.chat)
            DirectMessageRead.objects.update_or_create(
                chat=self.chat,
                user=self.user,
                defaults={"last_read_message": msg},
            )
        except DirectMessage.DoesNotExist:
            pass


# ════════════════════════════════════════════════════════════
#  GROUP CHAT CONSUMER
# ════════════════════════════════════════════════════════════
class GroupChatConsumer(JWTAuthMixin, AsyncWebsocketConsumer):
    async def connect(self):
        self.group_id = self.scope["url_route"]["kwargs"]["group_id"]
        self.token = self.scope["query_string"].decode().split("token=")[-1]
        self.user = await self.get_user_from_token(self.token)

        if self.user.is_anonymous:
            await self.close(code=4001)
            return

        # Verify user is an active member of this group
        self.group = await self.get_group_chat(self.group_id, self.user)
        if not self.group:
            await self.close(code=4003)
            return

        self.room_group_name = f"group_{self.group_id}"
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        await self.update_group_last_read()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        msg_type = data.get("type", "message")

        if msg_type == "message":
            await self.handle_message(data)
        elif msg_type == "typing":
            await self.handle_typing(data)
        elif msg_type == "read":
            await self.handle_read_receipt(data)

    async def handle_message(self, data):
        content = data.get("content", "").strip()
        reply_to_id = data.get("reply_to")

        message = await self.create_group_message(
            group=self.group,
            sender=self.user,
            content=content,
            reply_to_id=reply_to_id,
        )

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "group_message",
                "message": {
                    "id": str(message.identifier),
                    "sender": {
                        "email": self.user.email,
                        "display_name": self.user.display_name,
                    },
                    "content": message.content,
                    "message_type": message.message_type,
                    "image": message.image.url if message.image else None,
                    "file": message.file.url if message.file else None,
                    "file_name": message.file_name,
                    "file_size": message.file_size,
                    "reply_to": (
                        str(message.reply_to.identifier) if message.reply_to else None
                    ),
                    "created_at": message.created_at.isoformat(),
                },
            },
        )

    async def handle_typing(self, data):
        is_typing = data.get("is_typing", False)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "typing_indicator",
                "user": {
                    "email": self.user.email,
                    "display_name": self.user.display_name,
                },
                "is_typing": is_typing,
            },
        )

    async def handle_read_receipt(self, data):
        message_id = data.get("message_id")
        read_count = await self.mark_group_message_read(message_id)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "read_receipt",
                "user": {"email": self.user.email},
                "message_id": message_id,
                "read_count": read_count,
            },
        )

    # ─── Group Handlers ────────────────────────────────────
    async def group_message(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "message",
                    "data": event["message"],
                }
            )
        )

    async def typing_indicator(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "typing",
                    "data": event["data"],
                }
            )
        )

    async def read_receipt(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "read",
                    "data": event["data"],
                }
            )
        )

    # ─── Database Helpers ──────────────────────────────────
    @database_sync_to_async
    def get_group_chat(self, group_id, user):
        try:
            group = GroupChat.objects.get(identifier=group_id, is_active=True)
            is_member = GroupMember.objects.filter(
                group=group, user=user, is_active=True
            ).exists()
            return group if is_member else None
        except GroupChat.DoesNotExist:
            return None

    @database_sync_to_async
    def create_group_message(self, group, sender, content, reply_to_id=None):
        reply_to = None
        if reply_to_id:
            try:
                reply_to = GroupMessage.objects.get(identifier=reply_to_id, group=group)
            except GroupMessage.DoesNotExist:
                pass

        return GroupMessage.objects.create(
            group=group,
            sender=sender,
            content=content,
            reply_to=reply_to,
        )

    @database_sync_to_async
    def update_group_last_read(self):
        GroupMember.objects.filter(group=self.group, user=self.user).update(
            last_read_at=timezone.now()
        )

    @database_sync_to_async
    def mark_group_message_read(self, message_id):
        try:
            msg = GroupMessage.objects.get(identifier=message_id, group=self.group)
            obj, created = GroupMessageRead.objects.get_or_create(
                message=msg, user=self.user
            )
            if created:
                msg.read_count += 1
                msg.save(update_fields=["read_count"])
            return msg.read_count
        except GroupMessage.DoesNotExist:
            return 0
