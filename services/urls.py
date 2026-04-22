from django.urls import path
from .views import CategoryListView, WorkerListView, WorkerDetailView, WorkerCreateUpdateView, ServiceSearchView, ReviewCreateView, ReviewListView

urlpatterns = [
    path('categories/', CategoryListView.as_view(), name='category-list'),
    path('workers/', WorkerListView.as_view(), name='worker-list'),
    path('workers/<int:pk>/', WorkerDetailView.as_view(), name='worker-detail'),
    path('workers/setup/', WorkerCreateUpdateView.as_view(), name='worker-setup'),
    path('search/', ServiceSearchView.as_view(), name='service-search'),
    path('reviews/submit/', ReviewCreateView.as_view(), name='review-submit'),
    path('reviews/worker/<int:worker_id>/', ReviewListView.as_view(), name='worker-reviews'),
]
