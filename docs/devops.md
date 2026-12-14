# DevOps for this project — small on purpose

Three layers, each catching what the one before cannot. Build them in this
order, one at a time, and only when the project needs the next one.

```
 your machine                 GitHub                       anywhere
┌──────────────────┐   push  ┌──────────────────────┐     ┌─────────────────┐
│ 1. pre-push hook │ ──────► │ 2. CI (Actions)      │     │ 3. Docker image │
│    the 4 gates   │         │    the same 4 gates  │     │    phase 4      │
└──────────────────┘         │    on a clean Linux  │     └─────────────────┘
   catches: your             └──────────────────────┘        solves: "runs on
   mistakes, before             catches: "works on my          my machine" for
   they leave                   machine", and the times        the server
                                you skip the hook
```

| Layer | Status | Who builds it |
|---|---|---|
| 1. Pre-push hook | **Done** | Claude Code, 2026-12-13 |
| 2. CI on GitHub Actions | Next, when the repo is on GitHub | **You**: exercise below |
| 3. Docker | Phase 4, with the server | **You**: exercise below |

The rule underneath all three: **the four gates are the definition of
"works"**: `pytest`, `ruff check`, `ruff format --check`, `mypy`. Every layer
runs the same four, so "green" means the same thing everywhere.

---

## 1. The pre-push hook (done)

### What it is

Git runs scripts called **hooks** at fixed moments: before a commit, before a
push, after a merge. A hook that exits non-zero **stops** the action. Ours is
`.githooks/pre-push`, which runs `python scripts/gates.py`. A red gate means
the push does not happen.

### Turn it on (once per clone)

```powershell
git config core.hooksPath .githooks
```

Git does not turn on a repo's hooks for you, on purpose: a repo you clone must
not be able to run code on your machine until you say so. This setting tells
git to look in `.githooks/` (which is committed) and not in `.git/hooks/`
(which is not).

### Use it

```powershell
python scripts/gates.py          # run the gates by hand, any time
python scripts/gates.py --fast   # tests only
git push                         # runs the gates first, automatically
git push --no-verify             # skips the hook, when you mean to
```

### Why pre-push and not pre-commit

A commit is a local save point and should be instant: commit often, even
half-broken work on a branch. A push is when your work leaves the machine, so
that is the moment to be strict. Running mypy on every commit trains you to
skip the hook.

### The Windows trap it avoids

`.githooks/.gitattributes` forces LF line endings on the hook. With git's
`core.autocrlf=true`, a hook checked out with CRLF has a first line of
`#!/bin/sh\r`, and git reports a confusing *"not found"*. The root
`.gitattributes` tells the same story for `*.sh` files.

---

## 2. CI with GitHub Actions (your exercise)

### What it is

**Continuous integration**: every push and every pull request runs the gates
on a fresh machine GitHub provides. It catches the two things the hook cannot:

- **"Works on my machine."** A file you forgot to commit, a package installed
  in your venv but missing from `pyproject.toml`, a Windows-only path. CI starts
  from nothing, every time.
- **`--no-verify`.** The hook is a habit; CI is the rule.

### The idea

A workflow is a YAML file in `.github/workflows/`. It says *when* to run
(`on: push`), *where* (`runs-on: ubuntu-latest`), and *what* (a list of
`steps`). Your steps are the same as `sdk/README.md`, "First time": check out
the code, install Python 3.13, `pip install -e ".[server,dev]"`, run the four
gates.

### Steps

1. Push the repo to GitHub (private is fine).
2. Create `.github/workflows/ci.yml`.
3. Trigger it on `push` to `main` and on `pull_request`.
4. One job on `ubuntu-latest`, with `working-directory: sdk` as a default.
5. Steps: `actions/checkout`, `actions/setup-python` (3.13, with
   `cache: pip`), install, then each gate as its own step, so the page shows
   which one failed.
6. Push, open the **Actions** tab, watch it run. Then break a test on purpose,
   push, and watch it go red.

Things to look up while you do it: `actions/setup-python` caching, `defaults.run.working-directory`, and what a "status check" is (it is how a red CI can block a merge).

<details>
<summary>Reference answer: try first, then compare</summary>

```yaml
name: ci
on:
  push:
    branches: [main]
  pull_request:

jobs:
  gates:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: sdk
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
          cache: pip
          cache-dependency-path: sdk/pyproject.toml
      - run: python -m pip install -e ".[server,dev]"
      - run: python -m pytest
      - run: python -m ruff check .
      - run: python -m ruff format --check .
      - run: python -m mypy
```

No torch, no weights: the suite runs offline by design, so CI stays fast and
free. Real-weight tests (`pytest -m models`) stay a local, by-hand run.

</details>

---

## 3. Docker (phase 4, your exercise)

### What it is

An **image** is a snapshot of everything the server needs to run: an OS, a
Python install, your package, its dependencies. A **container** is a running
copy of an image. The point is that the image you test is the image that
runs anywhere, with no "install these 12 things first".

**Why not yet:** the brief puts Docker with the server, in phase 4. Today the
server only answers `/health`. An image for it would be packaging nothing.

### Concepts to learn, in order

| Concept | The one-line idea |
|---|---|
| `Dockerfile` | The recipe: `FROM` a base image, `COPY` files in, `RUN` commands, `CMD` to start |
| Layers and cache | Each instruction is a cached layer. Copy `pyproject.toml` and install **before** copying the code, so a code change does not reinstall everything |
| `.dockerignore` | What `COPY` must not send: `.venv/`, `models/`, `data/`, caches. Like `.gitignore`, for the build |
| Volumes | Folders mounted from your machine at run time. The catalog and weights live **outside** the image, so rebuilding never loses data |
| Ports | `-p 8000:8000` maps the container's port to yours |
| `0.0.0.0` vs `localhost` | Inside a container the server must bind `0.0.0.0` (every interface) or nothing outside can reach it. You still browse to `localhost:8000`; `0.0.0.0` is a bind address, not a destination |

### Decisions you will have to make (checkpoint rule: write them in `docs/decisions.md`)

1. **Weights inside the image, or mounted?** Baked in: one self-contained
   artifact, about 1.6 GB larger, rebuilt with every code change unless the
   layer order is right. Mounted: a small image, but the host must have the
   weights. A platform deploying the search service would probably want them
   baked in.
2. **CPU torch only?** Almost certainly, for this project: install it from
   `https://download.pytorch.org/whl/cpu` exactly as `sdk/README.md` does,
   which keeps the image gigabytes smaller than a CUDA build.
3. **Base image.** `python:3.13-slim` is the usual start.

### Steps

1. Write `sdk/.dockerignore`.
2. Write `sdk/Dockerfile`: slim Python, install CPU torch, copy
   `pyproject.toml` and install, copy `tessera/`, `CMD` uvicorn on `0.0.0.0`.
3. `docker build -t tessera sdk`
4. `docker run --rm -p 8000:8000 -v ${PWD}/data:/data -e TESSERA_DATA_DIR=/data tessera`
5. Open `http://localhost:8000/health`.
6. Then add a `compose.yaml`, so the run flags live in a file and not in
   your shell history.

<details>
<summary>Reference answer: try first, then compare</summary>

`sdk/.dockerignore`:

```
.venv/
models/
.env
**/__pycache__/
.pytest_cache/
.mypy_cache/
.ruff_cache/
```

`sdk/Dockerfile`:

```dockerfile
FROM python:3.13-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Heaviest and least-changing first, so the cache keeps it.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

# Dependencies before code: a code change reuses this layer.
COPY pyproject.toml README.md ./
COPY tessera/__init__.py tessera/__init__.py
RUN pip install --no-cache-dir ".[server,models]"

COPY tessera/ tessera/
RUN pip install --no-cache-dir --no-deps .

ENV TESSERA_DATA_DIR=/data TESSERA_MODELS_DIR=/models
EXPOSE 8000
CMD ["uvicorn", "tessera.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
```

`compose.yaml`, at the repo root:

```yaml
services:
  tessera:
    build: ./sdk
    ports: ["8000:8000"]
    volumes:
      - ./data:/data
      - ./sdk/models:/models
```

Then `docker compose up --build`.

</details>

---

## Branches, kept simple

- `main` is always green: the hook and CI make sure.
- Work on a short-lived branch per task (`phase1-reader`), merge it into
  `main` when its gates are green, delete it.
- Commits are written by hand: small, one change each, the subject says what
  changed and why.

That is the whole strategy. Releases, version tags and publishing to PyPI come
when there is something to sell, not before.
