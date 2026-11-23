from threading import Lock
import firebase_admin
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

_lock = Lock()


def get_firebase_app():
    """Initialize once, lazily. Credentials come from Application Default Credentials."""
    with _lock:
        try:
            return firebase_admin.get_app()
        except ValueError:
            if not settings.FIREBASE_PROJECT_ID:
                raise ImproperlyConfigured("Set FIREBASE_PROJECT_ID in .env.")
            return firebase_admin.initialize_app(
                options={"projectId": settings.FIREBASE_PROJECT_ID, "httpTimeout": 10}
            )
