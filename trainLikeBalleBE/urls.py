from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from workers.views import ProviderOnboardingView, ProviderOnboardingCompleteView, RoleSwitchView

schema_view = get_schema_view(
    openapi.Info(
        title="TrainLikeBalle API",
        default_version='v1',
        description="API documentation for TrainLikeBalle backend",
        contact=openapi.Contact(email="contact@trainlikeballe.com"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/provider/onboarding/', ProviderOnboardingView.as_view(), name='provider_onboarding'),
    path('api/provider/onboarding/complete/', ProviderOnboardingCompleteView.as_view(), name='provider_onboarding_complete'),
    path('api/auth/role-switch/', RoleSwitchView.as_view(), name='role_switch'),
    path('api/auth/', include('accounts.urls')),
    path('api/services/', include('services.urls')),
    path('api/bookings/', include('bookings.urls')),
    path('api/chat/', include('chat.urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/payments/', include('payments.urls')),
    path('api/workers/', include('workers.urls')),
    path('workers/', include('workers.urls')),
    path('swagger<format>/', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
