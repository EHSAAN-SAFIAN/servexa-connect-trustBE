import random
import string
from datetime import timedelta

from django.contrib.auth import get_user_model, authenticate
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone

from rest_framework import status, generics, permissions, filters
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi


from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    ForgotPasswordSerializer,
    VerifyOTPSerializer,
    ResetPasswordSerializer,
    ProfileSerializer,
    ChangePasswordSerializer,
    AddressSerializer,
    FavoriteSerializer,
)
from .models import Address, Favorite
from rest_framework import viewsets

class AddressViewSet(viewsets.ModelViewSet):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Address.objects.none()
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class FavoriteToggleView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Authentication'])
    def post(self, request):
        worker_id = request.data.get('worker_id')
        if not worker_id:
            return Response({'detail': 'worker_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        favorite, created = Favorite.objects.get_or_create(user=request.user, worker_id=worker_id)
        if not created:
            favorite.delete()
            return Response({'message': 'Removed from favorites.'}, status=status.HTTP_200_OK)
        
        return Response({'message': 'Added to favorites.'}, status=status.HTTP_201_CREATED)

class FavoriteListView(generics.ListAPIView):
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=['Authentication'])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Favorite.objects.none()
        return Favorite.objects.filter(user=self.request.user)

User = get_user_model()

OTP_VALIDITY_MINUTES = 10


def _generate_otp(length=6):
    return ''.join(random.choices(string.digits, k=length))


def _get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access':  str(refresh.access_token),
    }


# ── Register ──────────────────────────────────────────────────────────────────
class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer

    @swagger_auto_schema(tags=['Authentication'], request_body=RegisterSerializer)
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = _get_tokens_for_user(user)
        return Response(
            {
                'message': 'Account created successfully.',
                'user': ProfileSerializer(user).data,
                **tokens,
            },
            status=status.HTTP_201_CREATED,
        )


# ── Login ─────────────────────────────────────────────────────────────────────
class LoginView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    serializer_class = LoginSerializer

    @swagger_auto_schema(tags=['Authentication'], request_body=LoginSerializer)
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email    = serializer.validated_data['email']
        password = serializer.validated_data['password']
        user     = authenticate(request, username=email, password=password)

        if user is None:
            return Response(
                {'detail': 'Invalid email or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {'detail': 'Account is disabled.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        tokens = _get_tokens_for_user(user)
        return Response(
            {
                'message': 'Login successful.',
                'user': ProfileSerializer(user).data,
                **tokens,
            },
            status=status.HTTP_200_OK,
        )


# ── Logout ────────────────────────────────────────────────────────────────────
class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    @swagger_auto_schema(tags=['Authentication'], request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['refresh'],
        properties={
            'refresh': openapi.Schema(type=openapi.TYPE_STRING, description='The refresh token to blacklist')
        }
    ))
    def post(self, request):
        """Blacklist the refresh token to invalidate the session."""
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {'detail': 'Refresh token is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            return Response(
                {'detail': 'Invalid or expired token.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)


# ── Forgot Password ───────────────────────────────────────────────────────────
class ForgotPasswordView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    serializer_class = ForgotPasswordSerializer

    @swagger_auto_schema(tags=['Authentication'], request_body=ForgotPasswordSerializer)
    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {'detail': 'Email not found'},
                status=status.HTTP_404_NOT_FOUND,
            )

        otp = _generate_otp()
        user.reset_otp         = otp
        user.reset_otp_created = timezone.now()
        user.save(update_fields=['reset_otp', 'reset_otp_created'])

        send_mail(
            subject='Password Reset OTP – TrainLikeBalle',
            message=(
                f'Your OTP for password reset is: {otp}\n'
                f'It is valid for {OTP_VALIDITY_MINUTES} minutes.'
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
        )

        return Response(
            {'message': 'If that email is registered, an OTP has been sent.'},
            status=status.HTTP_200_OK,
        )


# ── Verify OTP ────────────────────────────────────────────────────────────────
class VerifyOTPView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    serializer_class = VerifyOTPSerializer

    @swagger_auto_schema(tags=['Authentication'], request_body=VerifyOTPSerializer)
    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        otp   = serializer.validated_data['otp']

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'detail': 'Invalid credentials.'}, status=status.HTTP_400_BAD_REQUEST)

        if user.reset_otp != otp:
            return Response({'detail': 'Invalid OTP.'}, status=status.HTTP_400_BAD_REQUEST)

        expiry = user.reset_otp_created + timedelta(minutes=OTP_VALIDITY_MINUTES)
        if timezone.now() > expiry:
            return Response({'detail': 'OTP has expired.'}, status=status.HTTP_400_BAD_REQUEST)

        return Response({'message': 'OTP verified successfully.'}, status=status.HTTP_200_OK)


# ── Reset Password ────────────────────────────────────────────────────────────
class ResetPasswordView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    serializer_class = ResetPasswordSerializer

    @swagger_auto_schema(tags=['Authentication'], request_body=ResetPasswordSerializer)
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        otp   = serializer.validated_data['otp']

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'detail': 'Invalid credentials.'}, status=status.HTTP_400_BAD_REQUEST)

        if user.reset_otp != otp:
            return Response({'detail': 'Invalid OTP.'}, status=status.HTTP_400_BAD_REQUEST)

        expiry = user.reset_otp_created + timedelta(minutes=OTP_VALIDITY_MINUTES)
        if timezone.now() > expiry:
            return Response({'detail': 'OTP has expired.'}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(serializer.validated_data['password'])
        user.reset_otp         = ''
        user.reset_otp_created = None
        user.save(update_fields=['password', 'reset_otp', 'reset_otp_created'])

        return Response({'message': 'Password reset successfully.'}, status=status.HTTP_200_OK)


# ── Profile ───────────────────────────────────────────────────────────────────
class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer

    @swagger_auto_schema(tags=['Authentication'])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Authentication'])
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Authentication'])
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    def get_object(self):
        return self.request.user


# ── Change Password ───────────────────────────────────────────────────────────
class ChangePasswordView(APIView):
    serializer_class = ChangePasswordSerializer

    @swagger_auto_schema(tags=['Authentication'], request_body=ChangePasswordSerializer)
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response(
                {'detail': 'Old password is incorrect.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])

        return Response({'message': 'Password changed successfully.'}, status=status.HTTP_200_OK)

class UserSearchView(generics.ListAPIView):
    """
    Search users by name or email.
    """
    queryset = User.objects.all()
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated] # Only logged-in users can search other users
    filter_backends = [filters.SearchFilter]
    @swagger_auto_schema(tags=['Authentication'])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

