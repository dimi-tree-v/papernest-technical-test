"""Test operator model"""

from django.test import TestCase
from operator_coverage.models import Operator


class TestOperatorModel(TestCase):
    """Test the Operator model."""

    def setUp(self) -> None:
        """Setup objects for testing."""
        self.operator = Operator.objects.create(name="Test Operator")
        return super().setUp()

    def test__str__(self) -> None:
        """Test string representation of operator."""
        self.assertEqual(str(self.operator), "Test Operator")
