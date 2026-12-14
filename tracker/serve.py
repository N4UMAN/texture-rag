"""The tracker's HTTP server: static page plus a small JSON API.

``python tracker/serve.py`` and open http://127.0.0.1:8765.

Bound to the loopback address on purpose -- this is a local notebook, it has
no authentication, and it should not be reachable from the network. Port 8765
so it never collides with the app's 8000.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import render  # noqa: E402
import store  # noqa: E402

HERE = Path(__file__).resolve().parent
INDEX = HERE / "index.html"

#: Inline so the page needs no second file: a checklist mark, in the accent.
FAVICON = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">'
    b'<rect width="16" height="16" rx="3" fill="#3f6ad8"/>'
    b'<path d="M4 8.5l2.5 2.5L12 5.5" stroke="#fff" stroke-width="2" '
    b'fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>'
)


class Handler(BaseHTTPRequestHandler):
    server_version = "tracker/1.0"

    #: Keep-alive. The default is HTTP/1.0, which closes the socket after every
    #: response -- and the page polls, so on Windows the TIME_WAIT sockets pile
    #: up until the browser reports ERR_NO_BUFFER_SPACE. Safe to turn on only
    #: because every response here sends an accurate Content-Length.
    protocol_version = "HTTP/1.1"

    # -- plumbing ---------------------------------------------------------

    def log_message(self, fmt: str, *args: Any) -> None:
        # One line per mutation is useful; a line per poll is not.
        if self.command != "GET":
            sys.stderr.write(f"{self.command} {self.path}\n")

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: Any, status: int = 200) -> None:
        self._send(
            status,
            json.dumps(payload).encode("utf-8"),
            "application/json; charset=utf-8",
        )

    def _body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        raw = self.rfile.read(length)
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise store.StoreError(f"bad JSON: {exc}") from exc
        if not isinstance(parsed, dict):
            raise store.StoreError("body must be a JSON object")
        return parsed

    # -- verbs ------------------------------------------------------------

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PATCH(self) -> None:
        self._dispatch("PATCH")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def _dispatch(self, method: str) -> None:
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        try:
            if method == "GET" and path in ("/", "/index.html"):
                self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
                return
            if method == "GET" and path == "/favicon.ico":
                self._send(200, FAVICON, "image/svg+xml")
                return
            if not path.startswith("/api/"):
                self._json({"error": "not found"}, 404)
                return
            conn = store.connect()
            try:
                self._api(method, path, conn)
            finally:
                conn.close()
        except store.StoreError as exc:
            self._json({"error": str(exc)}, 400)
        except BrokenPipeError:
            pass
        except Exception as exc:  # noqa: BLE001 -- a local tool reports, never dies
            self._json({"error": f"{type(exc).__name__}: {exc}"}, 500)

    # -- the API ----------------------------------------------------------

    def _api(self, method: str, path: str, conn: Any) -> None:
        body = self._body() if method in ("POST", "PATCH") else {}

        if method == "GET" and path == "/api/board":
            self._json(store.board(conn))
            return

        if method == "GET" and path == "/api/activity":
            self._json({"activity": store.activity(conn, 40)})
            return

        if method == "POST" and path == "/api/features":
            self._json(
                store.add_feature(
                    conn,
                    body.get("title", ""),
                    body.get("notes", ""),
                    body.get("status", "planned"),
                    actor="gui",
                ),
                201,
            )
            return

        if method == "POST" and path == "/api/features/order":
            store.reorder_features(conn, list(body.get("ids", [])), actor="gui")
            self._json(store.board(conn))
            return

        if method == "POST" and path == "/api/export":
            written = export(conn)
            self._json({"written": [str(p) for p in written]})
            return

        match = re.fullmatch(r"/api/features/(\d+)", path)
        if match:
            fid = int(match.group(1))
            if method == "PATCH":
                self._json(store.update_feature(conn, fid, actor="gui", **body))
                return
            if method == "DELETE":
                store.delete_feature(conn, fid, actor="gui")
                self._json({"deleted": fid})
                return

        match = re.fullmatch(r"/api/features/(\d+)/tasks", path)
        if match and method == "POST":
            self._json(
                store.add_task(
                    conn,
                    int(match.group(1)),
                    body.get("title", ""),
                    body.get("notes", ""),
                    body.get("status", "todo"),
                    actor="gui",
                ),
                201,
            )
            return

        match = re.fullmatch(r"/api/features/(\d+)/tasks/order", path)
        if match and method == "POST":
            store.reorder_tasks(
                conn, int(match.group(1)), list(body.get("ids", [])), actor="gui"
            )
            self._json(store.board(conn))
            return

        match = re.fullmatch(r"/api/tasks/(\d+)", path)
        if match:
            tid = int(match.group(1))
            if method == "PATCH":
                if body.get("feature_id") is not None:
                    store.move_task(conn, tid, int(body.pop("feature_id")), actor="gui")
                self._json(store.update_task(conn, tid, actor="gui", **body))
                return
            if method == "DELETE":
                store.delete_task(conn, tid, actor="gui")
                self._json({"deleted": tid})
                return

        self._json({"error": f"no route for {method} {path}"}, 404)


def export(conn: Any) -> list[Path]:
    """Write the readable copies beside the database."""
    data = store.board(conn)
    md = HERE / "board.md"
    js = HERE / "board.json"
    md.write_text(render.to_markdown(data), encoding="utf-8")
    js.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return [md, js]


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the progress tracker.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument(
        "--no-open", action="store_true", help="do not open a browser on start"
    )
    args = parser.parse_args()

    store.connect().close()  # create the database before anyone asks for it
    url = f"http://{args.host}:{args.port}/"
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"tracker on {url}   (ctrl-c to stop)")
    if not args.no_open:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
