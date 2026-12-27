from io import BytesIO
import tempfile
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from team.models import TeamBanner


def _make_test_image_bytes():
    buf = BytesIO()
    Image.new("RGB", (800, 400), (25, 72, 106)).save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


@override_settings(MEDIA_ROOT=tempfile.gettempdir())
class TeamBannerAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_empty_banner_returns_nulls(self):
        res = self.client.get("/api/team/banner/")
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(res.data["image"])
        self.assertIsNone(res.data["title"])

    def test_active_banner_converts_to_webp_and_returns_url(self):
        upload = SimpleUploadedFile(
            "group_photo.png", _make_test_image_bytes(), content_type="image/png"
        )
        banner = TeamBanner.objects.create(
            title="RECursion 2026 Team", image=upload, is_active=True
        )
        self.assertTrue(banner.image.name.endswith(".webp"))

        res = self.client.get("/api/team/banner/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["title"], "RECursion 2026 Team")
        self.assertIn(".webp", res.data["image"])
        self.assertIsNotNone(res.data["updated_at"])

        # Inactive banners should not be returned
        banner.is_active = False
        banner.save()
        res_inactive = self.client.get("/api/team/banner/")
        self.assertEqual(res_inactive.status_code, 200)
        self.assertIsNone(res_inactive.data["image"])
