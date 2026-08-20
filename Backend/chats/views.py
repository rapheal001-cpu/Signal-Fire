from django.shortcuts import get_object_or_404
from django.db.models import Q
from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from .models import DirectChat, DirectMessage, GroupChat, GroupMember, GroupMessage
from .serializers import (
    DirectChatListSerializer,
    DirectChatCreateSerializer,
    DirectMessageSerializer,
    DirectMessageCreateSerializer,
    GroupChatListSerializer,
    GroupChatDetailSerializer,
    GroupChatCreateSerializer,
    GroupMessageSerializer,
    GroupMessageCreateSerializer,
    AddGroupMemberSerializer,
    GroupMemberSerializer,
)


class StandardPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 100


# ════════════════════════════════════════════════════════════
#  DIRECT CHAT VIEWS
# ════════════════════════════════════════════════════════════


class DirectChatListView(generics.ListAPIView):
    """List all direct chats for the current user."""

    serializer_class = DirectChatListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return DirectChat.objects.filter(
            Q(sender=user) | Q(receiver=user), is_active=True
        ).order_by("-updated_at")


class DirectChatCreateView(generics.CreateAPIView):
    """Start a new direct chat with someone."""

    serializer_class = DirectChatCreateSerializer
    permission_classes = [permissions.IsAuthenticated]


class DirectMessageListView(generics.ListAPIView):
    """Get paginated message history for a direct chat."""

    serializer_class = DirectMessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardPagination

    def get_queryset(self):
        chat = get_object_or_404(
            DirectChat,
            identifier=self.kwargs["chat_id"],
            is_active=True,
        )
        # Verify user is participant
        if self.request.user not in [chat.sender, chat.receiver]:
            return DirectMessage.objects.none()
        return chat.messages.filter(is_deleted=False).order_by("-created_at")


class DirectMessageCreateView(generics.CreateAPIView):
    """Send a message via REST (use WebSocket for real-time)."""

    serializer_class = DirectMessageCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        chat = get_object_or_404(
            DirectChat,
            identifier=self.kwargs["chat_id"],
            is_active=True,
        )
        if self.request.user not in [chat.sender, chat.receiver]:
            raise permissions.PermissionDenied(
                "You are not a participant in this chat."
            )
        serializer.save(chat=chat, sender=self.request.user)


# ════════════════════════════════════════════════════════════
#  GROUP CHAT VIEWS
# ════════════════════════════════════════════════════════════


class GroupChatListView(generics.ListAPIView):
    """List all groups the user is a member of."""

    serializer_class = GroupChatListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GroupChat.objects.filter(
            members__user=self.request.user, members__is_active=True, is_active=True
        ).order_by("-updated_at")


class GroupChatCreateView(generics.CreateAPIView):
    """Create a new group chat."""

    serializer_class = GroupChatCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save()


class GroupChatDetailView(generics.RetrieveAPIView):
    """Get group details and member list."""

    serializer_class = GroupChatDetailSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "identifier"

    def get_queryset(self):
        return GroupChat.objects.filter(
            members__user=self.request.user, members__is_active=True, is_active=True
        )


class GroupMessageListView(generics.ListAPIView):
    """Get paginated message history for a group."""

    serializer_class = GroupMessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardPagination

    def get_queryset(self):
        group = get_object_or_404(
            GroupChat,
            identifier=self.kwargs["group_id"],
            is_active=True,
        )
        is_member = GroupMember.objects.filter(
            group=group, user=self.request.user, is_active=True
        ).exists()
        if not is_member:
            return GroupMessage.objects.none()
        return group.messages.filter(is_deleted=False).order_by("-created_at")


class GroupMessageCreateView(generics.CreateAPIView):
    """Send a group message via REST."""

    serializer_class = GroupMessageCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        group = get_object_or_404(
            GroupChat,
            identifier=self.kwargs["group_id"],
            is_active=True,
        )
        is_member = GroupMember.objects.filter(
            group=group, user=self.request.user, is_active=True
        ).exists()
        if not is_member:
            raise permissions.PermissionDenied("You are not a member of this group.")
        serializer.save(group=group, sender=self.request.user)


class AddGroupMemberView(generics.CreateAPIView):
    """Add a member to a group (admin only)."""

    serializer_class = AddGroupMemberSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        group = get_object_or_404(
            GroupChat, identifier=self.kwargs["group_id"], is_active=True
        )
        # Check admin
        is_admin = GroupMember.objects.filter(
            group=group,
            user=self.request.user,
            role=GroupMember.Role.ADMIN,
            is_active=True,
        ).exists()
        if not is_admin:
            raise permissions.PermissionDenied("Only admins can add members.")
        serializer.save(group=group)


class RemoveGroupMemberView(generics.DestroyAPIView):
    """Remove a member or leave group."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, *args, **kwargs):
        group = get_object_or_404(
            GroupChat, identifier=kwargs["group_id"], is_active=True
        )
        target_email = kwargs.get("email")

        # If removing self = leave group
        if target_email == request.user.email:
            membership = get_object_or_404(
                GroupMember, group=group, user=request.user, is_active=True
            )
            membership.is_active = False
            membership.save()
            return Response({"detail": "You left the group."})

        # Otherwise must be admin
        is_admin = GroupMember.objects.filter(
            group=group, user=request.user, role=GroupMember.Role.ADMIN, is_active=True
        ).exists()
        if not is_admin:
            raise permissions.PermissionDenied("Only admins can remove members.")

        try:
            target = GroupMember.objects.get(
                group=group, user__email=target_email, is_active=True
            )
            target.is_active = False
            target.save()
            return Response({"detail": f"{target_email} removed from group."})
        except GroupMember.DoesNotExist:
            return Response(
                {"error": "Member not found."}, status=status.HTTP_404_NOT_FOUND
            )


class UpdateGroupMemberRoleView(generics.UpdateAPIView):
    """Promote/demote member (admin only)."""

    serializer_class = GroupMemberSerializer
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, *args, **kwargs):
        group = get_object_or_404(
            GroupChat, identifier=kwargs["group_id"], is_active=True
        )
        is_admin = GroupMember.objects.filter(
            group=group, user=request.user, role=GroupMember.Role.ADMIN, is_active=True
        ).exists()
        if not is_admin:
            raise permissions.PermissionDenied("Only admins can change roles.")

        member = get_object_or_404(
            GroupMember, group=group, user__email=kwargs["email"], is_active=True
        )
        new_role = request.data.get("role")
        if new_role not in [GroupMember.Role.ADMIN, GroupMember.Role.MEMBER]:
            return Response(
                {"error": "Invalid role."}, status=status.HTTP_400_BAD_REQUEST
            )

        member.role = new_role
        member.save()
        return Response(GroupMemberSerializer(member).data)
