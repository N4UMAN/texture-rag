# tessera — the SDK

One package, three optional extras. Run every command here from `sdk/`.

| Install | Gives you |
|---|---|
| `pip install -e .` | The library and the `tessera` CLI. NumPy, Pillow, Pydantic, Typer, sqlite-vec (pinned) |
| `[server]` | FastAPI, uvicorn, multipart uploads |
| `[models]` | transformers, safetensors, huggingface-hub. **Not torch** — see below |
| `[dev]` | pytest, ruff, mypy, httpx |

## First time

```powershell
cd sdk
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[server,dev]"
copy .env.example .env
```

On Linux or macOS use `.venv/bin/` instead of `.venv\Scripts\`.

## Installing the model stack

Torch is installed on its own, because the right build (CPU or a CUDA
version) comes from the PyTorch index that matches the machine, which a normal
dependency cannot express. CPU is enough for this project:

```powershell
.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python -m pip install -e ".[server,models,dev]"
.venv\Scripts\python ..\scripts\fetch_weights.py
```

Torch goes in **first**, from the CPU index: otherwise `transformers` pulls the
default build from PyPI. Then check that the sqlite-vec extension loads:

```powershell
.venv\Scripts\python -c "import sqlite3, sqlite_vec; c=sqlite3.connect(':memory:'); c.enable_load_extension(True); sqlite_vec.load(c); print(c.execute('select vec_version()').fetchone())"
```

and that both models load and produce the registry's vector sizes:

```powershell
.venv\Scripts\python -m pytest -m models
```

## Run

```powershell
.venv\Scripts\tessera info
.venv\Scripts\tessera index ..\data\libraries\ambientcg
.venv\Scripts\tessera search photo.jpg --top-k 5
.venv\Scripts\uvicorn tessera.main:create_app --factory --port 8000
```

Then open `http://localhost:8000/docs`. Until the stubs are written, `index`
and `search` print `not built yet: <module>` and `POST /search` answers 501.

## The four gates

All four must be clean before a phase is called done. `python
scripts/gates.py` from the repo root runs them in order, and the pre-push hook
runs that script for you.

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

Tests run offline with no weights, against `FakeEmbedder`. Tests that need
real weights carry the `models` marker, are deselected by default, and run by
name:

```powershell
.venv\Scripts\python -m pytest -m models
```

## Layout

```
tessera/
  __init__.py        __version__
  cli.py             the `tessera` command
  main.py            create_app() -> FastAPI              [server]
  core/              config, errors, logging, model registry
  modules/
    catalog/         SQLite store, schema, migrations, GET /materials/{id}
    ingest/          library readers (AmbientCgReader is a stub)
    embed/           Embedder / TextEmbedder; FakeEmbedder; DINOv2 + SigLIP 2 stubs
    index/           VectorIndex; NumpyExactIndex stub
    search/          Searcher; HybridSearcher, fusion, colour stubs; POST /search
    eval/            Evaluator; RecallHarness stub
    health/          GET /health
tests/
```

Every stub has its real signature and a docstring that is its spec, and raises
`NotImplementedError("<module path>")`. `CLAUDE.md` lists who writes which.
