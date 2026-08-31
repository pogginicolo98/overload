"""The cache the rate limiter counts in (D52).

The table is created by hand-written DDL in a migration rather than by Django's
`createcachetable`, so these tests are what stops the two drifting apart: if
Django ever expects a different shape, the round trip below fails instead of the
limiter quietly not counting.
"""

import pytest
from django.conf import settings
from django.core.cache import cache
from django.db import connection

pytestmark = pytest.mark.django_db


def test_the_cache_is_the_database_one() -> None:
    """LocMemCache is a dictionary inside one process, and Gunicorn runs
    several. A limit counted there would be multiplied by the worker count and
    would change silently the day that count did — a limit that says one thing
    and does another, which is worse than an honestly loose one."""
    assert settings.CACHES["default"]["BACKEND"].endswith("db.DatabaseCache")


def test_a_value_written_to_the_cache_comes_back() -> None:
    """The plain round trip, which is what the throttle does twice per attempt."""
    cache.set("a-key", "a-value", timeout=60)

    assert cache.get("a-key") == "a-value"


def test_a_value_written_to_the_cache_is_a_row_in_postgresql() -> None:
    """The property D52 actually needs: the counter is in shared storage, so
    every worker sees the same one. Read with SQL rather than through the cache
    framework, because the framework would answer the same either way."""
    cache.set("another-key", "a-value", timeout=60)

    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM cache_entry")
        assert cursor.fetchone()[0] >= 1


def test_a_value_that_has_expired_is_gone() -> None:
    """A counter that never expired would turn a rate limit into a permanent
    ban after the first burst."""
    cache.set("brief", "a-value", timeout=0)

    assert cache.get("brief") is None
