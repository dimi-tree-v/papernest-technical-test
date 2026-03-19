"""Views for the operator coverage application."""
import json

from django.contrib.gis.geos import Point
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .exceptions import DownstreamServiceError
from .serializers import AddressRequestSerializer, CoverageResponseSerializer
from .utils import get_multiple_address_geocodes, get_coverage_data_for_point


@csrf_exempt
async def get_operator_coverage(request) -> JsonResponse:
    """View to get operator coverage for a list of addresses."""
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method is allowed"}, status=405)

    serializer = AddressRequestSerializer(data=json.loads(request.body))

    if serializer.is_valid():
        addresses = serializer.validated_data["addresses"]
        # Process the addresses to get coverage information
        coverage_data = []

        # Handle the case where the downstream geocoding service times out - something seen in practice.
        try:
            geocode_data = await get_multiple_address_geocodes(addresses)
        except DownstreamServiceError as err:
            return JsonResponse(
                {
                    "error": "The downstream geocoding service is temporarily unavailable."
                    " Please try again shortly. If problem persists, contact customer support."
                },
                status=err.status_code,
            )

        for geocode in geocode_data:
            # Add handling if if there was an missing geocoding data for that address
            if not geocode["latitude"] or not geocode["longitude"]:
                coverage_data.append({"address": geocode["address"], "coverage": {}})
                continue

            point = Point(geocode["longitude"], geocode["latitude"], srid=4326)
            coverage_info = await get_coverage_data_for_point(point.x, point.y, geocode["address"])
            coverage_data.append(
                {"address": geocode["address"], "coverage": coverage_info}
            )

        return JsonResponse(
            CoverageResponseSerializer(coverage_data, many=True).data, safe=False
        )

    if serializer.errors:
        return JsonResponse(serializer.errors, status=400)
