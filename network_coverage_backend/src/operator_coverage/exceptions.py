"""Custom exceptions for operator coverage app."""

from rest_framework.exceptions import APIException
from rest_framework import status


class DownstreamServiceError(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Downstream service is temporarily unavailable. Please try again shortly."
    default_code = "service_unavailable"
