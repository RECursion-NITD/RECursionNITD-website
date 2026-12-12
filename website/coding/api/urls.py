from django.urls import path
from .views import (
    AdminGenerateTestcasesAPIView,
    AdminProblemDetailAPIView,
    AdminProblemListCreateAPIView,
    ProblemListAPIView,
    ProblemDetailAPIView,
    ProblemRunAPIView,
    ProblemSubmitAPIView,
    ProblemSubmissionsAPIView,
    SupportedLanguagesAPIView,
)

app_name = 'coding_api'

urlpatterns = [
    path('languages/', SupportedLanguagesAPIView.as_view(), name='supported_languages'),
    path('problems/', ProblemListAPIView.as_view(), name='problem_list'),
    path('problems/<slug:slug>/', ProblemDetailAPIView.as_view(), name='problem_detail'),
    path('problems/<slug:slug>/run/', ProblemRunAPIView.as_view(), name='problem_run'),
    path('problems/<slug:slug>/submit/', ProblemSubmitAPIView.as_view(), name='problem_submit'),
    path('problems/<slug:slug>/submissions/', ProblemSubmissionsAPIView.as_view(), name='problem_submissions'),
    path('admin/problems/', AdminProblemListCreateAPIView.as_view(), name='admin_problem_list_create'),
    path('admin/problems/<slug:slug>/', AdminProblemDetailAPIView.as_view(), name='admin_problem_detail'),
    path('admin/generate-testcases/', AdminGenerateTestcasesAPIView.as_view(), name='admin_generate_testcases'),
]
