from django.shortcuts import get_object_or_404
from rest_framework.generics import ListAPIView, RetrieveUpdateAPIView
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django.db.models import Prefetch
from getting_started.models import LessonCompletion, Topic, SubTopic, Level
from .serializers import LevelSerializer, SubTopicContentSerializer


class ProgressView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        completed = LessonCompletion.objects.filter(user=request.user).values_list('lesson_id', flat=True)
        return Response(list(completed), headers={'Cache-Control': 'private, no-store'})


class LessonCompletionView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, subtopic_id):
        lesson = get_object_or_404(SubTopic, pk=subtopic_id)
        LessonCompletion.objects.get_or_create(user=request.user, lesson=lesson)
        return Response(status=204)

    def delete(self, request, subtopic_id):
        LessonCompletion.objects.filter(user=request.user, lesson_id=subtopic_id).delete()
        return Response(status=204)


class LearningContentsPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 100


class TopicListAPIView(ListAPIView):
    queryset = Level.objects.all().order_by('Number')
    permission_classes = (IsAuthenticatedOrReadOnly,)
    serializer_class = LevelSerializer
    pagination_class = LearningContentsPagination

    def get_queryset(self):
        level = self.request.query_params.get('level', None)
        qs = Level.objects.all().order_by('Number').prefetch_related(
            Prefetch('topic_set', queryset=Topic.objects.all().order_by('id')),
            Prefetch('topic_set__subtopic_set', queryset=SubTopic.objects.all().order_by('id')),
        )
        if level is not None and str(level).isdigit():
            qs = qs.filter(Number=int(level))
        return qs


class SubTopicRetrieveAPIView(RetrieveUpdateAPIView):
    queryset = SubTopic.objects.select_related('topic', 'level').all()
    serializer_class = SubTopicContentSerializer
    permission_classes = (IsAuthenticatedOrReadOnly,)
    lookup_field = 'id'
    lookup_url_kwarg = 'subtopic_id'

    def get_queryset(self):
        return super().get_queryset()
