from rest_framework import serializers
from labs.models import Lab, LabTask


class LabTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabTask
        fields = ['id', 'order', 'title', 'instruction', 'hint', 'starter_code']


class LabListSerializer(serializers.ModelSerializer):
    level_number = serializers.IntegerField(source='level.Number', read_only=True, allow_null=True)
    level_title = serializers.CharField(source='level.Level_title', read_only=True, allow_null=True)
    topic_title = serializers.CharField(source='topic.Topic_title', read_only=True, allow_null=True)
    subtopic_id = serializers.IntegerField(source='subtopic.id', read_only=True, allow_null=True)
    subtopic_name = serializers.CharField(source='subtopic.sub_topic', read_only=True, allow_null=True)
    tasks_count = serializers.SerializerMethodField()
    completed_tasks_count = serializers.SerializerMethodField()
    is_completed = serializers.SerializerMethodField()

    class Meta:
        model = Lab
        fields = [
            'id',
            'title',
            'slug',
            'category',
            'lab_type',
            'difficulty',
            'estimated_minutes',
            'level_number',
            'level_title',
            'topic_title',
            'subtopic_id',
            'subtopic_name',
            'summary',
            'order',
            'tasks_count',
            'completed_tasks_count',
            'is_completed',
        ]

    def get_tasks_count(self, obj):
        if hasattr(obj, '_tasks_count'):
            return obj._tasks_count
        return obj.tasks.count()

    def get_completed_tasks_count(self, obj):
        completed_map = self.context.get('completed_map', {})
        return len(completed_map.get(obj.id, []))

    def get_is_completed(self, obj):
        total = self.get_tasks_count(obj)
        done = self.get_completed_tasks_count(obj)
        return total > 0 and done >= total


class LabDetailSerializer(LabListSerializer):
    tasks = LabTaskSerializer(many=True, read_only=True)
    starter_query = serializers.SerializerMethodField()

    class Meta(LabListSerializer.Meta):
        fields = LabListSerializer.Meta.fields + [
            'scenario_markdown',
            'tasks',
            'starter_query',
        ]

    def get_starter_query(self, obj):
        return (obj.initial_state_json or {}).get('starter_query', '')
