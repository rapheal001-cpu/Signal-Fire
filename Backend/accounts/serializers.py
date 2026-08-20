from django.contrib.auth import authenticate
from django.core.mail import send_mail
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User, VerificationCode, Notification
from signal_fire.utils import NOT_ALLOWED_EMAIL_DOMAINS, NOT_ALLOWED_USERNAMES, generate_code, _generate_expiry


# ─── 1. Signup ─────────────────────────────────────────────
class SignupSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(write_only=True, max_length=254, style={'input_type': 'email'})
    username = serializers.CharField(write_only=True, max_length=15)
    password1 = serializers.CharField(write_only=True, min_length=8, style={'input_type': 'password'})
    password2 = serializers.CharField(write_only=True, min_length=8, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = [
            "email",
            "username",
            "password1",
            "password2",
        ]

    def validate(self, attrs):
        password1 = attrs.get("password1")
        password2 = attrs.get("password2")
        
        if password1 != password2:
            raise serializers.ValidationError(
                {"password2": _("Passwords do not match.")}
            )
        return attrs

    def validate_email(self, value):
        email = value.lower().strip()
        
        if email.endswith(tuple(NOT_ALLOWED_EMAIL_DOMAINS)):
            raise serializers.ValidationError(
                _("Email domain is not allowed.")
            )

        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(
                _("An account with this email already exists.")
            )
        return email
    
    def validate_username(self, value):
        username = value.strip().lower()
        
        if username in NOT_ALLOWED_USERNAMES:
            raise serializers.ValidationError(
                _("This username is not allowed.")
            )
        
        if User.objects.filter(username=username).exists():
            raise serializers.ValidationError(
                _("This username is already taken.")
            )
        return username

    def create(self, validated_data):
        validated_data.pop("password2")
        password = validated_data.pop("password1")

        user = User.objects.create_user(**validated_data, password=password)

        # Auto-generate verification code & send email
        self._send_verification_email(user)

        return user

    def _send_verification_email(self, user):
        
        VerificationCode.objects.filter(user=user).delete()

        code = generate_code()
        expires_at = _generate_expiry()

        VerificationCode.objects.create(user=user, code=code, expires_at=expires_at)

        send_mail(
            subject=_("Verify your SignalFire account"),
            message=_(
                f"Your SignalFire verification code is: {code}\n"
                f"Valid for 5 minutes."
            ),
            from_email="noreply@signalfire.com",
            recipient_list=[user.email],
            fail_silently=True,
        )


# ─── 2. Verify Email (OTP) ─────────────────────────────────
class VerifyEmailSerializer(serializers.Serializer):
    email = serializers.EmailField(write_only=True, max_length=254, style={'input_type': 'email'})
    code = serializers.CharField(max_length=6, min_length=6, style={'input_type': 'text'})

    def validate(self, attrs):
        email = attrs.get("email", "").lower().strip()
        code = attrs.get("code", "").strip()

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                {"email": _("No account found with this email.")}
            )

        if user.is_email_verified:
            raise serializers.ValidationError(
                {"email": _("This email is already verified.")}
            )

        try:
            verification = user.verification_code
        except VerificationCode.DoesNotExist:
            raise serializers.ValidationError(
                {"code": _("No OTP found. Please request a new one.")}
            )

        if verification.is_used:
            raise serializers.ValidationError(
                {"code": _("Code already used. Please request a new one.")}
            )

        if verification.is_expired:
            raise serializers.ValidationError(
                {"code": _("Code expired. Please request a new one.")}
            )

        if verification.code != code:
            raise serializers.ValidationError({"code": _("Invalid verification code.")})

        attrs["user"] = user
        attrs["verification"] = verification
        return attrs

    def create(self, validated_data):
        user = validated_data["user"]
        verification = validated_data["verification"]

        verification.mark_used()
        user.verify_email()

        # verification so user is instantly logged in
        refresh = RefreshToken.for_user(user)

        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": UserSerializer(user).data,
        }


# ─── 3. Resend Verification OTP ────────────────────────────
class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField(write_only=True, max_length=254, style={'input_type': 'email'})

    def validate_email(self, value):
        email = value.lower().strip()
        try:
            self.user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError(_("No account found with this email."))
        return email

    def create(self, validated_data):
        user = self.user

        if user.is_email_verified:
            raise serializers.ValidationError(
                {"email": _("This email is already verified.")}
            )

        # Burn old code
        VerificationCode.objects.filter(user=user).delete()

        code = generate_code()
        expires_at = _generate_expiry()

        VerificationCode.objects.create(user=user, code=code, expires_at=expires_at)

        send_mail(
            subject=_("Verify your SignalFire account"),
            message=_(
                f"Your SignalFire verification code is: {code}\n"
                f"Valid for 5 minutes."
            ),
            from_email="noreply@signalfire.com",
            recipient_list=[user.email],
            fail_silently=True,
        )

        return {"detail": _("Verification code resent successfully.")}


# ─── 4. Login (Email or Phone + Password) ────────────────
class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False, allow_blank=True, write_only=True, style={'input_type': 'email'})
    phone_number = serializers.CharField(required=False, allow_blank=True, write_only=True, style={'input_type': 'text'})
    password = serializers.CharField(write_only=True, max_length=8, style={'input_type': 'password'})

    def validate(self, attrs):
        email = attrs.get("email", "").lower().strip()
        phone_number = attrs.get("phone_number", "").strip()
        password = attrs.get("password")

        if not email and not phone_number:
            raise serializers.ValidationError(
                _("Please provide either an email or phone number.")
            )

        # Find user
        user = None
        if email:
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                raise serializers.ValidationError(
                    {"email": _("No account found with this email.")}
                )

        if not user and phone_number:
            try:
                user = User.objects.get(phone_number=phone_number)
            except User.DoesNotExist:
                raise serializers.ValidationError(
                    {"phone_number": _("No account found with this phone number.")}
                )

        # Check password
        if not user.check_password(password):
            raise serializers.ValidationError({"password": _("Incorrect password.")})

        # Block login if email not verified
        if not user.is_email_verified:
            raise serializers.ValidationError(
                _(
                    "Your email is not verified. Please verify your email before logging in."
                )
            )

        if not user.is_active:
            raise serializers.ValidationError(_("This account has been deactivated."))

        attrs["user"] = user
        return attrs

    def create(self, validated_data):
        user = validated_data["user"]
        refresh = RefreshToken.for_user(user)

        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": {
                'identifier': user.identifier,
                'is_active': user.is_active,
                'is_email_verified': user.is_email_verified,
                'date_joined': user.date_joined,
            },
        }


# ─── 5. Request Password Reset (OTP to email) ──────────────
class RequestPasswordResetSerializer(serializers.Serializer):
    email = serializers.EmailField(write_only=True, max_length=254, style={'input_type': 'email'})

    def validate_email(self, value):
        email = value.lower().strip()
        try:
            self.user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError(_("No account found with this email."))
        return email

    def create(self, validated_data):
        user = self.user

        # Burn old code
        VerificationCode.objects.filter(user=user).delete()

        code = generate_code()
        expires_at = _generate_expiry()

        VerificationCode.objects.create(user=user, code=code, expires_at=expires_at)

        send_mail(
            subject=_("SignalFire Password Reset"),
            message=_(
                f"Your SignalFire password reset code is: {code}\n"
                f"Valid for 5 minutes."
            ),
            from_email="noreply@signalfire.com",
            recipient_list=[user.email],
            fail_silently=True,
        )

        return {"detail": _("Password reset code sent to your email.")}


# ─── 6. Confirm Password Reset ─────────────────────────────
class ConfirmPasswordResetSerializer(serializers.Serializer):
    email = serializers.EmailField(write_only=True, max_length=254, style={'input_type': 'email'})
    code = serializers.CharField(max_length=6, min_length=6, max_length=6, style={'input_type': 'text'})
    new_password = serializers.CharField(write_only=True, min_length=8, style={'input_type': 'password'})
    confirm_new_password = serializers.CharField(write_only=True, min_length=8, style={'input_type': 'password'})

    def validate(self, attrs):
        new_password = attrs.get("new_password")
        confirm_new_password = attrs.get("confirm_new_password")
        
        if new_password != confirm_new_password:
            raise serializers.ValidationError(
                {"confirm_new_password": _("Passwords do not match.")}
            )
        return attrs

    def create(self, validated_data):
        email = validated_data["email"].lower().strip()
        code = validated_data["code"].strip()

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                {"email": _("No account found with this email.")}
            )

        try:
            verification = user.verification_code
        except VerificationCode.DoesNotExist:
            raise serializers.ValidationError(
                {"code": _("Invalid or expired reset code.")}
            )

        if verification.is_used or verification.is_expired or verification.code != code:
            raise serializers.ValidationError(
                {"code": _("Invalid or expired reset code.")}
            )

        # Burn code
        verification.mark_used()

        # Set new password
        user.set_password(validated_data["new_password"])
        user.save(update_fields=["password"])

        return {"detail": _("Password reset successful. You can now log in.")}


# ─── 7. User Profile ───────────────────────────────────────
class UserSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "identifier",
            "email",
            "first_name",
            "last_name",
            "display_name",
            "username",
            "phone_number",
            "is_email_verified",
            "date_joined",
            "is_active",
        ]
        read_only_fields = [
            "identifier",
            "email",
            "date_joined",
            "is_active",
            "is_email_verified",
        ]

    def get_display_name(self, obj):
        if obj.first_name or obj.last_name:
            return f"{obj.first_name} {obj.last_name}".strip()
        return obj.email


# ─── 8. Update Profile ─────────────────────────────────────
class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "username", "phone_number"]

    def validate_username(self, value):
        if value:
            if (
                User.objects.filter(username=value)
                .exclude(pk=self.instance.pk)
                .exists()
            ):
                raise serializers.ValidationError(_("Username already taken."))
        return value


# ─── 9. Notification ───────────────────────────────────────
class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "message", "is_read", "created_at"]
        read_only_fields = ["id", "created_at"]


# ─── 10. Verification Code (Admin/Debug) ───────────────────
class VerificationCodeSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = VerificationCode
        fields = [
            "user_email",
            "code",
            "is_used",
            "is_expired",
            "created_at",
            "expires_at",
        ]
        read_only_fields = ["code", "created_at", "expires_at"]
