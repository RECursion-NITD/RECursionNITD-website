from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from labs.models import Lab, LabSession, LabTask
from labs.services.sql_engine import execute_sql, get_schema_overview, validate_sql_task
from labs.services.terminal_engine import (
    init_terminal_state,
    run_terminal_command,
    validate_terminal_task,
)
from .serializers import LabDetailSerializer, LabListSerializer


def _get_session_key(request):
    return (
        request.headers.get('X-Lab-Session')
        or request.query_params.get('session_key')
        or (request.data.get('session_key') if isinstance(request.data, dict) else '')
        or ''
    )[:64]


def _get_or_create_session(request, lab):
    anon_key = _get_session_key(request)
    if request.user and request.user.is_authenticated:
        session = LabSession.objects.filter(user=request.user, lab=lab).first()
        if not session and anon_key:
            # Promote anonymous progress if user logs in
            session = LabSession.objects.filter(user__isnull=True, anon_key=anon_key, lab=lab).first()
            if session:
                session.user = request.user
                session.save(update_fields=['user'])
        if not session:
            session = LabSession.objects.create(
                user=request.user,
                anon_key=anon_key,
                lab=lab,
                state_json=init_terminal_state(lab) if lab.lab_type == 'terminal' else {},
                completed_task_ids=[],
            )
        return session

    if anon_key:
        session, created = LabSession.objects.get_or_create(
            user=None,
            anon_key=anon_key,
            lab=lab,
            defaults={
                'state_json': init_terminal_state(lab) if lab.lab_type == 'terminal' else {},
                'completed_task_ids': [],
            },
        )
        return session

    # Fallback ephemeral session (not saved if no key/auth)
    return LabSession(
        lab=lab,
        state_json=init_terminal_state(lab) if lab.lab_type == 'terminal' else {},
        completed_task_ids=[],
    )


def _public_terminal_snapshot(state):
    return {
        'cwd': state.get('cwd', '/home/coder'),
        'files': sorted(state.get('files', {}).keys()),
        'processes': state.get('processes', []),
        'sockets': state.get('sockets', []),
        'git': {
            'initialized': bool(state.get('git', {}).get('initialized')),
            'head': state.get('git', {}).get('head'),
            'branches': list(state.get('git', {}).get('branches', {}).keys()),
            'commit_count': len(state.get('git', {}).get('commit_order', [])),
        } if state.get('git') else None,
    }


class LabListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        qs = (
            Lab.objects.filter(is_published=True)
            .select_related('level', 'topic', 'subtopic')
            .annotate(_tasks_count=Count('tasks', distinct=True))
            .order_by('order', 'id')
        )

        category = request.query_params.get('category', '').strip()
        lab_type = request.query_params.get('type', '').strip()
        search = request.query_params.get('search', '').strip().lower()

        if category and category.lower() != 'all':
            qs = qs.filter(category__iexact=category)
        if lab_type and lab_type.lower() != 'all':
            qs = qs.filter(lab_type__iexact=lab_type)

        labs = list(qs)
        if search:
            labs = [
                lb for lb in labs
                if search in lb.title.lower()
                or search in lb.summary.lower()
                or search in lb.category.lower()
            ]

        completed_map = {}
        anon_key = _get_session_key(request)
        if request.user and request.user.is_authenticated:
            for s in LabSession.objects.filter(user=request.user):
                completed_map[s.lab_id] = s.completed_task_ids or []
        elif anon_key:
            for s in LabSession.objects.filter(user__isnull=True, anon_key=anon_key):
                completed_map[s.lab_id] = s.completed_task_ids or []

        serializer = LabListSerializer(labs, many=True, context={'completed_map': completed_map})
        return Response({
            'count': len(serializer.data),
            'results': serializer.data,
        })


class LabDetailAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        lab = get_object_or_404(
            Lab.objects.select_related('level', 'topic', 'subtopic').prefetch_related('tasks'),
            slug=slug,
            is_published=True,
        )
        session = _get_or_create_session(request, lab)
        completed_ids = session.completed_task_ids or []

        data = LabDetailSerializer(
            lab, context={'completed_map': {lab.id: completed_ids}}
        ).data
        data['completed_task_ids'] = completed_ids

        if lab.lab_type == 'sql':
            data['schema_overview'] = get_schema_overview(lab)
        else:
            if not session.state_json:
                session.state_json = init_terminal_state(lab)
                if session.pk:
                    session.save(update_fields=['state_json'])
            data['terminal_snapshot'] = _public_terminal_snapshot(session.state_json)
        return Response(data)


class LabRunAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, slug):
        lab = get_object_or_404(Lab, slug=slug, is_published=True)

        if lab.lab_type == 'sql':
            query = request.data.get('query', '')
            res = execute_sql(lab, query)
            return Response(res, status=status.HTTP_200_OK)

        command = request.data.get('command', '')
        session = _get_or_create_session(request, lab)
        state = session.state_json or init_terminal_state(lab)
        res = run_terminal_command(state, command)
        session.state_json = state
        if session.pk:
            session.save(update_fields=['state_json', 'updated_at'])
        res['terminal_snapshot'] = _public_terminal_snapshot(state)
        return Response(res, status=status.HTTP_200_OK)


class LabCheckTaskAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, slug):
        lab = get_object_or_404(Lab, slug=slug, is_published=True)
        task_id = request.data.get('task_id')
        task = get_object_or_404(LabTask, id=task_id, lab=lab)
        session = _get_or_create_session(request, lab)

        if lab.lab_type == 'sql':
            query = request.data.get('query', '')
            check = validate_sql_task(lab, task, query)
        else:
            state = session.state_json or init_terminal_state(lab)
            check = validate_terminal_task(state, task)

        completed_ids = list(session.completed_task_ids or [])
        if check['passed'] and task.id not in completed_ids:
            completed_ids.append(task.id)
            session.completed_task_ids = completed_ids
            if session.pk:
                session.save(update_fields=['completed_task_ids', 'updated_at'])

        check['completed_task_ids'] = completed_ids
        return Response(check, status=status.HTTP_200_OK)


class LabResetAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, slug):
        lab = get_object_or_404(Lab, slug=slug, is_published=True)
        session = _get_or_create_session(request, lab)
        session.state_json = init_terminal_state(lab) if lab.lab_type == 'terminal' else {}
        if request.data.get('reset_progress'):
            session.completed_task_ids = []
        if session.pk:
            session.save()

        payload = {
            'reset': True,
            'completed_task_ids': session.completed_task_ids or [],
        }
        if lab.lab_type == 'terminal':
            payload['terminal_snapshot'] = _public_terminal_snapshot(session.state_json)
        return Response(payload, status=status.HTTP_200_OK)
