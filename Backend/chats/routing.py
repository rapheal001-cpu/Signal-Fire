from django.urls import re_path
from .consumers import DirectChatConsumer, GroupChatConsumer


websocket_urlpatterns = [
    re_path(
        r"ws/direct/(?P<chat_id>[0-9a-f-]+)/$", DirectChatConsumer.as_asgi()
    ),
    re_path(
        r"ws/group/(?P<group_id>[0-9a-f-]+)/$", GroupChatConsumer.as_asgi()
    ),
]
