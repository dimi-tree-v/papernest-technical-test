"""Tests for the views in the operator_coverage app."""

from django.test import TestCase
from django.urls import reverse
from django.test import AsyncClient


class GetOperatorCoverageTests(TestCase):
    """Tests for the get_operator_coverage view."""

    def setUp(self):
        """Setup data for testing."""
        self.client = AsyncClient()
        self.url = reverse("get_operator_coverage")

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
