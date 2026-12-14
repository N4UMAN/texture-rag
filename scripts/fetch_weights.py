"""Download registered model weights into ``sdk/models/<key>/``.

Reads the model list from ``tessera.core.model_registry``, so it runs with the SDK's
venv and the ``[models]`` extra installed::

    sdk/.venv/Scripts/python scripts/fetch_weights.py
    sdk/.venv/Scripts/python scripts/fetch_weights.py --only dinov2-s

A folder that already holds a ``config.json`` is skipped; ``--force``
downloads again. Always downloads from Hugging Face (owner's decision,
2026-12-13): no copying from other projects on this machine.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parent.parent / "sdk" / "models"

# Only what loading needs. Skips the repo's README, images and other formats.
ALLOW = ["*.json", "*.safetensors", "*.model", "*.txt"]


def main(argv: list[str] | None = None) -> int:
    """Fetch the selected models. Returns a process exit code."""
    try:
        from huggingface_hub import snapshot_download
        from tessera.core.model_registry import MODELS
    except ImportError as exc:
        print(
            f"missing dependency ({exc.name}). From sdk/, install the extra:\n"
            '  .venv\\Scripts\\python -m pip install -e ".[models]"',
            file=sys.stderr,
        )
        return 1

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", choices=sorted(MODELS), action="append")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    for key in args.only or sorted(MODELS):
        spec = MODELS[key]
        target = MODELS_DIR / key
        if (target / "config.json").exists() and not args.force:
            print(f"{key}: already in {target}, skipping (--force to refetch)")
            continue
        print(f"{key}: downloading {spec.hf_id} ({spec.licence}) -> {target}")
        snapshot_download(repo_id=spec.hf_id, local_dir=target, allow_patterns=ALLOW)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
