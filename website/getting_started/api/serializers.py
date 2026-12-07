from rest_framework import serializers
from getting_started.models import (
    Level,
    Topic,
    SubTopic,
    Note,
    File,
    Link,
)


class SubTopicSerializer(serializers.ModelSerializer):
    problem_count = serializers.SerializerMethodField()

    class Meta:
        model = SubTopic
        fields = ['id', 'sub_topic', 'problem_count']

    def get_problem_count(self, obj):
        if hasattr(obj, '_problem_count'):
            return obj._problem_count
        return obj.problems.filter(is_published=True).count()


class TopicSerializer(serializers.ModelSerializer):
    subtopic = SubTopicSerializer(
        source='subtopic_set',
        many=True,
        read_only=True
    )
    problem_count = serializers.SerializerMethodField()

    class Meta:
        model = Topic
        fields = ['id', 'Topic_title', 'subtopic', 'problem_count']

    def get_problem_count(self, obj):
        if hasattr(obj, '_problem_count'):
            return obj._problem_count
        return obj.problems.filter(is_published=True).count()

class LevelSerializer(serializers.ModelSerializer):
    topic = TopicSerializer(
        source='topic_set',
        many=True,
        read_only=True
    )
    class Meta:
        model = Level
        fields = '__all__'

class NoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Note
        fields = '__all__'

class LinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = Link
        fields = '__all__'

class FileSerializer(serializers.ModelSerializer):
    link = LinkSerializer(
        source='link_set',
        many=True,
        read_only=True
    )
    class Meta:
        model = File
        fields = '__all__'


class SubTopicContentSerializer(serializers.ModelSerializer):
    note = NoteSerializer(
        source='note_set',
        many=True,
        read_only=True
    )
    file = FileSerializer(
        source='file_set',
        many=True,
        read_only=True
    )
    topic_title = serializers.CharField(source='topic.Topic_title', read_only=True, allow_null=True)
    level_number = serializers.IntegerField(source='level.Number', read_only=True, allow_null=True)
    level_title = serializers.CharField(source='level.Level_title', read_only=True, allow_null=True)
    problems = serializers.SerializerMethodField()
    labs = serializers.SerializerMethodField()

    class Meta:
        model = SubTopic
        fields = "__all__"

    def get_problems(self, obj):
        from coding.api.serializers import ProblemListSerializer
        qs = obj.problems.filter(is_published=True).select_related('level', 'topic', 'subtopic').order_by('order', 'id')
        if not qs.exists() and obj.topic_id:
            qs = obj.topic.problems.filter(is_published=True).select_related('level', 'topic', 'subtopic').order_by('order', 'id')
        return ProblemListSerializer(qs, many=True, context=self.context).data

    def get_labs(self, obj):
        from labs.api.serializers import LabListSerializer
        qs = obj.labs.filter(is_published=True).select_related('level', 'topic', 'subtopic').order_by('order', 'id')
        if not qs.exists() and obj.topic_id:
            qs = obj.topic.labs.filter(is_published=True).select_related('level', 'topic', 'subtopic').order_by('order', 'id')
        return LabListSerializer(qs, many=True, context=self.context).data





