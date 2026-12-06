from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from coding.models import Problem, Submission
from coding.services.runner import evaluate_code, get_supported_languages
from .serializers import (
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
