from django.urls import path
from .views import BookingCreateView, MyOrdersListView, BookingDetailView

urlpatterns = [
    path('create/', BookingCreateView.as_view(), name='booking-create'),
    path('my-orders/', MyOrdersListView.as_view(), name='my-orders'),
    path('<int:pk>/', BookingDetailView.as_view(), name='booking-detail'),
]
