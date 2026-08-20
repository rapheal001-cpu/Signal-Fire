# accounts/views.py
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .serializers import (
    SignupSerializer,
    VerifyEmailSerializer,
    ResendVerificationSerializer,
    LoginSerializer,
    RequestPasswordResetSerializer,
    ConfirmPasswordResetSerializer,
    UserSerializer,
    UserProfileSerializer,
    NotificationSerializer,
)
from .models import User, Notification


class SignupView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = SignupSerializer
    permission_classes = [AllowAny]

signup_view = SignupView.as_view()


class VerifyEmailView(generics.CreateAPIView):
    serializer_class = VerifyEmailSerializer
    permission_classes = [AllowAny]

verify_email_view = VerifyEmailView.as_view()


class ResendVerificationView(generics.CreateAPIView):
    serializer_class = ResendVerificationSerializer
    permission_classes = [AllowAny]

resend_verification_view = ResendVerificationView.as_view()


class LoginView(generics.CreateAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

login_view = LoginView.as_view()


class RequestPasswordResetView(generics.CreateAPIView):
    serializer_class = RequestPasswordResetSerializer
    permission_classes = [AllowAny]

request_password_reset_view = RequestPasswordResetView.as_view()


class ConfirmPasswordResetView(generics.CreateAPIView):
    serializer_class = ConfirmPasswordResetSerializer
    permission_classes = [AllowAny]

confirm_password_reset_view = ConfirmPasswordResetView.as_view()


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ["PUT", "PATCH"]:
            return UserProfileSerializer
        return UserSerializer


class NotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)
