"""Models defining the database structure for network coverage data."""

from django.contrib.gis.db import models as gis_models
from django.db import models

# Radius in meters for each technology type
TECHNOLOGY_RADIUS = {
    "2G": 30_000,
    "3G": 5_000,
    "4G": 10_000,
}
ALL_TECHNOLOGIES = set(TECHNOLOGY_RADIUS.keys())


class Operator(models.Model):
    """Model representing a network operator."""

    # Hashids could be used for id to improve security and obfuscation,
    # but for simplicity in all models I will continue with the default auto-incrementing integer primary key.
    name = models.CharField(max_length=100, unique=True)

    def __str__(self) -> str:
        return self.name


class CoverageArea(models.Model):
    """Model representing a coverage area for a specific technology and operator."""

    class Technology(models.TextChoices):
        TWO_G = "2G", "2G"
        THREE_G = "3G", "3G"
        FOUR_G = "4G", "4G"

    operator = models.ForeignKey(
        Operator, on_delete=models.CASCADE, related_name="coverage_areas"
    )
    technology = models.CharField(max_length=3, choices=Technology.choices)
    tower_position = gis_models.PointField(srid=4326)
    # Boundary represents the coverage area as a polygon,
    # which is calculated based on the tower position and technology radius.
    boundary = gis_models.PolygonField(srid=4326)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def tower_position_display(self) -> str:
        """Return the tower position as a string in "lat, long" format with 6 decimal places."""
        return f"{self.tower_position.y:.6f}, {self.tower_position.x:.6f}"

    class Meta:
        indexes = [gis_models.Index(fields=["boundary"])]
        constraints = [
            models.UniqueConstraint(
                fields=["operator", "technology", "tower_position"],
                name="unique_tower_technology",
            )
        ]

    def __str__(self) -> str:
        return f"Coverage for {self.operator.name} {self.technology} tower at {self.tower_position_display}"
