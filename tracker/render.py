"""Turning a board into text.

Two audiences. ``to_markdown`` writes ``board.md``, which is committable and
diffable and is what a fresh session reads off disk when the server is not
running. ``to_console`` is the CLI's view: one screen, ids visible, because
every other CLI verb takes an id.
"""

from __future__ import annotations

from typing import Any

FEATURE_MARK = {
    "planned": " ",
    "active": "~",
    "blocked": "!",
    "done": "x",
    "parked": "-",
}

TASK_MARK = {"todo": " ", "doing": "~", "blocked": "!", "done": "x"}


def _bar(done: int, total: int, width: int = 12) -> str:
    if total == 0:
        return "-" * width
    filled = round(width * done / total)
    return "#" * filled + "." * (width - filled)


def to_markdown(board: dict[str, Any]) -> str:
    totals = board["totals"]
    lines = [
        "# Board",
        "",
        f"Generated {board['generated_at']} by `tracker/track.py export`. "
        "The database is the source of truth; this file is the readable copy.",
        "",
        f"**{totals['tasks_done']}/{totals['tasks']} tasks** across "
        f"{totals['features']} features "
        f"({totals['features_done']} done, {totals['tasks_doing']} in progress, "
        f"{totals['tasks_blocked']} blocked).",
        "",
    ]
    for feature in board["features"]:
        lines.append(
            f"## {feature['position']}. {feature['title']} "
            f"[{feature['status']}] {feature['done_count']}/{feature['task_count']}"
        )
        if feature["notes"]:
            lines.extend(["", f"> {feature['notes']}"])
        lines.append("")
        if not feature["tasks"]:
            lines.extend(["_No tasks yet._", ""])
            continue
        for task in feature["tasks"]:
            mark = "x" if task["status"] == "done" else " "
            title = task["title"]
            if task["status"] == "done":
                title = f"~~{title}~~"
            elif task["status"] in ("doing", "blocked"):
                title = f"{title} **({task['status']})**"
            lines.append(f"- [{mark}] `#{task['id']}` {title}")
            if task["notes"]:
                lines.append(f"      - {task['notes']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def to_console(board: dict[str, Any], show_done: bool = True) -> str:
    totals = board["totals"]
    out = [
        f"BOARD  {totals['tasks_done']}/{totals['tasks']} tasks  "
        f"[{_bar(totals['tasks_done'], totals['tasks'], 20)}]  "
        f"{totals['tasks_doing']} doing, {totals['tasks_blocked']} blocked",
        "",
    ]
    for feature in board["features"]:
        tasks = feature["tasks"]
        if not show_done:
            tasks = [t for t in tasks if t["status"] != "done"]
            if feature["status"] == "done" and not tasks:
                continue
        out.append(
            f"[{FEATURE_MARK.get(feature['status'], '?')}] "
            f"#{feature['id']:<3} {feature['title']}  "
            f"({feature['done_count']}/{feature['task_count']} "
            f"{_bar(feature['done_count'], feature['task_count'])}) "
            f"{feature['status']}"
        )
        for task in tasks:
            out.append(
                f"      [{TASK_MARK.get(task['status'], '?')}] "
                f"#{task['id']:<4} {task['title']}"
            )
        out.append("")
    if not board["features"]:
        out.append("(empty -- add a feature with: track.py add \"Title\")")
    return "\n".join(out).rstrip() + "\n"
