from rest_framework import serializers
from coding.models import Problem, TestCase, Submission
from coding.services.runner import get_supported_languages


class SampleTestCaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = TestCase
        fields = ['id', 'input_data', 'expected_output', 'explanation', 'order']


class ProblemListSerializer(serializers.ModelSerializer):
    level_number = serializers.IntegerField(source='level.Number', read_only=True, allow_null=True)
    level_title = serializers.CharField(source='level.Level_title', read_only=True, allow_null=True)
    level_color = serializers.CharField(source='level.Color', read_only=True, allow_null=True)
    topic_id = serializers.IntegerField(source='topic.id', read_only=True, allow_null=True)
    topic_title = serializers.CharField(source='topic.Topic_title', read_only=True, allow_null=True)
    subtopic_id = serializers.IntegerField(source='subtopic.id', read_only=True, allow_null=True)
    subtopic_name = serializers.CharField(source='subtopic.sub_topic', read_only=True, allow_null=True)

    sample_count = serializers.SerializerMethodField()
    hidden_count = serializers.SerializerMethodField()
    total_submissions = serializers.SerializerMethodField()
    acceptance_rate = serializers.SerializerMethodField()
    is_solved = serializers.SerializerMethodField()

    class Meta:
        model = Problem
        fields = [
            'id',
            'title',
            'slug',
            'difficulty',
            'order',
            'level_number',
            'level_title',
            'level_color',
            'topic_id',
            'topic_title',
            'subtopic_id',
            'subtopic_name',
            'time_limit_ms',
            'memory_limit_mb',
            'sample_count',
            'hidden_count',
            'total_submissions',
            'acceptance_rate',
            'is_solved',
        ]

    def get_sample_count(self, obj):
        if hasattr(obj, '_sample_count'):
            return obj._sample_count
        return obj.testcases.filter(is_sample=True).count()

    def get_hidden_count(self, obj):
        if hasattr(obj, '_hidden_count'):
            return obj._hidden_count
        return obj.testcases.filter(is_sample=False).count()

    def get_total_submissions(self, obj):
        if hasattr(obj, '_total_subs'):
            return obj._total_subs
        return obj.submissions.count()

    def get_acceptance_rate(self, obj):
        total = self.get_total_submissions(obj)
        if total == 0:
            return None
        accepted = getattr(obj, '_accepted_subs', None)
        if accepted is None:
            accepted = obj.submissions.filter(status='Accepted').count()
        return round((accepted / total) * 100, 1)

    def get_is_solved(self, obj):
        solved_ids = self.context.get('solved_problem_ids')
        if solved_ids is not None:
            return obj.id in solved_ids
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.submissions.filter(user=request.user, status='Accepted').exists()
        return False


class ProblemDetailSerializer(ProblemListSerializer):
    sample_testcases = serializers.SerializerMethodField()
    hidden_testcase_count = serializers.SerializerMethodField()
    starter_code = serializers.SerializerMethodField()
    supported_languages = serializers.SerializerMethodField()

    class Meta(ProblemListSerializer.Meta):
        fields = ProblemListSerializer.Meta.fields + [
            'description',
            'input_format',
            'output_format',
            'constraints',
            'hints',
            'starter_code',
            'sample_testcases',
            'hidden_testcase_count',
            'supported_languages',
        ]

    def get_sample_testcases(self, obj):
        samples = obj.testcases.filter(is_sample=True).order_by('order', 'id')
        return SampleTestCaseSerializer(samples, many=True).data

    def get_hidden_testcase_count(self, obj):
        return obj.testcases.filter(is_sample=False).count()

    def get_starter_code(self, obj):
        return {
            'cpp': obj.starter_code_cpp,
            'python': obj.starter_code_python,
            'java': obj.starter_code_java,
            'javascript': obj.starter_code_js,
        }

    def get_supported_languages(self, obj):
        return get_supported_languages()


class SubmissionSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True, allow_null=True)

    class Meta:
        model = Submission
        fields = [
            'id',
            'username',
            'language',
            'status',
            'passed_testcases',
            'total_testcases',
            'runtime_ms',
            'error_output',
            'code',
            'created_at',
        ]


class CodeExecutionRequestSerializer(serializers.Serializer):
    language = serializers.ChoiceField(choices=['cpp', 'python', 'java', 'javascript'])
    code = serializers.CharField(allow_blank=False, trim_whitespace=False)
    custom_input = serializers.CharField(required=False, allow_blank=True, allow_null=True, trim_whitespace=False)
