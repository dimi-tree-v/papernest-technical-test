"""Utility functions for handling operator coverage logic."""

import asyncio
import logging

import httpx

from asgiref.sync import sync_to_async
from django.contrib.gis.geos import Point
from pydantic import ValidationError
from rest_framework import status


from operator_coverage.exceptions import DownstreamServiceError
from operator_coverage.models import ALL_TECHNOLOGIES, CoverageArea
from operator_coverage.schemas import AddressResponse


LOGGER = logging.getLogger(__name__)

GEOCODE_URL = "https://api-adresse.data.gouv.fr/search/?q={address}"


async def get_multiple_address_geocodes(addresses: list[str]) -> list[dict]:
    """Get the lat,lngs for list of addresses."""
    async with httpx.AsyncClient(timeout=10) as client:
        tasks = [get_address_geocodes(client, addr) for addr in addresses]
        return await asyncio.gather(*tasks)


async def get_address_geocodes(client: httpx.AsyncClient, address: str) -> dict:
    """Make individual call to the French Geocoding API to get coordinates for a given address."""
    try:
        response = await client.get(url=GEOCODE_URL.format(address=str(address)))
        response.raise_for_status()
    except httpx.HTTPStatusError as err:
        # Common error caught in practice
        if err.response.status_code == status.HTTP_504_GATEWAY_TIMEOUT:
            LOGGER.error(f"Geocoding service returned 504.")
        else:
            LOGGER.error(
                f"Geocoding service returned {err.response.status_code}. "
                f"Response: {err.response.text}"
            )
        raise DownstreamServiceError() from err 

    # Ensure data returned is valid and we can process address geocodes.
    try:
        address_data = AddressResponse.model_validate(response.json())
    except ValidationError:  # Improve
        LOGGER.warning(
            f"Unable to return any geocodes for {address}. "
            "Unexpected response format from geocoding API."
            f"Response: {response.text} "
        )
        return {"address": address, "latitude": None, "longitude": None}

    # Based on testing, informed assumption that the
    # first object returned is the most relevant based on 'score'
    feature = address_data.features[0]
    lon, lat = feature.geometry.coordinates
    return {"address": address, "latitude": lat, "longitude": lon}


@sync_to_async
def get_coverage_data_for_point(lon: float, lat: float, address: str) -> dict[str, dict[str, bool]]:
    """Get the coverage data for a given point."""
    point = Point(lon, lat, srid=4326)
    coverage_data = (
        CoverageArea.objects.filter(boundary__intersects=point)
        .values("operator__name", "technology")
        .distinct()
    )
    if not coverage_data:
        LOGGER.warning(
            f"No coverage data found for address {address}, ({lon}, {lat})"
        )
        return {}
    return format_coverage_data(coverage_data)


def format_coverage_data(coverage_data: list[dict]) -> dict[str, dict[str, bool]]:
    """Format data to be serialized and in the expected output format."""
    result = {}
    for row in coverage_data:
        operator = row["operator__name"]
        tech = row["technology"]
        result.setdefault(operator, set()).add(tech)

    # Return a boolean for each tech in ALL_TECHNOLOGIES for each operator
    return {
        operator: {t: t in techs for t in ALL_TECHNOLOGIES}
        for operator, techs in result.items()
    }
