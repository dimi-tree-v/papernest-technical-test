"""
Management command to load operator tower data from a CSV file into related CoverageArea and Operator models.
"""

import csv
import os
from django.core.management.base import BaseCommand, CommandError
from django.contrib.gis.geos import Point, Polygon
from operator_coverage.models import Operator, CoverageArea, TECHNOLOGY_RADIUS


DEFAULT_CSV_DELIMITER = ","
DEFAULT_CSV_PATH = "operator_coverage/data/2018-01-sites-mobiles-2g-3g-4g-france-metropolitaine-l93-ver2-1-.csv"


def build_coverage_polygon(x: float, y: float, radius_metres: int) -> Polygon:
    """
    x, y are in meters in Web Mercator (EPSG:3857) projection,
    which allows for accurate buffering in metres.
    """
    point = Point(x, y, srid=3857)
    buffered = point.buffer(radius_metres)
    # Buffer directly in 3857 for accurate metre-based radius,
    # then transform to 4326 for storage.
    buffered.srid = 3857
    buffered.transform(4326)
    return buffered


class Command(BaseCommand):
    """
    Command use to load coverage data from the provided CSV file.
    It reads each row, extracts operator and tower information and loads it into the database models.

    In case we want to specify a different path or
    delimiter in the future, we could add command-line options for those.
    """

    help = "Loads operator coverage from 018-01-sites-mobiles-2g-3g-4g-france-metropolitaine-l93-ver2-1-.csv"

    BATCH_SIZE = 1_000

    def handle(self, *args, **options) -> None:
        csv_path = DEFAULT_CSV_PATH

        if not os.path.exists(csv_path):
            raise CommandError(f"File not found: {csv_path}")

        # Clear existing data to avoid duplicates on multiple runs
        self.stdout.write("Clearing existing coverage data...")
        CoverageArea.objects.all().delete()
        Operator.objects.all().delete()
        self.stdout.write(self.style.WARNING("Cleared.\n"))

        # ----------------------------------------------------------
        # Pass 1: pre-create all operators in one shot so we never
        # hit the DB inside the main loop
        # ----------------------------------------------------------
        self.stdout.write("Reading operators from CSV...")
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter=DEFAULT_CSV_DELIMITER)
            operator_names = {row["Operateur"].strip() for row in reader}

        Operator.objects.bulk_create([
            Operator(name=name) for name in operator_names
        ])
        # Build an in-memory name → Operator lookup
        operator_map = {op.name: op for op in Operator.objects.all()}
        self.stdout.write(self.style.SUCCESS(f"  {len(operator_map)} operators created.\n"))

        # ----------------------------------------------------------
        # Pass 2: iterate rows, build CoverageArea objects, flush
        # to DB every BATCH_SIZE records
        # ----------------------------------------------------------
        self.stdout.write("Building coverage zones...")
        batch = []
        created_zones = 0
        skipped_zones = 0
        errors = []
        seen = set()  # To track seen (operator, x, y, technology) combinations for deduplication

        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter=DEFAULT_CSV_DELIMITER)

            for row_num, row in enumerate(reader, start=2):
                try:
                    operator_name = row["Operateur"].strip()
                    x = float(row["x"])
                    y = float(row["y"])
                    technologies = {
                        "2G": row["2G"].strip() == "1",
                        "3G": row["3G"].strip() == "1",
                        "4G": row["4G"].strip() == "1",
                    }
                except (KeyError, ValueError) as e:
                    errors.append(f"Row {row_num}: bad data — {e}")
                    continue

                operator = operator_map[operator_name]
                tower_position = Point(x, y, srid=3857).transform(4326, clone=True)

                for technology, is_active in technologies.items():
                    if not is_active:
                        skipped_zones += 1
                        continue
                    
                    # Check duplicate rows before attempting to create database records,
                    # to avoid hitting unique constraints and to minimize DB operations.
                    dedup_key = (operator_name, x, y, technology)
                    if dedup_key in seen:
                        skipped_zones += 1
                        continue
                    seen.add(dedup_key)

                    try:
                        boundary = build_coverage_polygon(
                            x, y,
                            TECHNOLOGY_RADIUS[technology]
                        )
                        batch.append(CoverageArea(
                            operator=operator,
                            technology=technology,
                            tower_position=tower_position,
                            boundary=boundary,
                        ))
                        created_zones += 1

                    except Exception as e:
                        errors.append(f"Row {row_num} ({technology}): {e}")

                # Flush batch to DB every BATCH_SIZE records
                if len(batch) >= self.BATCH_SIZE:
                    CoverageArea.objects.bulk_create(batch)
                    batch.clear()
                    self.stdout.write(f"  {created_zones} zones written...", ending="\r")
                    self.stdout.flush()

        # Final flush for any remainder
        if batch:
            CoverageArea.objects.bulk_create(batch)

        # Summary
        self.stdout.write("\n" + "—" * 40)
        self.stdout.write(self.style.SUCCESS(f"Operators created : {len(operator_map)}"))
        self.stdout.write(self.style.SUCCESS(f"Zones created     : {created_zones}"))
        self.stdout.write(self.style.WARNING(f"Zones skipped     : {skipped_zones} (inactive technologies)"))

        if errors:
            self.stdout.write(self.style.ERROR(f"\nErrors ({len(errors)}):"))
            for err in errors:
                self.stdout.write(self.style.ERROR(f"  {err}"))
