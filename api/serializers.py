"""Request/response shapes for the visualizer's REST API."""

from __future__ import annotations

from rest_framework import serializers


class ParseRequestSerializer(serializers.Serializer):
    expression = serializers.CharField(allow_blank=False, trim_whitespace=True)


class MethodSummarySerializer(serializers.Serializer):
    name = serializers.CharField()
    required_inputs = serializers.ListField(child=serializers.CharField())
    bracketing = serializers.BooleanField()
    convergence_order = serializers.FloatField(allow_null=True)
    description = serializers.CharField()


class SolveRequestSerializer(serializers.Serializer):
    """Run a method to completion (or until it stops)."""
    expression = serializers.CharField(allow_blank=False, trim_whitespace=True)
    method = serializers.CharField()
    inputs = serializers.DictField(child=serializers.FloatField(), required=True)
    tolerance = serializers.FloatField(required=False, default=1e-6)
    max_iterations = serializers.IntegerField(required=False, default=100,
                                              min_value=1, max_value=10_000)


class StepRequestSerializer(serializers.Serializer):
    """Advance a method by one iteration."""
    expression = serializers.CharField(allow_blank=False, trim_whitespace=True)
    method = serializers.CharField()
    inputs = serializers.DictField(child=serializers.FloatField(), required=True)
    tolerance = serializers.FloatField(required=False, default=1e-6)
    max_iterations = serializers.IntegerField(required=False, default=100,
                                              min_value=1, max_value=10_000)


class SampleRequestSerializer(serializers.Serializer):
    """Return a sampled curve for plotting."""
    expression = serializers.CharField(allow_blank=False, trim_whitespace=True)
    x_min = serializers.FloatField()
    x_max = serializers.FloatField()
    points = serializers.IntegerField(required=False, default=400,
                                      min_value=2, max_value=10_000)
