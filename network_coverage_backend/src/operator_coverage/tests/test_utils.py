"""
Tests for utility functions in operator_coverage.
"""
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from asgiref.sync import async_to_sync
from django.contrib.gis.geos import Polygon
from django.test import TestCase

from operator_coverage.exceptions import DownstreamServiceError
from operator_coverage.models import CoverageArea, Operator
from operator_coverage.utils import (
    format_coverage_data,
    get_multiple_address_geocodes,
    get_coverage_data_for_point,
    get_address_geocodes
)


class GetMultipleAddressGeocodesTests(TestCase):
    """Tests for get_multiple_address_geocodes function."""

    def test_get_multiple_address_geocodes_calls_get_address_geocodes(self):
        """Test that get_multiple_address_geocodes calls get_address_geocodes for each address."""
        addresses = ["Paris", "Lyon"]
        expected_results = [
            {"address": "Paris", "latitude": 48.8566, "longitude": 2.3522},
            {"address": "Lyon", "latitude": 45.7640, "longitude": 4.8357}
        ]
        
        with patch("operator_coverage.utils.get_address_geocodes", new_callable=AsyncMock) as mock_geocode:
            mock_geocode.side_effect = expected_results
            
            result = async_to_sync(get_multiple_address_geocodes)(addresses)
            
            self.assertEqual(result, expected_results)
            self.assertEqual(mock_geocode.call_count, 2)

    def test_get_multiple_address_geocodes_multiple_addresses(self):
        """Test get_multiple_address_geocodes with multiple addresses."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "type": "FeatureCollection",
            "query": "Paris",
            "features": [{
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [2.3522, 48.8566]
            },
            "properties": {
                "label": "Paris",
                "score": 0.95,
                "id": "75056",
                "name": "Paris",
                "postcode": "75000",
                "city": "Paris",
                "citycode": "75056",
                "type": "municipality"
            }
            }]
        }
        
        with patch("operator_coverage.utils.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.get.return_value = mock_response
            mock_client_class.return_value = mock_client
            
            addresses = ["Paris", "Lyon"]
            result = async_to_sync(get_multiple_address_geocodes)(addresses)
            
            self.assertEqual(len(result), 2)
            # Ensure it was called for each address (ignoring the fact that its the same mock response)
            # Improved test would have different mock responses for each address
            self.assertEqual(mock_client.get.call_count, 2)


class GetAddressGeocodeTests(TestCase):
    """Tests for get_address_geocodes function."""

    def test_get_address_geocodes_success(self):
        """Test get_address_geocodes with a valid address."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "type": "FeatureCollection",
            "query": "Paris",
            "features": [{
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [2.3522, 48.8566]
                },
                "properties": {
                    "label": "Paris",
                    "score": 0.95,
                    "id": "75056",
                    "name": "Paris",
                    "postcode": "75000",
                    "city": "Paris",
                    "citycode": "75056",
                    "type": "municipality"
                }
            }]
        }
        
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        
        result = async_to_sync(get_address_geocodes)(mock_client, "Paris")
        
        self.assertEqual(result["address"], "Paris")
        self.assertEqual(result["latitude"], 48.8566)
        self.assertEqual(result["longitude"], 2.3522)
        mock_client.get.assert_called_once()

    def test_get_address_geocodes_http_error(self):
        """Test get_address_geocodes when HTTP request fails."""
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.HTTPError("Connection error")
        
        with self.assertRaises(httpx.HTTPError):
            async_to_sync(get_address_geocodes)(mock_client, "Paris")

    def test_get_address_geocodes_uses_first_feature(self):
        """Test get_address_geocodes uses the first feature when multiple are returned."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "type": "FeatureCollection",
            "query": "Paris",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [2.3522, 48.8566]
                    },
                    "properties": {
                        "label": "Paris",
                        "score": 0.95
                    }
                },
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [4.8357, 45.7640]
                    },
                    "properties": {
                        "label": "Lyon",
                        "score": 0.85
                    }
                }
            ]
        }
        
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        
        result = async_to_sync(get_address_geocodes)(mock_client, "Paris")
        
        self.assertEqual(result["latitude"], 48.8566)
        self.assertEqual(result["longitude"], 2.3522)

    def test_get_address_geocodes_unexpected_response(self):
        """Test get_address_geocodes with an unexpected response format."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"unexpected": "format"}
        
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        
        with self.assertLogs("operator_coverage.utils", level="WARNING") as log:
            result = async_to_sync(get_address_geocodes)(mock_client, "123 Rue de la Paix, Paris")
            self.assertEqual(result["latitude"], None)
            self.assertEqual(result["longitude"], None)
            self.assertEqual(result["address"], "123 Rue de la Paix, Paris")
            self.assertIn(
                "Unable to return any geocodes for 123 Rue de la Paix, Paris. "
                "Unexpected response format from geocoding API.",
                log.output[0]
            )

    def test_get_address_geocodes_http_504(self):
        """Test get_address_geocodes when geocoding service returns 504."""
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "504 Gateway Timeout", request=MagicMock(), response=MagicMock(status_code=504)
        )
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        with self.assertLogs("operator_coverage.utils", level="ERROR") as log:
            with self.assertRaises(DownstreamServiceError) as err:
                async_to_sync(get_address_geocodes)(mock_client, "Paris")

        self.assertIn(
            "Geocoding service returned 504.",
            log.output[0]
        )
        self.assertIn(
            "Downstream service is temporarily unavailable. Please try again shortly.",
            str(err.exception)
    )

    def test_get_address_geocodes_other_http_error(self):
        """Test get_address_geocodes when geocoding service returns an unexpected HTTP error."""
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "500 Internal Server Error", request=MagicMock(), response=MagicMock(status_code=500)
        )
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response

        
        with self.assertLogs("operator_coverage.utils", level="ERROR") as log:
            with self.assertRaises(DownstreamServiceError) as err:
                async_to_sync(get_address_geocodes)(mock_client, "Paris")

        self.assertIn(
            "Geocoding service returned 500. Response:",
            log.output[0]
        )
        self.assertIn(
            "Downstream service is temporarily unavailable. Please try again shortly.",
            str(err.exception)
    )


class FormatCoverageDataTests(TestCase):
    """Tests for format_coverage_data function."""

    def test_format_coverage_data_single_operator_single_technology(self):
        """Test format_coverage_data with a single operator and technology."""
        coverage_data = [
            {"operator__name": "Orange", "technology": "4G"}
        ]
        result = format_coverage_data(coverage_data)

        self.assertIn("Orange", result)
        self.assertEqual(len(result["Orange"]), 3) # Ensure all technologies are included
        self.assertTrue(result["Orange"]["4G"])
        self.assertFalse(result["Orange"]["2G"])
        self.assertFalse(result["Orange"]["3G"])

    def test_format_coverage_data_multiple_operators(self):
        """Test format_coverage_data with multiple operators."""
        coverage_data = [
            {"operator__name": "Orange", "technology": "4G"},
            {"operator__name": "SFR", "technology": "3G"}
        ]
        result = format_coverage_data(coverage_data)
        
        self.assertEqual(len(result), 2)  # The number of operators
        self.assertEqual(
            result,
            {
                "Orange": {"4G": True, "2G": False, "3G": False},
                "SFR": {"4G": False, "2G": False, "3G": True},
            }
        )

    def test_format_coverage_data_operator_multiple_technologies(self):
        """Test format_coverage_data with operator having multiple technologies."""
        coverage_data = [
            {"operator__name": "Orange", "technology": "4G"},
            {"operator__name": "Orange", "technology": "5G"}
        ]
        
        result = format_coverage_data(coverage_data)
        self.assertEqual(len(result["Orange"]), 3)

    def test_format_coverage_data_empty_rows(self):
        """Test format_coverage_data with empty rows."""
        coverage_data = []
        
        result = format_coverage_data(coverage_data)
        self.assertEqual(result, {})

    def test_format_coverage_data_all_technologies_included(self):
        """Test that all technologies are included in output even if not covered."""
        coverage_data = [
            {"operator__name": "Orange", "technology": "4G"}
        ]
        
        with patch("operator_coverage.utils.ALL_TECHNOLOGIES", ["4G", "5G", "3G", "2G"]):
            result = format_coverage_data(coverage_data)
            
            self.assertEqual(len(result["Orange"]), 4)
            technologies = list(result["Orange"].keys())
            self.assertEqual(set(technologies), {"4G", "5G", "3G", "2G"})


class GetCoverageDataForPointTests(TestCase):
    """Tests for get_coverage_data_for_point function."""

    def setUp(self):
        """Set up test data for CoverageArea."""
        # Create test operators
        self.orange = Operator.objects.create(name="Orange")
        self.sfr = Operator.objects.create(name="SFR")
        # Create test coverage areas
        self.coverage_area = CoverageArea.objects.create(
            boundary=Polygon((
                (2.34, 48.84),
                (2.37, 48.84),
                (2.37, 48.87),
                (2.34, 48.87),
                (2.34, 48.84),
            )),
            tower_position="POINT(0 0)",
            technology=CoverageArea.Technology.FOUR_G,
            operator=self.orange,
        )
        self.sfr_coverage_area = CoverageArea.objects.create(
            boundary=Polygon((
                (2.34, 48.84),
                (2.37, 48.84),
                (2.37, 48.87),
                (2.34, 48.87),
                (2.34, 48.84),
            )),
            tower_position="POINT(5.5 5.5)",
            technology=CoverageArea.Technology.TWO_G,
            operator=self.sfr,
        )

    def test_get_coverage_data_for_point_with_results(self):
        """Test get_coverage_data_for_point returns formatted coverage data."""
        result = async_to_sync(get_coverage_data_for_point)(2.3522, 48.8566, "123 Rue de la Paix, Paris")
        self.assertIn("Orange", result)
        self.assertIn("SFR", result)

    def test_get_coverage_data_for_point_no_results(self):
        """Test get_coverage_data_for_point with no coverage data."""
        with self.assertLogs("operator_coverage.utils", level="WARNING") as log:
            result = async_to_sync(get_coverage_data_for_point)(10.0, 10.0, "123 Rue de la Paix, Paris")
            self.assertEqual(result, {})
            self.assertIn("No coverage data found for address 123 Rue de la Paix, Paris, (10.0, 10.0)", log.output[0])
