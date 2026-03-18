"""Serializers for operator coverage."""
from rest_framework import serializers


class AddressRequestSerializer(serializers.Serializer):
    """Serializer for address request consisting of list of addresses and respective ids."""

    addresses = serializers.ListField(child=serializers.CharField(max_length=100))


class CoverageResponseSerializer(serializers.Serializer):
    """Serializer for coverage response with address and operator coverage data."""

    address = serializers.CharField(max_length=500)
    coverage = serializers.DictField(
        child=serializers.DictField(
            child=serializers.BooleanField()
        ),
        allow_empty=True
    )
