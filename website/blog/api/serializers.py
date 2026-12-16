import re
from django.utils.html import strip_tags
from rest_framework import serializers

from blog.models import Comment, PostLikes, Posts, Reply, Taggings, Tags
from utils.content_filter import sanitize_markdown


def _serialize_author(user, request=None):
    if not user:
        return {"username": "RECursion", "name": "RECursion", "avatar": None}
    full_name = f"{user.first_name} {user.last_name}".strip() or user.username
    avatar = None
    profile = getattr(user, "profile", None)
    if profile and getattr(profile, "image", None):
        try:
            url = profile.image.url
            avatar = request.build_absolute_uri(url) if request else url
        except Exception:
            avatar = None
    return {
        "username": user.username,
        "name": full_name,
        "avatar": avatar,
    }


def _plain_excerpt(text, limit=180):
    if not text:
        return ""
    cleaned = strip_tags(text)
    cleaned = re.sub(r"[#*_`>\[\]\(\)!-]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[:limit].rstrip() + "..."


class BlogCommentSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "body", "author", "created_at", "updated_at"]
        read_only_fields = ["id", "author", "created_at", "updated_at"]

    def get_author(self, obj):
        return _serialize_author(obj.user, self.context.get("request"))


class BlogReplySerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()

    class Meta:
        model = Reply
        fields = ["id", "description", "author", "created_at", "updated_at"]

    def get_author(self, obj):
        return _serialize_author(obj.user_id, self.context.get("request"))

    def get_description(self, obj):
        return sanitize_markdown(obj.description or "")


class BlogPostListSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()
    tags = serializers.SerializerMethodField()
    excerpt = serializers.SerializerMethodField()
    likes_count = serializers.SerializerMethodField()
    dislikes_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()

    class Meta:
        model = Posts
        fields = [
            "id",
            "title",
            "excerpt",
            "author",
            "tags",
            "likes_count",
            "dislikes_count",
            "comments_count",
            "created_at",
            "updated_at",
        ]

    def get_author(self, obj):
        return _serialize_author(obj.user_id, self.context.get("request"))

    def get_tags(self, obj):
        return [
            t.tag.name
            for t in obj.taggings_set.all()
            if t.tag and t.tag.name
        ]

    def get_excerpt(self, obj):
        return _plain_excerpt(obj.description)

    def get_likes_count(self, obj):
        if hasattr(obj, "_likes_count"):
            return obj._likes_count
        return obj.postlikes_set.filter(value=True).count()

    def get_dislikes_count(self, obj):
        if hasattr(obj, "_dislikes_count"):
            return obj._dislikes_count
        return obj.postlikes_set.filter(value=False).count()

    def get_comments_count(self, obj):
        if hasattr(obj, "_comments_count"):
            return obj._comments_count
        return obj.comment_set.count() + obj.reply_set.count()


class BlogPostDetailSerializer(BlogPostListSerializer):
    description = serializers.SerializerMethodField()
    comments = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()
    user_vote = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()

    class Meta(BlogPostListSerializer.Meta):
        fields = BlogPostListSerializer.Meta.fields + [
            "description",
            "comments",
            "replies",
            "user_vote",
            "can_edit",
        ]

    def get_description(self, obj):
        return sanitize_markdown(obj.description or "")

    def get_comments(self, obj):
        qs = obj.comment_set.select_related("user", "user__profile").order_by("created_at")
        return BlogCommentSerializer(qs, many=True, context=self.context).data

    def get_replies(self, obj):
        qs = obj.reply_set.select_related("user_id", "user_id__profile").order_by("created_at")
        return BlogReplySerializer(qs, many=True, context=self.context).data

    def get_user_vote(self, obj):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return None
        vote = PostLikes.objects.filter(post=obj, user=request.user).first()
        if not vote or vote.value is None:
            return None
        return "like" if vote.value else "dislike"

    def get_can_edit(self, obj):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return False
        if obj.user_id_id == request.user.id or request.user.is_staff:
            return True
        profile = getattr(request.user, "profile", None)
        return bool(profile and str(profile.role) in {"1", "2"})


class BlogPostWriteSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=100)
    description = serializers.CharField(allow_blank=False)
    tags = serializers.ListField(
        child=serializers.CharField(max_length=30, allow_blank=True),
        required=False,
        default=list,
    )

    def _sync_tags(self, post, tag_names):
        cleaned = []
        seen = set()
        for raw in tag_names:
            name = (raw or "").strip()
            if name and name.lower() not in seen:
                seen.add(name.lower())
                cleaned.append(name[:30])
        Taggings.objects.filter(post=post).delete()
        for name in cleaned[:8]:
            tag_obj = Tags.objects.filter(name__iexact=name).first()
            if not tag_obj:
                tag_obj = Tags.objects.create(name=name)
            Taggings.objects.create(post=post, tag=tag_obj)

    def create(self, validated_data):
        user = self.context["request"].user
        tag_names = validated_data.pop("tags", [])
        post = Posts.objects.create(
            title=validated_data["title"].strip(),
            description=validated_data["description"],
            user_id=user,
        )
        if tag_names:
            self._sync_tags(post, tag_names)
        return post

    def update(self, instance, validated_data):
        tag_names = validated_data.pop("tags", None)
        if "title" in validated_data:
            instance.title = validated_data["title"].strip()
        if "description" in validated_data:
            instance.description = validated_data["description"]
        instance.save()
        if tag_names is not None:
            self._sync_tags(instance, tag_names)
        return instance
