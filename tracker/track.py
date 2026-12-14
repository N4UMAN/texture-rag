"""The tracker's command line -- the half of this tool an agent uses.

The GUI and this script write the same rows through ``store.py``, so a task
struck off in the browser is struck off here, and a feature captured here
appears in the browser on its next poll.

Every verb that names a feature or a task accepts an **id or a unique title
substring**, because whoever is typing has the titles in front of them and not
the ids.

    python tracker/track.py board
    python tracker/track.py add "Storyboard pass" --status active
    python tracker/track.py task storyboard "Register the STORYBOARD runner"
    python tracker/track.py done 14 15
    python tracker/track.py doing "register the storyboard"
    python tracker/track.py order-tasks storyboard 17 15 16
    python tracker/track.py export
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import render  # noqa: E402
import serve  # noqa: E402
import store  # noqa: E402


def _print_board(conn: Any, show_done: bool = True, as_json: bool = False) -> None:
    data = store.board(conn)
    if as_json:
        print(json.dumps(data, indent=2))
    else:
        print(render.to_console(data, show_done=show_done))


def cmd_board(conn: Any, args: argparse.Namespace) -> None:
    _print_board(conn, show_done=not args.open_only, as_json=args.json)


def cmd_add(conn: Any, args: argparse.Namespace) -> None:
    feature = store.add_feature(conn, args.title, args.notes, args.status)
    print(f"feature #{feature['id']}  {feature['title']}  [{feature['status']}]")


def cmd_task(conn: Any, args: argparse.Namespace) -> None:
    fid = store.resolve_feature(conn, args.feature)
    for title in args.titles:
        task = store.add_task(conn, fid, title, args.notes, args.status)
        print(f"task #{task['id']}  {task['title']}  [{task['status']}]")


def _set_task_status(conn: Any, needles: list[str], status: str) -> None:
    for needle in needles:
        tid = store.resolve_task(conn, needle)
        task = store.update_task(conn, tid, status=status)
        mark = render.TASK_MARK.get(status, "?")
        print(f"[{mark}] #{task['id']}  {task['title']}")


def cmd_done(conn: Any, args: argparse.Namespace) -> None:
    _set_task_status(conn, args.tasks, "done")


def cmd_doing(conn: Any, args: argparse.Namespace) -> None:
    _set_task_status(conn, args.tasks, "doing")


def cmd_todo(conn: Any, args: argparse.Namespace) -> None:
    _set_task_status(conn, args.tasks, "todo")


def cmd_block(conn: Any, args: argparse.Namespace) -> None:
    _set_task_status(conn, args.tasks, "blocked")


def cmd_status(conn: Any, args: argparse.Namespace) -> None:
    fid = store.resolve_feature(conn, args.feature)
    feature = store.update_feature(conn, fid, status=args.status)
    print(f"feature #{feature['id']}  {feature['title']}  [{feature['status']}]")


def cmd_rename(conn: Any, args: argparse.Namespace) -> None:
    if args.kind == "feature":
        fid = store.resolve_feature(conn, args.target)
        row = store.update_feature(conn, fid, title=args.title)
    else:
        tid = store.resolve_task(conn, args.target)
        row = store.update_task(conn, tid, title=args.title)
    print(f"{args.kind} #{row['id']}  {row['title']}")


def cmd_note(conn: Any, args: argparse.Namespace) -> None:
    if args.kind == "feature":
        fid = store.resolve_feature(conn, args.target)
        row = store.update_feature(conn, fid, notes=args.text)
    else:
        tid = store.resolve_task(conn, args.target)
        row = store.update_task(conn, tid, notes=args.text)
    print(f"{args.kind} #{row['id']}  note: {row['notes']}")


def cmd_move(conn: Any, args: argparse.Namespace) -> None:
    tid = store.resolve_task(conn, args.task)
    fid = store.resolve_feature(conn, args.feature)
    task = store.move_task(conn, tid, fid)
    print(f"task #{task['id']} -> feature #{task['feature_id']}")


def cmd_order_features(conn: Any, args: argparse.Namespace) -> None:
    ids = [store.resolve_feature(conn, n) for n in args.features]
    store.reorder_features(conn, ids)
    for feature in store.board(conn)["features"]:
        print(
            f"{feature['position']:>2}. #{feature['id']:<3} {feature['title']} "
            f"({feature['done_count']}/{feature['task_count']})"
        )


def cmd_order_tasks(conn: Any, args: argparse.Namespace) -> None:
    fid = store.resolve_feature(conn, args.feature)
    ids = [store.resolve_task(conn, n, feature_id=fid) for n in args.tasks]
    store.reorder_tasks(conn, fid, ids)
    feature = next(f for f in store.board(conn)["features"] if f["id"] == fid)
    print(f"#{feature['id']}  {feature['title']}")
    for task in feature["tasks"]:
        print(
            f"   [{render.TASK_MARK.get(task['status'], '?')}] "
            f"#{task['id']:<4} {task['title']}"
        )


def cmd_rm(conn: Any, args: argparse.Namespace) -> None:
    if args.kind == "feature":
        fid = store.resolve_feature(conn, args.target)
        feature = store.get_feature(conn, fid)
        store.delete_feature(conn, fid)
        print(f"deleted feature #{fid} ({feature['title']}) and its tasks")
    else:
        tid = store.resolve_task(conn, args.target)
        task = store.get_task(conn, tid)
        store.delete_task(conn, tid)
        print(f"deleted task #{tid} ({task['title']})")


def cmd_export(conn: Any, args: argparse.Namespace) -> None:
    for path in serve.export(conn):
        print(f"wrote {path}")


def cmd_log(conn: Any, args: argparse.Namespace) -> None:
    for row in reversed(store.activity(conn, args.number)):
        print(f"{row['at']}  {row['actor']:<3}  {row['what']}")


def cmd_import(conn: Any, args: argparse.Namespace) -> None:
    """Bulk-load features and their tasks from JSON.

    The shape is the one ``board.json`` uses, cut down: a list of features,
    each optionally carrying ``status``, ``notes`` and a list of ``tasks``.
    This is how a chat full of half-captured ideas becomes rows in one go.
    """
    payload = json.loads(Path(args.file).read_text(encoding="utf-8"))
    features = payload["features"] if isinstance(payload, dict) else payload
    if args.replace:
        if not args.yes:
            raise SystemExit("--replace wipes the board; pass --yes to mean it")
        conn.execute("DELETE FROM tasks")
        conn.execute("DELETE FROM features")
        store.log(conn, "cli", f"replaced the board from {args.file}")
        conn.commit()
    added_f = added_t = 0
    for spec in features:
        feature = store.add_feature(
            conn,
            spec["title"],
            spec.get("notes", ""),
            spec.get("status", "planned"),
        )
        added_f += 1
        for task in spec.get("tasks", []):
            if isinstance(task, str):
                task = {"title": task}
            store.add_task(
                conn,
                feature["id"],
                task["title"],
                task.get("notes", ""),
                task.get("status", "todo"),
            )
            added_t += 1
    print(f"imported {added_f} features and {added_t} tasks")


def cmd_serve(conn: Any, args: argparse.Namespace) -> None:
    conn.close()
    sys.argv = [sys.argv[0]]
    serve.main()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="track.py",
        description="The progress board, from the command line.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("board", help="print the whole board")
    p.add_argument("--open-only", action="store_true", help="hide finished work")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_board)

    p = sub.add_parser("add", help="add a feature card")
    p.add_argument("title")
    p.add_argument("--notes", default="")
    p.add_argument("--status", default="planned", choices=store.FEATURE_STATUSES)
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("task", help="add one or more tasks to a feature")
    p.add_argument("feature")
    p.add_argument("titles", nargs="+")
    p.add_argument("--notes", default="")
    p.add_argument("--status", default="todo", choices=store.TASK_STATUSES)
    p.set_defaults(func=cmd_task)

    for name, func, help_text in (
        ("done", cmd_done, "strike a task off"),
        ("doing", cmd_doing, "mark a task in progress"),
        ("todo", cmd_todo, "put a task back to not-started"),
        ("block", cmd_block, "mark a task blocked"),
    ):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("tasks", nargs="+")
        p.set_defaults(func=func)

    p = sub.add_parser("status", help="set a feature's status")
    p.add_argument("feature")
    p.add_argument("status", choices=store.FEATURE_STATUSES)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("rename", help="retitle a feature or a task")
    p.add_argument("kind", choices=("feature", "task"))
    p.add_argument("target")
    p.add_argument("title")
    p.set_defaults(func=cmd_rename)

    p = sub.add_parser("note", help="set the note on a feature or a task")
    p.add_argument("kind", choices=("feature", "task"))
    p.add_argument("target")
    p.add_argument("text")
    p.set_defaults(func=cmd_note)

    p = sub.add_parser("move", help="move a task to another feature")
    p.add_argument("task")
    p.add_argument("feature")
    p.set_defaults(func=cmd_move)

    p = sub.add_parser("order-features", help="set the sequence of the cards")
    p.add_argument("features", nargs="+")
    p.set_defaults(func=cmd_order_features)

    p = sub.add_parser("order-tasks", help="set the sequence within one card")
    p.add_argument("feature")
    p.add_argument("tasks", nargs="+")
    p.set_defaults(func=cmd_order_tasks)

    p = sub.add_parser("rm", help="delete a feature (and its tasks) or a task")
    p.add_argument("kind", choices=("feature", "task"))
    p.add_argument("target")
    p.set_defaults(func=cmd_rm)

    p = sub.add_parser("import", help="bulk-load features and tasks from JSON")
    p.add_argument("file")
    p.add_argument("--replace", action="store_true", help="wipe the board first")
    p.add_argument("--yes", action="store_true")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("export", help="write board.md and board.json")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("log", help="recent changes, oldest first")
    p.add_argument("-n", "--number", type=int, default=20)
    p.set_defaults(func=cmd_log)

    p = sub.add_parser("serve", help="start the browser UI")
    p.set_defaults(func=cmd_serve)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    conn = store.connect()
    try:
        args.func(conn, args)
    except store.StoreError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        try:
            conn.close()
        except Exception:  # noqa: BLE001 -- serve() already closed it
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
