"""Run the four gates on the SDK: pytest, ruff check, ruff format --check, mypy.

Stdlib only, so it runs with any Python. It finds the SDK's venv by itself::

    python scripts/gates.py            # all four, stop at the first failure
    python scripts/gates.py --fast     # pytest only

The pre-push hook in ``.githooks/`` runs this, so a push with a red gate is
refused. ``git push --no-verify`` skips it when you really mean to.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

SDK = Path(__file__).resolve().parent.parent / "sdk"

GATES: list[tuple[str, list[str]]] = [
    ("pytest", ["-m", "pytest"]),
    ("ruff check", ["-m", "ruff", "check", "."]),
    ("ruff format", ["-m", "ruff", "format", "--check", "."]),
    ("mypy", ["-m", "mypy"]),
]


def venv_python() -> Path:
    """Return the SDK venv's interpreter, or exit with how to create it."""
    for candidate in (
        SDK / ".venv" / "Scripts" / "python.exe",
        SDK / ".venv" / "bin" / "python",
    ):
        if candidate.exists():
            return candidate
    sys.exit("no venv at sdk/.venv. Create it first (sdk/README.md, 'First time').")


def main(argv: list[str] | None = None) -> int:
    """Run the gates in order. Returns 0 if all pass, else 1."""
    parser = argparse.ArgumentParser(description="Run the SDK's four gates.")
    parser.add_argument("--fast", action="store_true", help="pytest only")
    args = parser.parse_args(argv)

    python = venv_python()
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    gates = GATES[:1] if args.fast else GATES
    for name, gate_args in gates:
        start = time.perf_counter()
        print(f"--> {name}", flush=True)
        result = subprocess.run(
            [str(python), *gate_args], cwd=SDK, env=env, check=False
        )
        took = time.perf_counter() - start
        if result.returncode != 0:
            print(f"FAILED: {name} ({took:.1f}s)", file=sys.stderr)
            return 1
        print(f"    ok ({took:.1f}s)")
    print("all gates clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
