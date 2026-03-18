"""Endpoint definitions for the operator coverage app."""

from django.urls import path
from . import views

urlpatterns = [
    path('', views.get_operator_coverage, name='get_operator_coverage'),
]
