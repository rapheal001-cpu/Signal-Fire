from datetime import timedelta
from random import randint
from django.utils import timezone


def generate_code():
    code = randint(0, 999999)
    return str(code).zfill(6)


def _generate_expiry():
    return timezone.now() + timedelta(minutes=5)


NOT_ALLOWED_EMAIL_DOMAINS = ["yopmail.com", "mailinator.com", "tempmail.com", "10minutemail.com", "guerrillamail.com", "dispostable.com", "getnada.com", "temp-mail.org", "fakeinbox.com", "trashmail.com", "maildrop.cc", "moakt.com", "spamgourmet.com", "sharklasers.com", "mailnesia.com", "mintemail.com", "mytemp.email", "temp-mail.io", "tempmailo.com", "throwawaymail.com", "trashmail.de"]


NOT_ALLOWED_USERNAMES = ["admin", "administrator", "root", "superuser", "test", "guest", "info", "support", "contact", "webmaster", "postmaster", "hostmaster", "abuse", "security", "noreply", "no-reply"]

API_VERSION = "api/v1/"