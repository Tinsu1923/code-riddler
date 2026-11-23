import time
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings
from firebase_admin import auth
from .models import Profile


@override_settings(DEBUG=True)
class FirebaseLoginTests(TestCase):
    def post_token(self):
        return self.client.post('/auth/firebase/', {'idToken': 'test-token'}, content_type='application/json')

    def test_login_page(self):
        self.assertContains(self.client.get('/login/'), 'Code Riddler')

    def test_missing_token(self):
        self.assertEqual(self.client.post('/auth/firebase/', {}, content_type='application/json').status_code, 400)

    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post('/auth/firebase/', {'idToken': 'x'}, content_type='application/json').status_code, 403)

    @patch('accounts.views.get_firebase_app', return_value='app')
    @patch('accounts.views.auth.verify_id_token')
    def test_valid_login_creates_one_profile_and_session(self, verify, app):
        verify.return_value = {'uid': 'firebase-user', 'name': 'Ada', 'email': 'ada@example.com', 'auth_time': time.time()}
        response = self.post_token()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Profile.objects.get().display_name, 'Ada')
        self.assertFalse(Profile.objects.get().user.has_usable_password())
        self.assertIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.session.get_expiry_age(), 3600)
        self.post_token()
        self.assertEqual(Profile.objects.count(), 1)
        verify.assert_called_with('test-token', app='app', check_revoked=True)

    @patch('accounts.views.get_firebase_app', return_value='app')
    @patch('accounts.views.auth.verify_id_token')
    def test_matching_email_does_not_merge_accounts(self, verify, app):
        local = get_user_model().objects.create_user('local', email='same@example.com', password='safe-password')
        verify.return_value = {'uid': 'new-uid', 'email': 'same@example.com', 'auth_time': time.time()}
        self.post_token()
        self.assertNotEqual(Profile.objects.get(firebase_uid='new-uid').user_id, local.pk)

    @patch('accounts.views.get_firebase_app', return_value='app')
    @patch('accounts.views.auth.verify_id_token', side_effect=auth.InvalidIdTokenError('invalid'))
    def test_invalid_token_rejected(self, verify, app):
        self.assertEqual(self.post_token().status_code, 401)
        self.assertNotIn('_auth_user_id', self.client.session)

    @patch('accounts.views.get_firebase_app', return_value='app')
    @patch('accounts.views.auth.verify_id_token')
    def test_old_auth_time_rejected(self, verify, app):
        verify.return_value = {'uid': 'uid', 'auth_time': time.time() - 600}
        self.assertEqual(self.post_token().status_code, 401)

    @patch('accounts.views.get_firebase_app', return_value='app')
    @patch('accounts.views.auth.verify_id_token')
    def test_disabled_local_account_rejected(self, verify, app):
        user = get_user_model().objects.create_user('disabled', is_active=False)
        Profile.objects.create(user=user, firebase_uid='disabled-uid')
        verify.return_value = {'uid': 'disabled-uid', 'auth_time': time.time()}
        self.assertEqual(self.post_token().status_code, 403)

    def test_logout_requires_post(self):
        user = get_user_model().objects.create_user('user')
        self.client.force_login(user)
        self.assertEqual(self.client.get('/logout/').status_code, 405)
        self.client.post('/logout/')
        self.assertNotIn('_auth_user_id', self.client.session)
