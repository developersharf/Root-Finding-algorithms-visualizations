"""URL routing for the API app."""

from django.urls import path

from api import views

app_name = "api"

urlpatterns = [
    path("methods/", views.list_methods, name="methods"),
    path("parse/", views.parse_expression_view, name="parse"),
    path("sample/", views.sample_curve_view, name="sample"),
    path("solve/", views.solve_view, name="solve"),
    path("step/", views.step_view, name="step"),
]
