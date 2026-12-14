# Tessera

Image-based search for texture libraries: **a photo or text in, the closest
PBR material out**, and a generated material when nothing is close. Built from
off-the-shelf models (DINOv2, SigLIP 2) with no training and no LLM in the
core path.

**Status: phase 0 — the skeleton builds and runs.** As of 2026-12-13 there is a
catalog with migrations, every seam as a protocol, a CLI and a FastAPI test
server, clean under `pytest`, `ruff` and `mypy --strict`. The search itself is
stubbed, for the owner to write.

```powershell
cd sdk
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[server,dev]"
.venv\Scripts\tessera info
```

## Start here

| File | What it's for |
|---|---|
| [docs/STATE.md](docs/STATE.md) | **Read first.** Where the project is right now, in one page |
| [docs/decisions.md](docs/decisions.md) | What was decided and why. Read before reopening a settled question |
| [docs/data-model.md](docs/data-model.md) | The six records and why each exists |
| [docs/devops.md](docs/devops.md) | How code gets checked: the pre-push hook, CI next, Docker in phase 4 |
| [sdk/README.md](sdk/README.md) | Install, run, test |
| [tracker/](tracker/) | The progress board. `python tracker/track.py board --open-only` |
| [scripts/](scripts/) | Repo tooling: the gates, the weight fetcher, the library fetcher |

## On a second machine

Everything travels through git. There are no secrets.

```powershell
git clone <this repo>
cd texture-rag
git config core.hooksPath .githooks
cd sdk
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[server,dev]"
```

What is deliberately *not* in git, and what to do about each:

| Not in git | Why | What to do |
|---|---|---|
| `sdk/.env` | Machine-specific settings | `copy .env.example .env`. Optional: every setting has a default |
| `sdk/.venv/` | Machine-specific | The commands above |
| `sdk/models/` | ~1.6 GB of weights | `sdk\.venv\Scripts\python scripts\fetch_weights.py` (needs `[models]`) |
| `data/` | Downloaded libraries and the catalog | `python scripts/fetch_library.py`, then `tessera index` rebuilds the catalog |
| `tracker/tracker.db` | A binary in git is a merge conflict waiting to happen | `python tracker/track.py import tracker/board.json --replace --yes` |
| `agents/`, `CLAUDE.md`, `PLAN.md` | Agent briefs and working context, and a local export of the build plan | Keep your own copies; the plan of record is the owner's doc |

## Stack

Python 3.13 · NumPy · Pillow · Pydantic · SQLite (raw SQL, no ORM) · Typer ·
FastAPI · transformers (DINOv2, SigLIP 2)
