from django.urls import path
from . import views

urlpatterns = [
    # Direct Chats
    path("direct/", views.DirectChatListView.as_view(), name="direct-list"),
    path("direct/create/", views.DirectChatCreateView.as_view(), name="direct-create"),
    path(
        "direct/<uuid:chat_id>/messages/",
        views.DirectMessageListView.as_view(),
        name="direct-messages",
    ),
    path(
        "direct/<uuid:chat_id>/messages/send/",
        views.DirectMessageCreateView.as_view(),
        name="direct-message-create",
    ),
    # Group Chats
    path("group/", views.GroupChatListView.as_view(), name="group-list"),
    path("group/create/", views.GroupChatCreateView.as_view(), name="group-create"),
    path(
        "group/<uuid:identifier>/",
        views.GroupChatDetailView.as_view(),
        name="group-detail",
    ),
    path(
        "group/<uuid:group_id>/messages/",
        views.GroupMessageListView.as_view(),
        name="group-messages",
    ),
    path(
        "group/<uuid:group_id>/messages/send/",
        views.GroupMessageCreateView.as_view(),
        name="group-message-create",
    ),
    # Group Members
    path(
        "group/<uuid:group_id>/members/add/",
        views.AddGroupMemberView.as_view(),
        name="group-member-add",
    ),
    path(
        "group/<uuid:group_id>/members/remove/<str:email>/",
        views.RemoveGroupMemberView.as_view(),
        name="group-member-remove",
    ),
    path(
        "group/<uuid:group_id>/members/role/<str:email>/",
        views.UpdateGroupMemberRoleView.as_view(),
        name="group-member-role",
    ),
]
