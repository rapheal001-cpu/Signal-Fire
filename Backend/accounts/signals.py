import logging
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.utils.translation import gettext_lazy as _
from django.core.mail import get_connection
from django.core.mail import EmailMultiAlternatives

from .models import User, VerificationCode, Notification

logger = logging.getLogger("signal_fire")


def _send_email_safe(
    subject, text_content, html_content, recipient_list, from_email=None
):
    """Send email using MAILERS config. Never crashes user creation."""
    try:
        from django.conf import settings

        connection = get_connection("default")
        from_email = from_email or settings.DEFAULT_FROM_EMAIL

        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=from_email,
            to=recipient_list,
            connection=connection,
        )
        msg.attach_alternative(html_content, "text/html")
        msg.send(fail_silently=True)
        logger.info(f"Email sent to {recipient_list[0]}")
    except Exception as e:
        logger.error(f"Failed to send email to {recipient_list}: {e}")


# ─── 1. Auto-delete old verification codes ─────────────────
@receiver(pre_save, sender=VerificationCode)
def delete_old_verification_code(sender, instance, **kwargs):
    if not instance.pk and instance.user_id:
        VerificationCode.objects.filter(user=instance.user).delete()


# ─── 2. Welcome email + notification on signup ─────────────
@receiver(post_save, sender=User)
def send_welcome_email(sender, instance, created, **kwargs):
    if created:
        # In-app notification
        Notification.objects.create(
            user=instance,
            message=_("Welcome to SignalFire! Verify your email to start chatting."),
        )

        # Skip superusers (they don't need welcome email)
        if instance.is_superuser:
            return

        context = {
            "user": instance,
            "site_name": "SignalFire",
            "login_url": "https://signalfire.com/login",
        }

        html_content = render_to_string("accounts/emails/welcome.html", context)
        text_content = strip_tags(html_content)

        _send_email_safe(
            subject=_("Welcome to SignalFire!"),
            text_content=text_content,
            html_content=html_content,
            recipient_list=[instance.email],
        )


# ─── 3. Email verified confirmation ────────────────────────
@receiver(post_save, sender=User)
def send_verified_email(sender, instance, created, **kwargs):
    if not created and instance.is_email_verified:
        # FIXED: Only check for "verified" notifications, not ALL notifications
        already_notified = Notification.objects.filter(
            user=instance,
            message__icontains="verified",
        ).exists()

        if not already_notified:
            Notification.objects.create(
                user=instance,
                message=_(
                    "Your email has been verified. You can now log in and start chatting!"
                ),
            )

            context = {
                "user": instance,
                "site_name": "SignalFire",
                "chat_url": "https://signalfire.com/chat",
            }

            html_content = render_to_string("accounts/emails/verified.html", context)
            text_content = strip_tags(html_content)

            _send_email_safe(
                subject=_("Your SignalFire email is verified!"),
                text_content=text_content,
                html_content=html_content,
                recipient_list=[instance.email],
            )
