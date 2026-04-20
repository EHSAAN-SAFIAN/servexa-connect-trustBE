from django.urls import path
from .views import CategoryListView, WorkerListView, WorkerDetailView, WorkerCreateUpdateView

urlpatterns = [
    path('categories/', CategoryListView.as_view(), name='category-list'),
    path('workers/', WorkerListView.as_view(), name='worker-list'),
    path('workers/<int:pk>/', WorkerDetailView.as_view(), name='worker-detail'),
    path('workers/setup/', WorkerCreateUpdateView.as_view(), name='worker-setup'),
]
