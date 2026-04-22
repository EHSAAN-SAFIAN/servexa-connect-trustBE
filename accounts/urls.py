from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'addresses', views.AddressViewSet, basename='address')

urlpatterns = [
    # Auth
    path('register/',          views.RegisterView.as_view(),        name='register'),
    path('login/',             views.LoginView.as_view(),           name='login'),
    path('logout/',            views.LogoutView.as_view(),          name='logout'),
    path('token/refresh/',     TokenRefreshView.as_view(),          name='token-refresh'),

    # Forgot / Reset password (OTP-based)
    path('forgot-password/',   views.ForgotPasswordView.as_view(),  name='forgot-password'),
    path('verify-otp/',        views.VerifyOTPView.as_view(),       name='verify-otp'),
    path('reset-password/',    views.ResetPasswordView.as_view(),   name='reset-password'),

    # Profile
    path('profile/',           views.ProfileView.as_view(),         name='profile'),
    path('change-password/',   views.ChangePasswordView.as_view(),  name='change-password'),
    path('search/',            views.UserSearchView.as_view(),      name='user-search'),

    # Addresses
    path('', include(router.urls)),

    # Favorites
    path('favorites/toggle/', views.FavoriteToggleView.as_view(), name='favorite-toggle'),
    path('favorites/', views.FavoriteListView.as_view(), name='favorite-list'),
]
