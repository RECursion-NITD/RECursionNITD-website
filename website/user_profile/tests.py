from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.test import APIClient


def _mock_response(status_code, payload):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    return resp


class GoogleLoginViewTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    @override_settings(
        SOCIAL_AUTH_GOOGLE_OAUTH2_KEY='test-web-client-id.apps.googleusercontent.com',
        GOOGLE_WEB_CLIENT_ID=None,
        GOOGLE_ANDROID_CLIENT_ID=None,
        GOOGLE_CLIENT_ID=None,
    )
    @patch('user_profile.api.views.requests.get')
    def test_google_login_new_user_success(self, mock_get):
        mock_get.side_effect = [
            _mock_response(200, {'issued_to': 'test-web-client-id.apps.googleusercontent.com'}),
            _mock_response(200, {
                'email': 'newstudent@gmail.com',
                'name': 'New Student',
                'given_name': 'New',
                'picture': '',
            }),
        ]

        resp = self.client.post('/api/token/google/', {'token': 'valid-access-token'}, format='json')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn('access', data)
        self.assertIn('refresh', data)
        self.assertTrue(data['is_new_user'])
        self.assertTrue(User.objects.filter(email='newstudent@gmail.com').exists())

    @override_settings(
        SOCIAL_AUTH_GOOGLE_OAUTH2_KEY='test-web-client-id.apps.googleusercontent.com',
    )
    @patch('user_profile.api.views.requests.get')
    def test_google_login_handles_duplicate_emails(self, mock_get):
        User.objects.create(username='dup1', email='dup@gmail.com')
        User.objects.create(username='dup2', email='dup@gmail.com')

        mock_get.side_effect = [
            _mock_response(200, {'issued_to': 'test-web-client-id.apps.googleusercontent.com'}),
            _mock_response(200, {
                'email': 'dup@gmail.com',
                'name': 'Dup User',
                'given_name': 'Dup',
                'picture': '',
            }),
        ]

        resp = self.client.post('/api/token/google/', {'token': 'valid-access-token'}, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('access', resp.json())
        self.assertFalse(resp.json()['is_new_user'])

    @override_settings(
        SOCIAL_AUTH_GOOGLE_OAUTH2_KEY='test-web-client-id.apps.googleusercontent.com',
    )
    @patch('user_profile.api.views.requests.get')
    def test_google_login_invalid_token_returns_400(self, mock_get):
        mock_get.return_value = _mock_response(400, {'error_description': 'Invalid Value'})

        resp = self.client.post('/api/token/google/', {'token': 'bad-token'}, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()['response'], 'Invalid token from Google')

    @override_settings(
        SOCIAL_AUTH_GOOGLE_OAUTH2_KEY='test-web-client-id.apps.googleusercontent.com',
        GOOGLE_WEB_CLIENT_ID=None,
        GOOGLE_ANDROID_CLIENT_ID=None,
        GOOGLE_CLIENT_ID=None,
    )
    @patch('user_profile.api.views.requests.get')
    def test_google_login_client_id_mismatch_returns_401(self, mock_get):
        mock_get.return_value = _mock_response(200, {'issued_to': 'other-client.apps.googleusercontent.com'})

        resp = self.client.post('/api/token/google/', {'token': 'other-client-token'}, format='json')
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.json()['response'], 'Unauthorized - Client ID mismatch')
