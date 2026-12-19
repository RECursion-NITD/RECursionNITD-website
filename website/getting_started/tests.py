from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import SubTopic


class LessonProgressTests(APITestCase):
    progress = '/api/getting_started/progress/'

    def setUp(self):
        self.user = get_user_model().objects.create_user(username='learner')
        self.lesson = SubTopic.objects.create(sub_topic='Binary Search')
        self.detail = f'{self.progress}{self.lesson.pk}/'

    def test_progress_is_private_and_reversible(self):
        self.client.force_authenticate(self.user)
        for _ in range(2):
            self.assertEqual(self.client.put(self.detail).status_code, 204)
        self.assertEqual(self.client.get(self.progress).data, [self.lesson.pk])

        other = get_user_model().objects.create_user(username='other')
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(self.progress).data, [])
        self.assertEqual(self.client.delete(self.detail).status_code, 204)

        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get(self.progress).data, [self.lesson.pk])
        for _ in range(2):
            self.assertEqual(self.client.delete(self.detail).status_code, 204)
        self.assertEqual(self.client.get(self.progress).data, [])

    def test_requires_login_and_an_existing_lesson(self):
        self.assertEqual(self.client.get(self.progress).status_code, 401)
        self.assertEqual(self.client.put(self.detail).status_code, 401)
        self.assertEqual(self.client.delete(self.detail).status_code, 401)
        self.client.force_authenticate(self.user)
        self.lesson.delete()
        self.assertEqual(self.client.put(self.detail).status_code, 404)
