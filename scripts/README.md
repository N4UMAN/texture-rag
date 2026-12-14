# scripts

Repository tooling. Not part of the SDK and not shipped in any install.

| Script | What it does | Needs |
|---|---|---|
| `gates.py` | Runs the four gates on `sdk/` in order; the pre-push hook calls it | Any Python; finds `sdk/.venv` itself |
| `fetch_library.py` | Downloads the most popular scanned ambientCG materials into `data/libraries/ambientcg/` | Any Python (stdlib only) |
| `fetch_weights.py` | Downloads every model in `tessera.core.model_registry` into `sdk/models/<key>/` | The SDK venv with `[models]` |

---

## `gates.py`

```powershell
python scripts/gates.py          # pytest, ruff check, ruff format --check, mypy
python scripts/gates.py --fast   # pytest only
```

Stops at the first red gate and exits 1. `docs/devops.md` explains the hook
that runs it before every push.

## `fetch_library.py`

```powershell
python scripts/fetch_library.py              # 50 most popular, ~1 GB
python scripts/fetch_library.py --limit 10
python scripts/fetch_library.py --inspect    # print one API record and stop
```

Per material, `data/libraries/ambientcg/<AssetId>/` gets the 1K PNG maps
(unzipped), `preview_sphere.png` (the 1024 px sphere render, transparent
background) and `asset.json` (the API record). Sequential, 1 s between files.
A rerun skips finished materials; an interrupted one is redone from its
`.part` folder. `AmbientCgReader`'s docstring describes the layout exactly.

## `fetch_weights.py`

```powershell
sdk\.venv\Scripts\python scripts\fetch_weights.py
sdk\.venv\Scripts\python scripts\fetch_weights.py --only dinov2-s
```

Skips a model whose folder already has a `config.json`; `--force` refetches.
DINOv2-S is about 88 MB, SigLIP 2 base about 1.5 GB.
