"""SQLite store for the progress tracker.

Deliberately stdlib-only. This tool sits beside the project, not inside it:
no virtualenv, no install, no dependency on anything ``backend/`` needs. It
must keep working on a day when the app does not.

Both the HTTP server and the CLI go through this module, so the GUI and the
agent are writing the same rows through the same code path.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "tracker.db"

#: A feature card's state. ``parked`` is deliberately not ``blocked``: parked
#: is a choice, blocked is a wall someone else built.
FEATURE_STATUSES = ("planned", "active", "blocked", "done", "parked")

#: A task row's state. ``doing`` exists so that "what was I in the middle of"
#: survives a session boundary, which is most of the point of this tool.
TASK_STATUSES = ("todo", "doing", "blocked", "done")

SCHEMA = """
CREATE TABLE IF NOT EXISTS features (
    id         INTEGER PRIMARY KEY,
    title      TEXT    NOT NULL,
    notes      TEXT    NOT NULL DEFAULT '',
    status     TEXT    NOT NULL DEFAULT 'planned',
    position   INTEGER NOT NULL,
    created_at TEXT    NOT NULL,
    updated_at TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
    id         INTEGER PRIMARY KEY,
    feature_id INTEGER NOT NULL REFERENCES features(id) ON DELETE CASCADE,
    title      TEXT    NOT NULL,
    notes      TEXT    NOT NULL DEFAULT '',
    status     TEXT    NOT NULL DEFAULT 'todo',
    position   INTEGER NOT NULL,
    created_at TEXT    NOT NULL,
    updated_at TEXT    NOT NULL,
    done_at    TEXT
);

CREATE INDEX IF NOT EXISTS tasks_by_feature ON tasks (feature_id, position);

CREATE TABLE IF NOT EXISTS activity (
    id    INTEGER PRIMARY KEY,
    at    TEXT NOT NULL,
    actor TEXT NOT NULL,
    what  TEXT NOT NULL
);
"""


class StoreError(ValueError):
    """A caller asked for something the board cannot do."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    """Open the board, creating it if this is the first run."""
    conn = sqlite3.connect(str(path or DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.executescript(SCHEMA)
    return conn


def log(conn: sqlite3.Connection, actor: str, what: str) -> None:
    conn.execute(
        "INSERT INTO activity (at, actor, what) VALUES (?, ?, ?)",
        (now(), actor, what),
    )


# --------------------------------------------------------------------------
# reading
# --------------------------------------------------------------------------


def board(conn: sqlite3.Connection) -> dict[str, Any]:
    """The whole board: features in sequence, each with its tasks in sequence."""
    features = [
        dict(r) for r in conn.execute("SELECT * FROM features ORDER BY position, id")
    ]
    tasks = [
        dict(r)
        for r in conn.execute("SELECT * FROM tasks ORDER BY feature_id, position, id")
    ]
    by_feature: dict[int, list[dict[str, Any]]] = {f["id"]: [] for f in features}
    for task in tasks:
        by_feature.setdefault(task["feature_id"], []).append(task)
    for feature in features:
        rows = by_feature.get(feature["id"], [])
        feature["tasks"] = rows
        feature["done_count"] = sum(1 for t in rows if t["status"] == "done")
        feature["task_count"] = len(rows)
    return {
        "features": features,
        "totals": {
            "features": len(features),
            "features_done": sum(1 for f in features if f["status"] == "done"),
            "tasks": len(tasks),
            "tasks_done": sum(1 for t in tasks if t["status"] == "done"),
            "tasks_doing": sum(1 for t in tasks if t["status"] == "doing"),
            "tasks_blocked": sum(1 for t in tasks if t["status"] == "blocked"),
        },
        "generated_at": now(),
    }


def activity(conn: sqlite3.Connection, limit: int = 30) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM activity ORDER BY id DESC LIMIT ?", (limit,)
        )
    ]


def get_feature(conn: sqlite3.Connection, feature_id: int) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM features WHERE id = ?", (feature_id,)).fetchone()
    if row is None:
        raise StoreError(f"no feature {feature_id}")
    return dict(row)


def get_task(conn: sqlite3.Connection, task_id: int) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise StoreError(f"no task {task_id}")
    return dict(row)


def resolve_feature(conn: sqlite3.Connection, needle: str | int) -> int:
    """Accept an id or a unique title substring.

    The CLI is typed by hand and by an agent that has the titles in front of
    it and not the ids, so both have to work.
    """
    text = str(needle).strip()
    if text.isdigit():
        return get_feature(conn, int(text))["id"]
    rows = conn.execute(
        "SELECT id, title FROM features WHERE lower(title) LIKE ? ORDER BY position",
        (f"%{text.lower()}%",),
    ).fetchall()
    if not rows:
        raise StoreError(f"no feature matching {text!r}")
    if len(rows) > 1:
        names = ", ".join(f"{r['id']}:{r['title']}" for r in rows)
        raise StoreError(f"{text!r} matches {len(rows)} features -- {names}")
    return int(rows[0]["id"])


def resolve_task(
    conn: sqlite3.Connection, needle: str | int, feature_id: int | None = None
) -> int:
    text = str(needle).strip()
    if text.isdigit():
        return get_task(conn, int(text))["id"]
    sql = "SELECT id, title FROM tasks WHERE lower(title) LIKE ?"
    args: list[Any] = [f"%{text.lower()}%"]
    if feature_id is not None:
        sql += " AND feature_id = ?"
        args.append(feature_id)
    rows = conn.execute(sql + " ORDER BY feature_id, position", args).fetchall()
    if not rows:
        raise StoreError(f"no task matching {text!r}")
    if len(rows) > 1:
        names = ", ".join(f"{r['id']}:{r['title']}" for r in rows)
        raise StoreError(f"{text!r} matches {len(rows)} tasks -- {names}")
    return int(rows[0]["id"])


# --------------------------------------------------------------------------
# writing
# --------------------------------------------------------------------------


def _next_position(conn: sqlite3.Connection, feature_id: int | None) -> int:
    if feature_id is None:
        row = conn.execute("SELECT MAX(position) AS m FROM features").fetchone()
    else:
        row = conn.execute(
            "SELECT MAX(position) AS m FROM tasks WHERE feature_id = ?", (feature_id,)
        ).fetchone()
    return int(row["m"] or 0) + 1


def add_feature(
    conn: sqlite3.Connection,
    title: str,
    notes: str = "",
    status: str = "planned",
    actor: str = "cli",
) -> dict[str, Any]:
    title = title.strip()
    if not title:
        raise StoreError("a feature needs a title")
    if status not in FEATURE_STATUSES:
        raise StoreError(f"status must be one of {', '.join(FEATURE_STATUSES)}")
    stamp = now()
    cur = conn.execute(
        "INSERT INTO features (title, notes, status, position, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (title, notes, status, _next_position(conn, None), stamp, stamp),
    )
    log(conn, actor, f"added feature {cur.lastrowid}: {title}")
    conn.commit()
    return get_feature(conn, int(cur.lastrowid))


def add_task(
    conn: sqlite3.Connection,
    feature_id: int,
    title: str,
    notes: str = "",
    status: str = "todo",
    actor: str = "cli",
) -> dict[str, Any]:
    title = title.strip()
    if not title:
        raise StoreError("a task needs a title")
    if status not in TASK_STATUSES:
        raise StoreError(f"status must be one of {', '.join(TASK_STATUSES)}")
    get_feature(conn, feature_id)
    stamp = now()
    cur = conn.execute(
        "INSERT INTO tasks"
        " (feature_id, title, notes, status, position, created_at, updated_at, done_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            feature_id,
            title,
            notes,
            status,
            _next_position(conn, feature_id),
            stamp,
            stamp,
            stamp if status == "done" else None,
        ),
    )
    log(conn, actor, f"added task {cur.lastrowid}: {title}")
    conn.commit()
    return get_task(conn, int(cur.lastrowid))


def update_feature(
    conn: sqlite3.Connection, feature_id: int, actor: str = "cli", **fields: Any
) -> dict[str, Any]:
    before = get_feature(conn, feature_id)
    sets: list[str] = []
    args: list[Any] = []
    described: list[str] = []
    for key in ("title", "notes", "status"):
        if fields.get(key) is None:
            continue
        value = fields[key]
        if key == "status" and value not in FEATURE_STATUSES:
            raise StoreError(f"status must be one of {', '.join(FEATURE_STATUSES)}")
        if key == "title":
            value = str(value).strip()
            if not value:
                raise StoreError("a feature needs a title")
        sets.append(f"{key} = ?")
        args.append(value)
        if before[key] != value:
            described.append(f"{key} {before[key]!r} -> {value!r}")
    if not sets:
        return before
    sets.append("updated_at = ?")
    args.extend([now(), feature_id])
    conn.execute(f"UPDATE features SET {', '.join(sets)} WHERE id = ?", args)
    if described:
        log(conn, actor, f"feature {feature_id}: " + "; ".join(described))
    conn.commit()
    return get_feature(conn, feature_id)


def update_task(
    conn: sqlite3.Connection, task_id: int, actor: str = "cli", **fields: Any
) -> dict[str, Any]:
    before = get_task(conn, task_id)
    sets: list[str] = []
    args: list[Any] = []
    described: list[str] = []
    for key in ("title", "notes", "status"):
        if fields.get(key) is None:
            continue
        value = fields[key]
        if key == "status" and value not in TASK_STATUSES:
            raise StoreError(f"status must be one of {', '.join(TASK_STATUSES)}")
        if key == "title":
            value = str(value).strip()
            if not value:
                raise StoreError("a task needs a title")
        sets.append(f"{key} = ?")
        args.append(value)
        if before[key] != value:
            described.append(f"{key} {before[key]!r} -> {value!r}")
    if fields.get("status") is not None:
        sets.append("done_at = ?")
        args.append(now() if fields["status"] == "done" else None)
    if not sets:
        return before
    sets.append("updated_at = ?")
    args.extend([now(), task_id])
    conn.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE id = ?", args)
    if described:
        log(conn, actor, f"task {task_id} ({before['title']}): " + "; ".join(described))
    conn.commit()
    return get_task(conn, task_id)


def move_task(
    conn: sqlite3.Connection, task_id: int, feature_id: int, actor: str = "cli"
) -> dict[str, Any]:
    """Move a task to another card, onto the end of its list."""
    task = get_task(conn, task_id)
    target = get_feature(conn, feature_id)
    if task["feature_id"] == feature_id:
        return task
    conn.execute(
        "UPDATE tasks SET feature_id = ?, position = ?, updated_at = ? WHERE id = ?",
        (feature_id, _next_position(conn, feature_id), now(), task_id),
    )
    log(conn, actor, f"moved task {task_id} ({task['title']}) to {target['title']}")
    conn.commit()
    return get_task(conn, task_id)


def reorder_features(
    conn: sqlite3.Connection, ids: list[int], actor: str = "cli"
) -> None:
    """Set the sequence of the cards. ``ids`` is the new order, front to back.

    Ids left out keep their relative order behind the ones listed, so a partial
    reorder from the CLI ("put 7 first") is a legal thing to send.
    """
    known = [
        int(r["id"])
        for r in conn.execute("SELECT id FROM features ORDER BY position, id")
    ]
    unknown = [i for i in ids if int(i) not in known]
    if unknown:
        raise StoreError(f"no such feature(s): {unknown}")
    ordered = list(dict.fromkeys(int(i) for i in ids))
    ordered += [i for i in known if i not in ordered]
    for position, feature_id in enumerate(ordered, start=1):
        conn.execute(
            "UPDATE features SET position = ? WHERE id = ?", (position, feature_id)
        )
    log(conn, actor, "reordered features: " + ", ".join(str(i) for i in ordered))
    conn.commit()


def reorder_tasks(
    conn: sqlite3.Connection, feature_id: int, ids: list[int], actor: str = "cli"
) -> None:
    get_feature(conn, feature_id)
    known = [
        int(r["id"])
        for r in conn.execute(
            "SELECT id FROM tasks WHERE feature_id = ? ORDER BY position, id",
            (feature_id,),
        )
    ]
    unknown = [i for i in ids if int(i) not in known]
    if unknown:
        raise StoreError(f"task(s) not on feature {feature_id}: {unknown}")
    ordered = list(dict.fromkeys(int(i) for i in ids))
    ordered += [i for i in known if i not in ordered]
    for position, task_id in enumerate(ordered, start=1):
        conn.execute("UPDATE tasks SET position = ? WHERE id = ?", (position, task_id))
    log(conn, actor, f"reordered tasks on feature {feature_id}")
    conn.commit()


def delete_feature(
    conn: sqlite3.Connection, feature_id: int, actor: str = "cli"
) -> None:
    feature = get_feature(conn, feature_id)
    conn.execute("DELETE FROM features WHERE id = ?", (feature_id,))
    log(conn, actor, f"deleted feature {feature_id}: {feature['title']}")
    conn.commit()


def delete_task(conn: sqlite3.Connection, task_id: int, actor: str = "cli") -> None:
    task = get_task(conn, task_id)
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    log(conn, actor, f"deleted task {task_id}: {task['title']}")
    conn.commit()
