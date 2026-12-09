from threading import Lock
import firebase_admin
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from firebase_admin import credentials
from google.auth.credentials import AnonymousCredentials

_lock = Lock()


class _NoCredential(credentials.Base):
    """Used when FIREBASE_CHECK_REVOKED is false. Verifying an ID token's signature,
    expiry and audience only needs Google's public keys, so no service account is needed."""

    def get_credential(self):
        return AnonymousCredentials()


def get_firebase_app():
    """Initialize once, lazily. Credentials come from Application Default Credentials."""
    with _lock:
        try:
            return firebase_admin.get_app()
        except ValueError:
            if not settings.FIREBASE_PROJECT_ID:
                raise ImproperlyConfigured("Set FIREBASE_PROJECT_ID in .env.")
            credential = None if settings.FIREBASE_CHECK_REVOKED else _NoCredential()
            return firebase_admin.initialize_app(
                credential,
                options={"projectId": settings.FIREBASE_PROJECT_ID, "httpTimeout": 10},
            )
