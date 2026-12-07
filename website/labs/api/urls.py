from django.urls import path
from .views import (
    LabListAPIView,
    LabDetailAPIView,
    LabRunAPIView,
    LabCheckTaskAPIView,
    LabResetAPIView,
)

app_name = 'labs_api'

urlpatterns = [
    path('', LabListAPIView.as_view(), name='lab_list'),
    path('<slug:slug>/', LabDetailAPIView.as_view(), name='lab_detail'),
    path('<slug:slug>/run/', LabRunAPIView.as_view(), name='lab_run'),
    path('<slug:slug>/check/', LabCheckTaskAPIView.as_view(), name='lab_check'),
    path('<slug:slug>/reset/', LabResetAPIView.as_view(), name='lab_reset'),
]
