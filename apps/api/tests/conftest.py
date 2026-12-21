"""Test configuration. Runs before any test module imports the app.

Integration tests need TEST_DATABASE_URL: a TimescaleDB database they are allowed to wipe.
Without it they are skipped and only the unit tests run.
"""

import os

import pytest

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "")

if TEST_DATABASE_URL:
    # Never wipe a real database by mistake
    if not TEST_DATABASE_URL.rsplit("/", 1)[-1].endswith("_test"):
        raise RuntimeError("TEST_DATABASE_URL must point to a database whose name ends in _test")
    os.environ["DATABASE_URL"] = TEST_DATABASE_URL

os.environ.setdefault("DATABASE_NULL_POOL", "true")
os.environ.setdefault("RUN_INGESTOR", "false")
os.environ.setdefault("SHIPMENTS", "5")


def pytest_collection_modifyitems(config, items):
    if TEST_DATABASE_URL:
        return
    skip = pytest.mark.skip(reason="set TEST_DATABASE_URL to run integration tests")
    for item in items:
        if "integration" in item.nodeid:
            item.add_marker(skip)
