from django.urls import path
from user_profile.views import activate
from .views import (
    LessonCompletionView,
    ProgressView,
    TopicListAPIView,
    SubTopicRetrieveAPIView,
)

app_name = 'getting_started_api'

urlpatterns = [
    path('progress/', ProgressView.as_view(), name='progress'),
    path('progress/<int:subtopic_id>/', LessonCompletionView.as_view(), name='lesson_completion'),
    path('contents/', TopicListAPIView.as_view(), name='getting_started'),
    path('<int:subtopic_id>/', SubTopicRetrieveAPIView.as_view(), name='subtopic_detail'),
]
