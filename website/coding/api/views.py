from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from coding.models import Problem, Submission
from coding.services.runner import (
    evaluate_code,
    generate_testcases_with_solution,
    get_supported_languages,
)
from getting_started.api.serializers import LevelSerializer
from getting_started.models import Level, SubTopic, Topic
from user_profile.utils_permissions import IsAdminRoleOrSuperuser
from .serializers import (
    AdminGenerateTestcasesSerializer,
    AdminProblemDetailSerializer,
    AdminProblemListSerializer,
    AdminProblemWriteSerializer,
    CodeExecutionRequestSerializer,
    ProblemDetailSerializer,
    ProblemListSerializer,
    SubmissionSerializer,
)


class ProblemListAPIView(APIView):
    """
    List all published coding problems with optional module/difficulty/search filters.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = (
            Problem.objects.filter(is_published=True)
            .select_related('level', 'topic', 'subtopic')
            .annotate(
                _sample_count=Count('testcases', filter=Q(testcases__is_sample=True), distinct=True),
                _hidden_count=Count('testcases', filter=Q(testcases__is_sample=False), distinct=True),
                _total_subs=Count('submissions', distinct=True),
                _accepted_subs=Count('submissions', filter=Q(submissions__status='Accepted'), distinct=True),
            )
            .order_by('level_id', 'order', 'id')
        )

        level_param = request.query_params.get('level')
        topic_param = request.query_params.get('topic')
        subtopic_param = request.query_params.get('subtopic')
        difficulty_param = request.query_params.get('difficulty')
        search_param = request.query_params.get('search', '').strip()
        status_param = request.query_params.get('status', '').strip().lower()

        if level_param is not None and level_param != '':
            queryset = queryset.filter(level_id=level_param)
        if topic_param:
            queryset = queryset.filter(topic_id=topic_param)
        if subtopic_param:
            queryset = queryset.filter(subtopic_id=subtopic_param)
        if difficulty_param and difficulty_param.lower() != 'all':
            queryset = queryset.filter(difficulty__iexact=difficulty_param)
        if search_param:
            queryset = queryset.filter(
                Q(title__icontains=search_param)
                | Q(topic__Topic_title__icontains=search_param)
                | Q(subtopic__sub_topic__icontains=search_param)
            )

        solved_ids = set()
        if request.user and request.user.is_authenticated:
            solved_ids = set(
                Submission.objects.filter(
                    user=request.user, status='Accepted'
                ).values_list('problem_id', flat=True)
            )

        problems = list(queryset)
        if status_param == 'solved':
            problems = [p for p in problems if p.id in solved_ids]
        elif status_param == 'unsolved':
            problems = [p for p in problems if p.id not in solved_ids]

        serializer = ProblemListSerializer(
            problems,
            many=True,
            context={'request': request, 'solved_problem_ids': solved_ids},
        )

        all_published = Problem.objects.filter(is_published=True)
        stats = {
            'total': all_published.count(),
            'easy': all_published.filter(difficulty='Easy').count(),
            'medium': all_published.filter(difficulty='Medium').count(),
            'hard': all_published.filter(difficulty='Hard').count(),
            'solved': len(solved_ids),
        }

        return Response({
            'count': len(serializer.data),
            'stats': stats,
            'supported_languages': get_supported_languages(),
            'results': serializer.data,
        })


class ProblemDetailAPIView(APIView):
    """Retrieve a single problem with sample testcases only (hidden testcases stay private)."""
    permission_classes = [AllowAny]

    def get(self, request, slug):
        problem = get_object_or_404(
            Problem.objects.select_related('level', 'topic', 'subtopic'),
            slug=slug,
            is_published=True,
        )
        serializer = ProblemDetailSerializer(problem, context={'request': request})
        return Response(serializer.data)


class ProblemRunAPIView(APIView):
    """Run code against example testcases or user-supplied custom input."""
    permission_classes = [AllowAny]

    def post(self, request, slug):
        problem = get_object_or_404(Problem, slug=slug, is_published=True)
        serializer = CodeExecutionRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        try:
            result = evaluate_code(
                problem=problem,
                language=data['language'],
                code=data['code'],
                mode='run',
                custom_input=data.get('custom_input'),
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(result, status=status.HTTP_200_OK)


class ProblemSubmitAPIView(APIView):
    """
    Submit code against all example + hidden testcases.
    Saves a Submission record when the user is authenticated.
    """
    permission_classes = [AllowAny]

    def post(self, request, slug):
        problem = get_object_or_404(Problem, slug=slug, is_published=True)
        serializer = CodeExecutionRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        try:
            result = evaluate_code(
                problem=problem,
                language=data['language'],
                code=data['code'],
                mode='submit',
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        saved = False
        submission_id = None
        if request.user and request.user.is_authenticated:
            sub = Submission.objects.create(
                user=request.user,
                problem=problem,
                language=data['language'],
                code=data['code'],
                status=result['status'],
                passed_testcases=result['passed_testcases'],
                total_testcases=result['total_testcases'],
                runtime_ms=result.get('runtime_ms'),
                error_output=result.get('compile_error', '')[:4000],
            )
            saved = True
            submission_id = sub.id

        result['saved'] = saved
        result['submission_id'] = submission_id
        return Response(result, status=status.HTTP_200_OK)


class ProblemSubmissionsAPIView(APIView):
    """List current authenticated user's submissions for a problem."""
    permission_classes = [AllowAny]

    def get(self, request, slug):
        problem = get_object_or_404(Problem, slug=slug, is_published=True)
        if not (request.user and request.user.is_authenticated):
            return Response({'authenticated': False, 'results': []})

        subs = Submission.objects.filter(
            user=request.user, problem=problem
        ).order_by('-created_at')[:25]
        return Response({
            'authenticated': True,
            'results': SubmissionSerializer(subs, many=True).data,
        })


class SupportedLanguagesAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'languages': get_supported_languages()})


class AdminProblemListCreateAPIView(APIView):
    """
    Admin-only endpoint to list all coding problems (including drafts),
    fetch curriculum categories, and upload a new Codeforces-style problem
    with example and hidden testcases.
    """
    permission_classes = [IsAdminRoleOrSuperuser]

    def get(self, request):
        problems = (
            Problem.objects.all()
            .select_related('level', 'topic', 'subtopic')
            .annotate(
                _sample_count=Count('testcases', filter=Q(testcases__is_sample=True), distinct=True),
                _hidden_count=Count('testcases', filter=Q(testcases__is_sample=False), distinct=True),
                _total_subs=Count('submissions', distinct=True),
                _accepted_subs=Count('submissions', filter=Q(submissions__status='Accepted'), distinct=True),
            )
            .order_by('level_id', 'order', 'id')
        )
        levels = (
            Level.objects.all()
            .order_by('Number')
            .prefetch_related('topic_set__subtopic_set')
        )
        return Response({
            'count': problems.count(),
            'results': AdminProblemListSerializer(problems, many=True, context={'request': request}).data,
            'categories': LevelSerializer(levels, many=True).data,
        })

    def post(self, request):
        serializer = AdminProblemWriteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        problem = serializer.save()
        return Response(
            AdminProblemDetailSerializer(problem, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class AdminProblemDetailAPIView(APIView):
    """Admin-only endpoint to inspect (including hidden testcases), edit, or delete a problem."""
    permission_classes = [IsAdminRoleOrSuperuser]

    def get(self, request, slug):
        problem = get_object_or_404(
            Problem.objects.select_related('level', 'topic', 'subtopic'),
            slug=slug,
        )
        return Response(AdminProblemDetailSerializer(problem, context={'request': request}).data)

    def patch(self, request, slug):
        problem = get_object_or_404(Problem, slug=slug)
        serializer = AdminProblemWriteSerializer(instance=problem, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        updated = serializer.save()
        return Response(AdminProblemDetailSerializer(updated, context={'request': request}).data)

    def delete(self, request, slug):
        problem = get_object_or_404(Problem, slug=slug)
        problem.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminGenerateTestcasesAPIView(APIView):
    """
    Admin-only endpoint that generates hidden testcase inputs (via a Python
    generator script or batch input list) and runs a reference solution code
    to automatically produce expected outputs.
    """
    permission_classes = [IsAdminRoleOrSuperuser]

    def post(self, request):
        serializer = AdminGenerateTestcasesSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        try:
            result = generate_testcases_with_solution(
                solution_language=data['solution_language'],
                solution_code=data['solution_code'],
                generator_code=data.get('generator_code', ''),
                count=data.get('count', 5),
                inputs=data.get('inputs') or None,
                time_limit_ms=data.get('time_limit_ms', 2000),
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(result, status=status.HTTP_200_OK)
