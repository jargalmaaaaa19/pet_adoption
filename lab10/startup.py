"""Test-first startup sequence for the Lab 10 command-line application."""

import unittest
from pathlib import Path
import sys

from lab10.cli import run_menu


def run_integration_tests(stream=None):
    """Discover and run the Lab 10 integration suite before the menu starts."""
    package_dir = Path(__file__).resolve().parent
    project_root = package_dir.parent
    suite = unittest.defaultTestLoader.discover(
        start_dir=str(package_dir / "tests"),
        pattern="test_*.py",
        top_level_dir=str(project_root),
    )
    result = unittest.TextTestRunner(stream=stream or sys.stdout, verbosity=2).run(suite)
    return result.wasSuccessful()


def run_application(test_runner=run_integration_tests, menu_runner=run_menu):
    """Open the main menu only when every integration test passes."""
    if not test_runner():
        return 1
    menu_runner()
    return 0
