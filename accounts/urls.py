from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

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
]
