"""The table the rate limiter counts in (D52).

Django documents `manage.py createcachetable` for this. It is a migration
instead so that it arrives with the `migrate` D35 already runs as an explicit
deployment step, rather than as a second command somebody has to remember —
and a step that has to be remembered is a step that will one day be skipped.

The columns are Django's own. `tests/common/test_cache.py` writes and reads a
value through the cache framework, so if Django ever changes the shape it
expects, that test fails rather than the rate limiter quietly not counting.
"""

from django.db import migrations


class Migration(migrations.Migration):
    initial = True

    dependencies: list[tuple[str, str]] = []

    operations = [
        migrations.RunSQL(
            sql="""
                CREATE TABLE cache_entry (
                    cache_key varchar(255) NOT NULL PRIMARY KEY,
                    value text NOT NULL,
                    expires timestamp with time zone NOT NULL
                );
                CREATE INDEX cache_entry_expires ON cache_entry (expires);
            """,
            reverse_sql="DROP TABLE cache_entry;",
        ),
    ]
