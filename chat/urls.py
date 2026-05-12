from django.urls import path
from .views import MessageListView, SendMessageView, ConversationListView, AblyAuthView, MarkAsReadView

urlpatterns = [
    path('auth/', AblyAuthView.as_view(), name='ably-auth'),
    path('conversations/', ConversationListView.as_view(), name='conversations'),
    path('conversations/<int:conversation_id>/messages/', MessageListView.as_view(), name='message-list'),
    path('conversations/<int:conversation_id>/send/', SendMessageView.as_view(), name='send-message'),
    path('conversations/<int:conversation_id>/read/', MarkAsReadView.as_view(), name='mark-as-read'),
]
