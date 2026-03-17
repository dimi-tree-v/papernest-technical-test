"""Schemas for responses from external APIs."""

from pydantic import BaseModel

# These classes represent the structure of the response from the French geocoding API.
# Based on response testing and not 100% accurate to the API docs: https://data.geopf.fr/geocodage/openapi
# As the docs may be slightly out of date, and do not 100% reflect the actual response.


class Geometry(BaseModel):
    """Represent the geometry data structure of the geocoding API response."""

    type: str
    coordinates: list[float, float]  # [lon, lat]


class Properties(BaseModel):
    """
    Represent the properties data structure of the geocoding API response.
    Made most field optional, as they are not always present in the response and not required for our use case.
    """

    label: str | None = None
    score: float
    id: str | None = None
    banId: str | None = None
    name: str | None = None
    postcode: str | None = None
    city: str | None = None
    citycode: str | None = None
    street: str | None = None
    housenumber: str | None = None
    type: str | None = None
    importance: float | None = None
    label: str | None = None
    _type: str | None = None


class Feature(BaseModel):
    """Represent a single 'feature' in the geocoding API response."""

    type: str
    geometry: Geometry
    properties: Properties


class AddressResponse(BaseModel):
    """Represent the entire response from the French geocoding API."""

    type: str
    features: list[Feature]
    query: str
