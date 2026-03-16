"""Django command tests for load_coverage management command."""

from io import StringIO
import os
import tempfile
from django.test import TestCase
from django.core.management import call_command
from unittest.mock import patch
from operator_coverage.models import Operator, CoverageArea


TEST_SAMPLE_CSV = """Operateur,x,y,2G,3G,4G
Orange,102980,6847973,1,1,0
SFR,103113,6848661,1,0,1
"""


class LoadCoverageCommandTest(TestCase):
    """
    Test case for the load_coverage management command.
    
    In each command call kwargs stdout=StringIO(), stderr=StringIO(), verbosity=0 are passed to
    suppress command output during tests.
    """

    def setUp(self) -> None:
        """Write the sample CSV to a temp file"""
        self.tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False
        )
        self.tmp.write(TEST_SAMPLE_CSV)
        self.tmp.close()

    def tearDown(self) -> None:
        os.unlink(self.tmp.name)

    def test_creates_expected_operators(self) -> None:
        with patch("operator_coverage.management.commands.load_coverage.DEFAULT_CSV_PATH", self.tmp.name):
            call_command("load_coverage", stdout=StringIO(), stderr=StringIO(), verbosity=0)
        self.assertEqual(Operator.objects.count(), 2)

    def test_creates_expected_zones(self) -> None:
        with patch("operator_coverage.management.commands.load_coverage.DEFAULT_CSV_PATH", self.tmp.name):
            call_command("load_coverage", stdout=StringIO(), stderr=StringIO(), verbosity=0)
        # Orange: 2G + 3G = 2 zones, SFR: 2G + 4G = 2 zones
        self.assertEqual(CoverageArea.objects.count(), 4)

    def test_clear_flag_resets_data(self) -> None:
        with patch("operator_coverage.management.commands.load_coverage.DEFAULT_CSV_PATH", self.tmp.name):
            call_command("load_coverage", stdout=StringIO(), stderr=StringIO(), verbosity=0)
            call_command("load_coverage", stdout=StringIO(), stderr=StringIO(), verbosity=0)
        self.assertEqual(CoverageArea.objects.count(), 4)
