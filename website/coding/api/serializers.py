from django.db import transaction
from django.utils.text import slugify
from rest_framework import serializers
from coding.models import Problem, TestCase, Submission
from coding.services.runner import get_supported_languages
from getting_started.models import Level, SubTopic, Topic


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


class AdminTestCaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = TestCase
        fields = ['id', 'input_data', 'expected_output', 'explanation', 'is_sample', 'order']


class AdminProblemListSerializer(ProblemListSerializer):
    class Meta(ProblemListSerializer.Meta):
        fields = ProblemListSerializer.Meta.fields + ['is_published']


class AdminTestCaseInputSerializer(serializers.Serializer):
    input_data = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)
    expected_output = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)
    explanation = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)


class AdminGenerateTestcasesSerializer(serializers.Serializer):
    solution_language = serializers.ChoiceField(choices=['cpp', 'python', 'java', 'javascript'])
    solution_code = serializers.CharField(allow_blank=False, trim_whitespace=False)
    generator_code = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)
    count = serializers.IntegerField(min_value=1, max_value=30, required=False, default=5)
    inputs = serializers.ListField(
        child=serializers.CharField(allow_blank=True, trim_whitespace=False),
        required=False,
        allow_empty=True,
    )
    time_limit_ms = serializers.IntegerField(min_value=250, max_value=10000, required=False, default=2000)

    def validate(self, attrs):
        inputs = attrs.get('inputs') or []
        generator_code = (attrs.get('generator_code') or '').strip()
        if not inputs and not generator_code:
            raise serializers.ValidationError(
                'Provide either a Python generator script or at least one batch input.'
            )
        return attrs


class AdminProblemDetailSerializer(ProblemDetailSerializer):
    hidden_testcases = serializers.SerializerMethodField()

    class Meta(ProblemDetailSerializer.Meta):
        fields = ProblemDetailSerializer.Meta.fields + [
            'is_published',
            'hidden_testcases',
        ]

    def get_hidden_testcases(self, obj):
        hidden = obj.testcases.filter(is_sample=False).order_by('order', 'id')
        return AdminTestCaseSerializer(hidden, many=True).data


class AdminProblemWriteSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    slug = serializers.SlugField(max_length=220, required=False, allow_blank=True, default='')
    difficulty = serializers.ChoiceField(choices=['Easy', 'Medium', 'Hard'], default='Easy')

    level_id = serializers.IntegerField(required=False, allow_null=True)
    topic_id = serializers.IntegerField(required=False, allow_null=True)
    subtopic_id = serializers.IntegerField(required=False, allow_null=True)
    new_topic_title = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')
    new_subtopic_title = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')

    order = serializers.IntegerField(min_value=0, required=False, default=0)
    is_published = serializers.BooleanField(required=False, default=True)

    description = serializers.CharField(allow_blank=False, trim_whitespace=False)
    input_format = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)
    output_format = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)
    constraints = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)
    hints = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)

    time_limit_ms = serializers.IntegerField(min_value=250, max_value=10000, required=False, default=2000)
    memory_limit_mb = serializers.IntegerField(min_value=16, max_value=1024, required=False, default=256)

    starter_code_cpp = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)
    starter_code_python = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)
    starter_code_java = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)
    starter_code_js = serializers.CharField(required=False, allow_blank=True, default='', trim_whitespace=False)

    sample_testcases = AdminTestCaseInputSerializer(many=True, required=False)
    hidden_testcases = AdminTestCaseInputSerializer(many=True, required=False)

    def _build_unique_slug(self, base_slug, exclude_pk=None):
        candidate = base_slug or 'problem'
        qs = Problem.objects.all()
        if exclude_pk is not None:
            qs = qs.exclude(pk=exclude_pk)
        if not qs.filter(slug=candidate).exists():
            return candidate
        idx = 2
        while qs.filter(slug=f'{candidate}-{idx}').exists():
            idx += 1
        return f'{candidate}-{idx}'

    def validate(self, attrs):
        level_id = attrs.get('level_id')
        topic_id = attrs.get('topic_id')
        subtopic_id = attrs.get('subtopic_id')
        new_topic_title = (attrs.get('new_topic_title') or '').strip()
        new_subtopic_title = (attrs.get('new_subtopic_title') or '').strip()

        level = None
        topic = None
        subtopic = None

        if level_id is not None:
            level = Level.objects.filter(Number=level_id).first()
            if level is None:
                raise serializers.ValidationError({'level_id': 'Selected level/module does not exist.'})
        elif self.instance is not None and 'level_id' not in self.initial_data:
            level = self.instance.level

        if topic_id is not None:
            topic = Topic.objects.select_related('level').filter(pk=topic_id).first()
            if topic is None:
                raise serializers.ValidationError({'topic_id': 'Selected category/topic does not exist.'})
            if level is not None and topic.level_id is not None and topic.level_id != level.Number:
                raise serializers.ValidationError({'topic_id': 'Selected topic does not belong to the chosen level.'})
            if level is None:
                level = topic.level

        if subtopic_id is not None:
            subtopic = SubTopic.objects.select_related('topic', 'level').filter(pk=subtopic_id).first()
            if subtopic is None:
                raise serializers.ValidationError({'subtopic_id': 'Selected subtopic does not exist.'})
            if topic is not None and subtopic.topic_id is not None and subtopic.topic_id != topic.id:
                raise serializers.ValidationError({'subtopic_id': 'Selected subtopic does not belong to the chosen topic.'})
            if topic is None:
                topic = subtopic.topic
            if level is None:
                level = subtopic.level or (topic.level if topic else None)

        if new_topic_title and level is None:
            raise serializers.ValidationError({'level_id': 'Please select a Level before creating a new Topic/Category.'})
        if new_subtopic_title and topic is None and not new_topic_title:
            raise serializers.ValidationError({'topic_id': 'Please select or create a Topic before creating a new SubTopic.'})

        # On creation, require at least one sample testcase (like Codeforces examples)
        if self.instance is None:
            samples = attrs.get('sample_testcases') or []
            if not samples:
                raise serializers.ValidationError({'sample_testcases': 'Add at least one example testcase.'})

        # Validate custom slug uniqueness if explicitly given
        raw_slug = (attrs.get('slug') or '').strip()
        if raw_slug:
            clean_slug = slugify(raw_slug)
            if not clean_slug:
                raise serializers.ValidationError({'slug': 'Slug must contain alphanumeric characters.'})
            qs = Problem.objects.filter(slug=clean_slug)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({'slug': f'A problem with slug "{clean_slug}" already exists.'})
            attrs['_resolved_slug'] = clean_slug
        elif self.instance is None:
            attrs['_resolved_slug'] = self._build_unique_slug(slugify(attrs['title']))

        attrs['_resolved_level'] = level
        attrs['_resolved_topic'] = topic
        attrs['_resolved_subtopic'] = subtopic
        attrs['_new_topic_title'] = new_topic_title
        attrs['_new_subtopic_title'] = new_subtopic_title
        return attrs

    def _resolve_categories(self, validated_data):
        level = validated_data.pop('_resolved_level', None)
        topic = validated_data.pop('_resolved_topic', None)
        subtopic = validated_data.pop('_resolved_subtopic', None)
        new_topic_title = validated_data.pop('_new_topic_title', '')
        new_subtopic_title = validated_data.pop('_new_subtopic_title', '')

        if new_topic_title and level is not None:
            topic, _ = Topic.objects.get_or_create(level=level, Topic_title=new_topic_title)
        if new_subtopic_title and topic is not None:
            subtopic, _ = SubTopic.objects.get_or_create(
                topic=topic,
                level=level or topic.level,
                sub_topic=new_subtopic_title,
            )
        return level, topic, subtopic

    def _replace_testcases(self, problem, sample_cases, hidden_cases):
        if sample_cases is not None:
            problem.testcases.filter(is_sample=True).delete()
            TestCase.objects.bulk_create([
                TestCase(
                    problem=problem,
                    input_data=tc.get('input_data', ''),
                    expected_output=tc.get('expected_output', ''),
                    explanation=tc.get('explanation', ''),
                    is_sample=True,
                    order=idx,
                )
                for idx, tc in enumerate(sample_cases, start=1)
            ])
        if hidden_cases is not None:
            problem.testcases.filter(is_sample=False).delete()
            TestCase.objects.bulk_create([
                TestCase(
                    problem=problem,
                    input_data=tc.get('input_data', ''),
                    expected_output=tc.get('expected_output', ''),
                    explanation='',
                    is_sample=False,
                    order=idx,
                )
                for idx, tc in enumerate(hidden_cases, start=1)
            ])

    @transaction.atomic
    def create(self, validated_data):
        sample_cases = validated_data.pop('sample_testcases', [])
        hidden_cases = validated_data.pop('hidden_testcases', [])
        resolved_slug = validated_data.pop('_resolved_slug')
        level, topic, subtopic = self._resolve_categories(validated_data)

        for key in ('level_id', 'topic_id', 'subtopic_id', 'new_topic_title', 'new_subtopic_title', 'slug'):
            validated_data.pop(key, None)

        problem = Problem.objects.create(
            slug=resolved_slug,
            level=level,
            topic=topic,
            subtopic=subtopic,
            **validated_data,
        )
        self._replace_testcases(problem, sample_cases, hidden_cases)
        return problem

    @transaction.atomic
    def update(self, instance, validated_data):
        sample_cases = validated_data.pop('sample_testcases', None)
        hidden_cases = validated_data.pop('hidden_testcases', None)
        resolved_slug = validated_data.pop('_resolved_slug', None)
        has_cat_fields = any(
            k in self.initial_data
            for k in ('level_id', 'topic_id', 'subtopic_id', 'new_topic_title', 'new_subtopic_title')
        )
        level, topic, subtopic = self._resolve_categories(validated_data)

        for key in ('level_id', 'topic_id', 'subtopic_id', 'new_topic_title', 'new_subtopic_title', 'slug'):
            validated_data.pop(key, None)

        if resolved_slug:
            instance.slug = resolved_slug
        if has_cat_fields:
            instance.level = level
            instance.topic = topic
            instance.subtopic = subtopic

        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()

        self._replace_testcases(instance, sample_cases, hidden_cases)
        return instance
