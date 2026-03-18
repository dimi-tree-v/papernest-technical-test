"""Tests for the coverage area model."""

from django.test import TestCase
from django.contrib.gis.geos import Polygon
from operator_coverage.models import CoverageArea, Operator


class TestCoverageAreaModel(TestCase):
    """Test the CoverageArea model."""

    def setUp(self) -> None:
        """Setup test objects for testing CoverageArea model."""
        # Future improvement: Add fixture classes for operator and coverage area models
        self.operator = Operator.objects.create(name="Test Operator")
        self.coverage_area = CoverageArea.objects.create(
            boundary=Polygon(((0, 0), (1, 0), (1, 1), (0, 1), (0, 0))),
            tower_position="POINT(0 0)",
            technology=CoverageArea.Technology.FOUR_G,
            operator=self.operator,
        )
        return super().setUp()

    def test__str__(self) -> None:
        """Test string representation of coverage area."""
        self.assertEqual(
            str(self.coverage_area),
            f"Coverage for {self.operator.name} 4G tower at"
            f" {self.coverage_area.tower_position_display}"
        )
