from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from firebase_admin import auth, exceptions
from google.auth.exceptions import GoogleAuthError
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import APIException, AuthenticationFailed

from accounts.firebase import get_firebase_app
from accounts.identity import firebase_user


class FirebaseUnavailable(APIException):
    status_code = 503
    default_detail = "Authentication is temporarily unavailable."


class FirebaseAuthentication(BaseAuthentication):
    def authenticate_header(self, request):
        return "Bearer"

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if len(parts) != 2 or parts[0].lower() != b"bearer" or len(parts[1]) > 16000:
            raise AuthenticationFailed("Send a Firebase ID token as a Bearer token.")
        try:
            app = get_firebase_app()
        except (ImproperlyConfigured, GoogleAuthError, OSError, ValueError) as exc:
            raise FirebaseUnavailable() from exc
        try:
            claims = auth.verify_id_token(parts[1].decode("ascii"), app=app, check_revoked=settings.FIREBASE_CHECK_REVOKED)
        except (auth.InvalidIdTokenError, auth.RevokedIdTokenError, auth.UserDisabledError,
                auth.UserNotFoundError, ValueError) as exc:
            raise AuthenticationFailed("Firebase token is invalid or expired.") from exc
        except (exceptions.FirebaseError, GoogleAuthError, OSError) as exc:
            raise FirebaseUnavailable() from exc
        user = firebase_user(claims)
        if not user.is_active:
            raise AuthenticationFailed("This account is disabled.")
        return user, None
