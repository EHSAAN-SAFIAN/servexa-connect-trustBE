from django.urls import path
from .views import MessageListView, SendMessageView, ConversationListView

urlpatterns = [
    path('conversations/', ConversationListView.as_view(), name='conversations'),
    path('conversations/<int:conversation_id>/messages/', MessageListView.as_view(), name='message-list'),
    path('conversations/<int:conversation_id>/send/', SendMessageView.as_view(), name='send-message'),
]
