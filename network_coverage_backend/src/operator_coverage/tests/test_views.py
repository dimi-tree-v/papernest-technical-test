"""Tests for the views in the operator_coverage app."""

import json
from unittest.mock import patch

from django.test import AsyncClient, TestCase
from django.urls import reverse

from operator_coverage.exceptions import DownstreamServiceError


class GetOperatorCoverageTests(TestCase):
    """Tests for the get_operator_coverage view."""

    def setUp(self):
        """Setup data for testing."""
        self.client = AsyncClient()
        self.url = reverse("get_operator_coverage_v1")

    async def test_get_method_not_allowed(self):
        """Test 405 returned for GET method."""
        response = await self.client.get(self.url)

        self.assertEqual(response.status_code, 405)
        self.assertJSONEqual(
            response.content,
            {"error": "Only POST method is allowed"}
        )

    async def test_put_method_not_allowed(self):
        """Test 405 returned for PUT method."""
        response = await self.client.put(self.url)

        self.assertEqual(response.status_code, 405)
        self.assertJSONEqual(
            response.content,
            {"error": "Only POST method is allowed"}
        )

    async def test_delete_method_not_allowed(self):
        """Test 405 returned for DELETE method."""
        response = await self.client.delete(self.url)

        self.assertEqual(response.status_code, 405)
        self.assertJSONEqual(
            response.content,
            {"error": "Only POST method is allowed"}
        )

    async def test_patch_method_not_allowed(self):
        """Test 405 returned for PATCH method."""
        response = await self.client.patch(self.url)

        self.assertEqual(response.status_code, 405)
        self.assertJSONEqual(
            response.content,
            {"error": "Only POST method is allowed"}
        )

    @patch('operator_coverage.views.get_multiple_address_geocodes')
    @patch('operator_coverage.views.get_coverage_data_for_point')
    async def test_post_with_valid_addresses(self, mock_coverage_point, mock_geocodes):
        """Test successful POST request with valid addresses."""
        # Mock the return values
        mock_geocodes.return_value = [
            {"address": "123 Rue de la Paix, Paris", "latitude": 40.7128, "longitude": -74.0060},
            {"address": "456 Avenue des Champs-Élysées, Lyon", "latitude": 40.7580, "longitude": -73.9855}
        ]
        mock_coverage_point.side_effect = [
            {"operator_1": {"4G": True, "3G": False, "2G": False}},
            {"operator_2": {"4G": False, "3G": True, "2G": False}},
        ]

        payload = {
            "addresses": [
                "123 Rue de la Paix, Paris",
                "456 Avenue des Champs-Élysées, Lyon",
            ]
        }
        response = await self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json(), list)
        self.assertEqual(
            response.json(),
            [
                {
                    'address': '123 Rue de la Paix, Paris',
                    'coverage': {'operator_1': {'4G': True, '3G': False, '2G': False}}
                },
                {
                    'address': '456 Avenue des Champs-Élysées, Lyon',
                    'coverage': {'operator_2': {'4G': False, '3G': True, '2G': False}},
                }
            ]
        )
        mock_geocodes.assert_called_once()
        self.assertEqual(mock_coverage_point.call_count, 2)

    async def test_post_with_invalid_serializer_data(self):
        """Test POST request with invalid serializer data."""
        payload = {
            "invalid_key": "some_value"
        }
        response = await self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("addresses", response.json())

    @patch('operator_coverage.views.get_multiple_address_geocodes')
    async def test_no_geocodes_found(self, mock_geocodes):
        """Test POST request when no geocodes are found for single address."""
        mock_geocodes.return_value = [{
            "address": "NonExistentAddress",
            "latitude": None,
            "longitude": None,
        }]

        payload = {
            "addresses": ["NonExistentAddress"]
        }
        response = await self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [{"address": "NonExistentAddress", "coverage": {}}]
        )

    @patch('operator_coverage.views.get_multiple_address_geocodes')
    @patch('operator_coverage.views.get_coverage_data_for_point')
    async def test_post_with_multiple_addresses_some_without_geocodes(self, mock_coverage_point, mock_geocodes):
        """Test successful POST request with a mix of addresses with and without geocode data."""
        # Mock the return values
        mock_geocodes.return_value = [
            {"address": "123 Rue de la Paix, Paris", "latitude": None, "longitude": None},
            {"address": "456 Avenue des Champs-Élysées, Lyon", "latitude": 40.7580, "longitude": -73.9855}
        ]
        mock_coverage_point.side_effect = [
            {"operator_2": {"4G": False, "3G": True, "2G": False}},
        ]

        payload = {
            "addresses": [
                "123 Rue de la Paix, Paris",
                "456 Avenue des Champs-Élysées, Lyon",
            ]
        }
        response = await self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json(), list)
        self.assertEqual(
            response.json(),
            [
                {
                    'address': '123 Rue de la Paix, Paris',
                    'coverage': {}
                },
                {
                    'address': '456 Avenue des Champs-Élysées, Lyon',
                    'coverage': {'operator_2': {'4G': False, '3G': True, '2G': False}},
                }
            ]
        )
        mock_geocodes.assert_called_once()
        self.assertEqual(mock_geocodes.call_count, 1)
        # Only called for the address with geocode data
        self.assertEqual(mock_coverage_point.call_count, 1)

    @patch('operator_coverage.views.get_multiple_address_geocodes')
    async def test_downstream_service_error_handling(self, mock_geocodes):
        """
        Test to handle the raising of a DownstreamServiceError from utils,
        and returning expected response.
        """
        mock_geocodes.side_effect = DownstreamServiceError

        payload = {
            "addresses": ["123 Rue de la Paix, Paris"]
        }
        response = await self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 503)
        self.assertJSONEqual(
            response.content,
            {
                "error": "The downstream geocoding service is temporarily unavailable."
                " Please try again shortly. If problem persists, contact customer support."
            }
        )
        mock_geocodes.assert_called_once_with(["123 Rue de la Paix, Paris"])
