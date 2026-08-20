import logging
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.utils.translation import gettext_lazy as _
from django.core.mail import EmailMessage
from .models import User, VerificationCode, Notification


logger = logging.getLogger("signal_fire")


# ─── 1. Auto-delete old verification codes ─────────────────
@receiver(pre_save, sender=VerificationCode)
def delete_old_verification_code(sender, instance, **kwargs):
    if not instance.pk and instance.user.id:
        VerificationCode.objects.filter(user=instance.user).delete()


# ─── 2. Welcome email + notification on signup ─────────────
@receiver(post_save, sender=User)
def send_welcome_email(sender, instance, created, **kwargs):
    """Send a welcome HTML email and create in-app notification."""
    if created:
        # In-app notification
        Notification.objects.create(
            user=instance,
            message=_("Welcome to SignalFire! Verify your email to start chatting."),
        )

        # HTML email
        context = {
            "user": instance,
            "site_name": "SignalFire",
            "login_url": "https://signalfire.com/login",
        }

        html_content = render_to_string("accounts/emails/welcome.html", context)

        email = EmailMessage(
            subject=_("Welcome to SignalFire!"),
            body=html_content,
            from_email="noreply@signalfire.com",
            to=[instance.email],
        )
        
        email.content_subtype = "html"
        email.send()
        
        logger.info(f"Welcome email sent to {instance.email}")


# ─── 3. Email verified confirmation ────────────────────────
@receiver(post_save, sender=User)
def send_verified_email(sender, instance, created, **kwargs):
    """Send HTML confirmation when email is verified."""
    if not created and instance.is_email_verified:
        already_notified = Notification.objects.filter(user=instance).exists()

        if not already_notified:
            # In-app notification
            Notification.objects.create(
                user=instance,
                message=_(
                    "Your email has been verified. You can now log in and start chatting!"
                ),
            )

            # HTML email
            context = {
                "user": instance,
                "site_name": "SignalFire",
                "chat_url": "https://signalfire.com/chat",
            }

            html_content = render_to_string("accounts/emails/verified.html", context)

            email = EmailMessage(
                subject=_("Your SignalFire email is verified!"),
                body=html_content,
                from_email="noreply@signalfire.com",
                to=[instance.email],
            )
            
            email.content_subtype = "html"
            email.send()

            logger.info(f"Verification email sent to {instance.email}")
