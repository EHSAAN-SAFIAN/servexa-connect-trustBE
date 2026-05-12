from django.urls import path

from .views import (
    WorkerProfileView,
    WorkerAvailabilityView,
    WorkerAvatarUploadView,
    WorkerOrdersListView,
    WorkerOrderAcceptRejectView,
    WorkerOrderUpdateStageView,
    WorkerEarningsView,
    WorkerStatisticsView,
    WorkerPayoutsCreateView,
    WorkerVerificationCreateView,
    WorkerReviewsListView,
    WorkerChatSendView,
)


urlpatterns = [
    # 1. Professional Profile Management
    path("profile/", WorkerProfileView.as_view(), name="worker-profile"),
    path("availability/", WorkerAvailabilityView.as_view(), name="worker-availability"),
    path("avatar/", WorkerAvatarUploadView.as_view(), name="worker-avatar"),
    # 2. Order & Job Lifecycle
    path("orders/", WorkerOrdersListView.as_view(), name="worker-orders"),
    path("orders/<int:id>/accept-reject/", WorkerOrderAcceptRejectView.as_view(), name="worker-order-accept-reject"),
    path("orders/<int:id>/update-stage/", WorkerOrderUpdateStageView.as_view(), name="worker-order-update-stage"),
    # 3. Financials
    path("earnings/", WorkerEarningsView.as_view(), name="worker-earnings"),
    path("statistics/", WorkerStatisticsView.as_view(), name="worker-statistics"),
    path("payouts/", WorkerPayoutsCreateView.as_view(), name="worker-payouts"),
    # 4. Trust & Verification
    path("verification/", WorkerVerificationCreateView.as_view(), name="worker-verification"),
    path("reviews/", WorkerReviewsListView.as_view(), name="worker-reviews"),
    # 5. Real-time Communication
    path("chat/send/", WorkerChatSendView.as_view(), name="worker-chat-send"),
]

