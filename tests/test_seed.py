import random
import unittest
from unittest.mock import patch

import django
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError

if not settings.configured:
    settings.configure(
        DATABASES={
            "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}
        },
        INSTALLED_APPS=["heavy_water"],
    )
    django.setup()

from heavy_water.management.commands.heavy_water import Command  # noqa: E402


class SeedTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())

    def test_repeatable_across_runs_and_distinct_between_builders(self):
        samples = []

        class Builder:
            def __init__(self, **kwargs):
                pass

            def _heavy_water(self, **options):
                samples.append(random.random())  # noqa: S311
                return True

        builders = [("first", Builder), ("second", Builder)]
        before = random.getstate()
        with patch.object(Command, "_discover_builders", return_value=builders):
            call_command("heavy_water", "--seed", "0")
            call_command("heavy_water", seed=0)
        self.assertEqual(samples[:2], samples[2:])
        self.assertNotEqual(samples[0], samples[1])
        self.assertEqual(random.getstate(), before)

    def test_failure_restores_state(self):
        before = random.getstate()
        with patch.object(Command, "_build", return_value=["app.Broken"]):
            with self.assertRaises(CommandError):
                call_command("heavy_water", seed=12)
        self.assertEqual(random.getstate(), before)

    def test_no_seed_keeps_normal_random_progression(self):
        with patch.object(Command, "_build", return_value=[]):
            with patch.object(random, "seed") as seed:
                call_command("heavy_water")
        seed.assert_not_called()
