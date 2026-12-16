from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from blog.models import Comment, PostLikes, Posts, Tags
from utils.content_filter import check_content_safety

from .serializers import (
    BlogCommentSerializer,
    BlogPostDetailSerializer,
    BlogPostListSerializer,
    BlogPostWriteSerializer,
)


def _can_modify_post(user, post):
    if not user or not user.is_authenticated:
        return False
    if post.user_id_id == user.id or user.is_staff:
        return True
    profile = getattr(user, "profile", None)
    return bool(profile and str(profile.role) in {"1", "2"})


class BlogListCreateAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        qs = (
            Posts.objects.select_related("user_id", "user_id__profile")
            .prefetch_related("taggings_set__tag")
            .annotate(
                _likes_count=Count(
                    "postlikes", filter=Q(postlikes__value=True), distinct=True
                ),
                _dislikes_count=Count(
                    "postlikes", filter=Q(postlikes__value=False), distinct=True
                ),
                _comments_count=Count("comment", distinct=True)
                + Count("reply", distinct=True),
            )
            .order_by("-created_at", "-id")
        )

        search = (request.query_params.get("search") or "").strip()
        tag = (request.query_params.get("tag") or "").strip()
        author = (request.query_params.get("author") or "").strip()

        if search:
            qs = qs.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
                | Q(user_id__username__icontains=search)
                | Q(taggings__tag__name__icontains=search)
            ).distinct()

        if tag and tag.lower() != "all":
            qs = qs.filter(taggings__tag__name__iexact=tag).distinct()

        if author:
            qs = qs.filter(user_id__username__iexact=author)

        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = BlogPostListSerializer(
            page, many=True, context={"request": request}
        )
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = BlogPostWriteSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)

        title = serializer.validated_data["title"]
        description = serializer.validated_data["description"]
        if not check_content_safety(description, title=title):
            return Response(
                {"detail": "Post content failed safety moderation checks."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        post = serializer.save()
        detail = BlogPostDetailSerializer(post, context={"request": request})
        return Response(detail.data, status=status.HTTP_201_CREATED)


class BlogDetailAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def _get_post(self, post_id):
        return get_object_or_404(
            Posts.objects.select_related("user_id", "user_id__profile").prefetch_related(
                "taggings_set__tag"
            ),
            pk=post_id,
        )

    def get(self, request, post_id):
        post = self._get_post(post_id)
        serializer = BlogPostDetailSerializer(post, context={"request": request})
        return Response(serializer.data)

    def patch(self, request, post_id):
        post = self._get_post(post_id)
        if not _can_modify_post(request.user, post):
            return Response(
                {"detail": "You do not have permission to edit this post."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = BlogPostWriteSerializer(
            post, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        post = serializer.save()
        detail = BlogPostDetailSerializer(post, context={"request": request})
        return Response(detail.data)

    def delete(self, request, post_id):
        post = self._get_post(post_id)
        if not _can_modify_post(request.user, post):
            return Response(
                {"detail": "You do not have permission to delete this post."},
                status=status.HTTP_403_FORBIDDEN,
            )
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class BlogTagsAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        tags = (
            Tags.objects.exclude(name__isnull=True)
            .exclude(name="")
            .annotate(posts_count=Count("taggings", distinct=True))
            .filter(posts_count__gt=0)
            .order_by("-posts_count", "name")[:25]
        )
        return Response(
            {
                "results": [
                    {"id": t.id, "name": t.name, "posts_count": t.posts_count}
                    for t in tags
                ]
            }
        )


class BlogVoteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, post_id):
        post = get_object_or_404(Posts, pk=post_id)
        raw_value = request.data.get("value", True)
        if isinstance(raw_value, str):
            desired = raw_value.lower() in {"true", "1", "like"}
        else:
            desired = bool(raw_value)

        existing = PostLikes.objects.filter(post=post, user=request.user).first()
        user_vote = None
        if existing and existing.value is desired:
            existing.delete()
            user_vote = None
        elif existing:
            existing.value = desired
            existing.save(update_fields=["value", "updated_at"])
            user_vote = "like" if desired else "dislike"
        else:
            PostLikes.objects.create(post=post, user=request.user, value=desired)
            user_vote = "like" if desired else "dislike"

        return Response(
            {
                "likes_count": post.postlikes_set.filter(value=True).count(),
                "dislikes_count": post.postlikes_set.filter(value=False).count(),
                "user_vote": user_vote,
            }
        )


class BlogCommentCreateAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, post_id):
        post = get_object_or_404(Posts, pk=post_id)
        comments = post.comment_set.select_related("user", "user__profile").order_by(
            "created_at"
        )
        return Response(
            BlogCommentSerializer(comments, many=True, context={"request": request}).data
        )

    def post(self, request, post_id):
        post = get_object_or_404(Posts, pk=post_id)
        body = (request.data.get("body") or "").strip()
        if not body:
            return Response(
                {"detail": "Comment cannot be empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not check_content_safety(body):
            return Response(
                {"detail": "Comment failed safety moderation checks."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        comment = Comment.objects.create(body=body, user=request.user, post=post)
        return Response(
            BlogCommentSerializer(comment, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class BlogCommentDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, post_id, comment_id):
        comment = get_object_or_404(Comment, pk=comment_id, post_id=post_id)
        if comment.user_id != request.user.id and not request.user.is_staff:
            profile = getattr(request.user, "profile", None)
            if not (profile and str(profile.role) in {"1", "2"}):
                return Response(
                    {"detail": "You do not have permission to delete this comment."},
                    status=status.HTTP_403_FORBIDDEN,
                )
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
