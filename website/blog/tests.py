from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from blog.models import Posts, Taggings, Tags


class BlogAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.author = User.objects.create_user(
            username="blog_author", password="password123", first_name="Aarav"
        )
        self.other_user = User.objects.create_user(
            username="other_reader", password="password123"
        )
        self.tag_cp = Tags.objects.create(name="CP")
        self.tag_sys = Tags.objects.create(name="Systems")
        self.post = Posts.objects.create(
            title="RECap Round 1 Editorial",
            description="<h2>Overview</h2><p>Solve A-D cleanly</p><script>alert(1)</script>",
            user_id=self.author,
        )
        Taggings.objects.create(post=self.post, tag=self.tag_cp)
        self.other_post = Posts.objects.create(
            title="Linux Internals Notes",
            description="How processes work in Linux.",
            user_id=self.other_user,
        )
        Taggings.objects.create(post=self.other_post, tag=self.tag_sys)

    def test_public_list_search_tag_filter_and_tags_endpoint(self):
        res = self.client.get("/api/blog/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 2)

        search_res = self.client.get("/api/blog/?search=RECap")
        self.assertEqual(search_res.status_code, 200)
        self.assertEqual(search_res.data["count"], 1)
        self.assertEqual(search_res.data["results"][0]["id"], self.post.id)

        tag_res = self.client.get("/api/blog/?tag=Systems")
        self.assertEqual(tag_res.status_code, 200)
        self.assertEqual(tag_res.data["count"], 1)
        self.assertEqual(tag_res.data["results"][0]["id"], self.other_post.id)

        tags_list = self.client.get("/api/blog/tags/")
        self.assertEqual(tags_list.status_code, 200)
        names = [t["name"] for t in tags_list.data["results"]]
        self.assertIn("CP", names)
        self.assertIn("Systems", names)

    def test_public_detail_sanitizes_scripts_and_returns_comments(self):
        res = self.client.get(f"/api/blog/{self.post.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["title"], "RECap Round 1 Editorial")
        self.assertEqual(res.data["author"]["username"], "blog_author")
        self.assertIn("<h2>Overview</h2>", res.data["description"])
        self.assertNotIn("<script>", res.data["description"])

    def test_mutations_require_authentication_and_respect_permissions(self):
        # Unauthenticated requests blocked on create/vote/comment
        self.assertEqual(
            self.client.post(
                "/api/blog/", {"title": "Unauth", "description": "Body"}, format="json"
            ).status_code,
            401,
        )
        self.assertEqual(
            self.client.post(
                f"/api/blog/{self.post.id}/like/", {"value": True}, format="json"
            ).status_code,
            401,
        )

        # Authenticated other_user cannot edit author's post
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(
            self.client.patch(
                f"/api/blog/{self.post.id}/", {"title": "Hacked"}, format="json"
            ).status_code,
            403,
        )

        # Author can create & edit their own post
        self.client.force_authenticate(user=self.author)
        created = self.client.post(
            "/api/blog/",
            {
                "title": "Binary Search Guide",
                "description": "Always check **invariants** cleanly.",
                "tags": ["Algorithms", "CP"],
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(sorted(created.data["tags"]), ["Algorithms", "CP"])

        edited = self.client.patch(
            f"/api/blog/{self.post.id}/",
            {"title": "RECap Round 1 Editorial (Updated)"},
            format="json",
        )
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.data["title"], "RECap Round 1 Editorial (Updated)")

    def test_vote_toggle_and_comments_flow(self):
        self.client.force_authenticate(user=self.other_user)

        like_res = self.client.post(
            f"/api/blog/{self.post.id}/like/", {"value": True}, format="json"
        )
        self.assertEqual(like_res.status_code, 200)
        self.assertEqual(like_res.data["likes_count"], 1)
        self.assertEqual(like_res.data["user_vote"], "like")

        # Clicking like again clears vote
        unlike_res = self.client.post(
            f"/api/blog/{self.post.id}/like/", {"value": True}, format="json"
        )
        self.assertEqual(unlike_res.data["likes_count"], 0)
        self.assertIsNone(unlike_res.data["user_vote"])

        # Add comment
        cmt_res = self.client.post(
            f"/api/blog/{self.post.id}/comments/",
            {"body": "Great editorial!"},
            format="json",
        )
        self.assertEqual(cmt_res.status_code, 201)
        cmt_id = cmt_res.data["id"]

        detail = self.client.get(f"/api/blog/{self.post.id}/")
        self.assertEqual(len(detail.data["comments"]), 1)
        self.assertEqual(detail.data["comments"][0]["body"], "Great editorial!")

        # Delete own comment
        del_res = self.client.delete(
            f"/api/blog/{self.post.id}/comments/{cmt_id}/"
        )
        self.assertEqual(del_res.status_code, 204)
