"""Numbered SQL migrations, tracked with SQLite's ``PRAGMA user_version``.

Files live in ``migrations/`` next to this module and are named
``NNNN_slug.sql``, numbered from 0001 with no gaps. The database's
``user_version`` is the number of the last file applied. Opening a catalog
applies every newer file, in order, each in its own transaction together with
the ``user_version`` bump, so a failed file leaves the schema where it was.

To change the schema, add the next file. Never edit one that has shipped.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from importlib import resources

from tessera.core.errors import MigrationError

_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


@dataclass(frozen=True, slots=True)
class Migration:
    """One migration file.

    Attributes:
        version: The number in the file name.
        name: The file name.
        sql: The file's contents.
    """

    version: int
    name: str
    sql: str


def load_migrations() -> list[Migration]:
    """Read the packaged migration files, in version order.

    Returns:
        Every migration, versions 1..N with no gaps.

    Raises:
        MigrationError: If a file is misnamed, a number repeats or one is
            missing.
    """
    folder = resources.files("tessera.modules.catalog.helpers").joinpath("migrations")
    found: list[Migration] = []
    for entry in folder.iterdir():
        if not entry.name.endswith(".sql"):
            continue
        match = _NAME.match(entry.name)
        if match is None:
            raise MigrationError(f"migration file misnamed: {entry.name}")
        found.append(
            Migration(int(match.group(1)), entry.name, entry.read_text("utf-8"))
        )
    found.sort(key=lambda m: m.version)
    expected = list(range(1, len(found) + 1))
    if [m.version for m in found] != expected:
        names = [m.name for m in found]
        raise MigrationError(f"migrations must be numbered 1..N with no gaps: {names}")
    return found


def current_version(conn: sqlite3.Connection) -> int:
    """Return the database's ``user_version``."""
    row = conn.execute("PRAGMA user_version").fetchone()
    return int(row[0])


def apply_migrations(conn: sqlite3.Connection) -> int:
    """Bring ``conn``'s schema up to the newest packaged migration.

    ``conn`` must be in autocommit mode (``isolation_level=None``), because
    each migration manages its own transaction.

    Args:
        conn: An open connection to the catalog.

    Returns:
        The schema version after applying.

    Raises:
        MigrationError: If the database is newer than this package, or a
            migration fails. A failed migration is rolled back.
    """
    migrations = load_migrations()
    latest = migrations[-1].version if migrations else 0
    version = current_version(conn)
    if version > latest:
        raise MigrationError(
            f"catalog is at schema {version}, this tessera only knows up to {latest}; "
            "upgrade tessera"
        )
    for migration in migrations[version:]:
        script = (
            f"BEGIN;\n{migration.sql}\n"
            f"PRAGMA user_version = {migration.version};\nCOMMIT;"
        )
        try:
            conn.executescript(script)
        except sqlite3.Error as exc:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise MigrationError(f"{migration.name} failed: {exc}") from exc
    return current_version(conn)
