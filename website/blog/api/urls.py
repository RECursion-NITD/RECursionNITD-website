from django.urls import path

from .views import (
    BlogCommentCreateAPIView,
    BlogCommentDeleteAPIView,
    BlogDetailAPIView,
    BlogListCreateAPIView,
    BlogTagsAPIView,
    BlogVoteAPIView,
)

app_name = "blog_api"

urlpatterns = [
    path("", BlogListCreateAPIView.as_view(), name="blog_list"),
    path("tags/", BlogTagsAPIView.as_view(), name="blog_tags"),
    path("<int:post_id>/", BlogDetailAPIView.as_view(), name="blog_detail"),
    path("<int:post_id>/like/", BlogVoteAPIView.as_view(), name="blog_vote"),
    path("<int:post_id>/comments/", BlogCommentCreateAPIView.as_view(), name="blog_comments"),
    path(
        "<int:post_id>/comments/<int:comment_id>/",
        BlogCommentDeleteAPIView.as_view(),
        name="blog_comment_delete",
    ),
]
