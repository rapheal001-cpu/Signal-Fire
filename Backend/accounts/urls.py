# accounts/urls.py
from django.urls import path
from .views import (
    signup_view,
    verify_email_view,
    resend_verification_view,
    login_view,
    request_password_reset_view,
    confirm_password_reset_view,
    ProfileView,
    NotificationListView,
)


urlpatterns = [
    path("auth/signup/", signup_view, name="signup"),
    path("auth/verify-email/", verify_email_view, name="verify-email"),
    path(
        "auth/resend-verification/",
        resend_verification_view,
        name="resend-verification",
    ),
    path("auth/login/", login_view, name="login"),
    path(
        "auth/password-reset/",
        request_password_reset_view,
        name="password-reset",
    ),
    path(
        "auth/password-reset/confirm/",
        confirm_password_reset_view,
        name="password-reset-confirm",
    ),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("notifications/", NotificationListView.as_view(), name="notifications"),
]
