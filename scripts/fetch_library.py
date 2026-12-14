"""Download ambientCG materials into ``data/libraries/ambientcg/``.

Stdlib only, no new dependency. From the repo root::

    python scripts/fetch_library.py              # the 50 most popular scanned materials
    python scripts/fetch_library.py --limit 10
    python scripts/fetch_library.py --inspect    # print one API record and stop

Per asset it writes ``<out>/<AssetId>/``:

* the 1K PNG map zip, unzipped: ``<AssetId>_1K-PNG_<Map>.png`` for each map
  present (Color, NormalGL, NormalDX, Roughness, Displacement,
  AmbientOcclusion, Metalness), plus whatever else the zip carries
* ``preview_sphere.png``: the 1024 px PNG thumbnail, a lit sphere render with a
  **transparent** background (alpha channel kept, as served)
* ``asset.json``: the API record as returned

Downloads are sequential with a 1 s pause between files. An asset is built in
``<AssetId>.part/`` and renamed when complete, ``asset.json`` written last, so
an interrupted run leaves no half-asset behind and a rerun skips what is done.

ambientCG's API does not return a licence field; every asset is CC0 1.0.
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import sys
import time
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

API = (
    "https://ambientCG.com/api/v3/assets?type=material"
    "&technique=surface-photogrammetry&sort=popular&limit={limit}&offset={offset}"
    "&include=title,tags,maps,downloads,previews,thumbnails"
)
USER_AGENT = "texture-library-fetcher/0.1 (python-urllib)"
DEFAULT_OUT = (
    Path(__file__).resolve().parent.parent / "data" / "libraries" / "ambientcg"
)

MAPS_DOWNLOAD = "1K-PNG"
PREVIEW_THUMBNAIL = "1024-PNG"
PREVIEW_FILE = "preview_sphere.png"
RECORD_FILE = "asset.json"
PAUSE_SECONDS = 1.0
PAGE_SIZE = 100
RETRIES = 4


def fetch(url: str) -> bytes:
    """GET ``url``, retrying timeouts and connection errors with a backoff."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(1, RETRIES + 1):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                body: bytes = response.read()
                return body
        except OSError as exc:  # URLError, TimeoutError, ConnectionError
            if attempt == RETRIES:
                raise
            wait = 5 * attempt
            print(
                f"    retry {attempt}/{RETRIES - 1} in {wait}s: {exc}", file=sys.stderr
            )
            time.sleep(wait)
    raise AssertionError("unreachable")


def list_assets(limit: int) -> list[dict[str, Any]]:
    """Return up to ``limit`` asset records, most popular first."""
    assets: list[dict[str, Any]] = []
    while len(assets) < limit:
        size = min(PAGE_SIZE, limit - len(assets))
        page = json.loads(fetch(API.format(limit=size, offset=len(assets))))
        batch = page.get("assets", [])
        assets.extend(batch)
        if len(batch) < size or not page.get("nextPageHttp"):
            break
    return assets[:limit]


def maps_url(asset: dict[str, Any]) -> str:
    """Return the URL of the asset's 1K PNG map zip.

    Raises:
        KeyError: If the asset offers no 1K PNG zip.
    """
    for download in asset.get("downloads", []):
        if (
            download.get("attributes") == MAPS_DOWNLOAD
            and download.get("extension") == "zip"
        ):
            return str(download["url"])
    raise KeyError(f"{asset.get('id')}: no {MAPS_DOWNLOAD} zip")


def preview_url(asset: dict[str, Any]) -> str:
    """Return the URL of the asset's 1024 px PNG sphere thumbnail.

    Raises:
        KeyError: If the asset has no such thumbnail.
    """
    thumbnails = asset.get("thumbnails") or {}
    if PREVIEW_THUMBNAIL not in thumbnails:
        raise KeyError(f"{asset.get('id')}: no {PREVIEW_THUMBNAIL} thumbnail")
    return str(thumbnails[PREVIEW_THUMBNAIL])


def safe_extract(archive: zipfile.ZipFile, target: Path) -> list[str]:
    """Extract every file flat into ``target``, refusing paths that escape it."""
    written: list[str] = []
    for info in archive.infolist():
        if info.is_dir():
            continue
        name = PurePosixPath(info.filename).name
        if not name or name in {".", ".."}:
            continue
        with archive.open(info) as source, (target / name).open("wb") as sink:
            shutil.copyfileobj(source, sink)
        written.append(name)
    return written


def download_asset(asset: dict[str, Any], out: Path) -> str:
    """Build one asset folder. Returns ``"skipped"`` or a short summary."""
    asset_id = str(asset["id"])
    final = out / asset_id
    if (final / RECORD_FILE).exists():
        return "skipped"
    part = out / f"{asset_id}.part"
    shutil.rmtree(part, ignore_errors=True)
    part.mkdir(parents=True)

    with zipfile.ZipFile(io.BytesIO(fetch(maps_url(asset)))) as archive:
        files = safe_extract(archive, part)
    time.sleep(PAUSE_SECONDS)

    (part / PREVIEW_FILE).write_bytes(fetch(preview_url(asset)))
    time.sleep(PAUSE_SECONDS)

    # Written last: its presence marks the asset complete.
    (part / RECORD_FILE).write_text(
        json.dumps(asset, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    shutil.rmtree(final, ignore_errors=True)
    part.rename(final)
    return f"{len(files)} files + preview"


def main(argv: list[str] | None = None) -> int:
    """Entry point. Returns a process exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=50, help="how many assets (50)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="target folder")
    parser.add_argument(
        "--inspect", action="store_true", help="print one record and stop"
    )
    args = parser.parse_args(argv)

    if args.inspect:
        print(json.dumps(list_assets(1)[0], indent=2, ensure_ascii=False))
        return 0

    args.out.mkdir(parents=True, exist_ok=True)
    assets = list_assets(args.limit)
    print(f"{len(assets)} assets -> {args.out}")
    failed: list[str] = []
    for n, asset in enumerate(assets, start=1):
        try:
            result = download_asset(asset, args.out)
        except (OSError, KeyError, zipfile.BadZipFile) as exc:
            failed.append(str(asset.get("id")))
            result = f"FAILED: {exc}"
        print(f"[{n:>3}/{len(assets)}] {asset.get('id')}: {result}", flush=True)
    if failed:
        print(
            f"{len(failed)} failed, rerun to retry: {', '.join(failed)}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
