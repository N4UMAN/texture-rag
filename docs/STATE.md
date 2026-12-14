# STATE — where this project is right now

**Read this first in a fresh session.** One page, current information only.
The argument lives in `docs/decisions.md`; the history in `git log`.
**This is the index, not the argument.**

Last updated: **2026-12-13**

---

## Right now

| | |
|---|---|
| Phase | **0 — setup. Scaffold done; phase 1 is next.** |
| Branch | `main`. Scaffold **not committed yet**; the owner commits by hand |
| Schema | `0001_init` |
| Tests | **58 passed, 2 deselected** (2026-12-13). Four gates clean. `pytest -m models`: **2 passed** (both models load on CPU, dims match the registry) |
| Runs | `tessera info` against a fresh catalog prints zero counts. `uvicorn` serves `/health`; `/docs` lists `/search` and `/materials/{material_id}`. `tessera index` / `tessera search` / `POST /search` say *not built yet* |
| Weights | `sdk/models/`: `dinov2-s` 85 MB, `siglip2` (google/siglip2-base-patch16-384) 1.5 GB; 1.63 GB total. torch 2.15.0+cpu, transformers 5.27.1, sqlite-vec 0.1.9 |
| Library | `data/libraries/ambientcg/`: **50** most popular scanned materials, 878 MB. All 50 have albedo, normal, roughness, height and `preview_sphere.png`; 48 have AO, 5 metalness. `scripts/fetch_library.py` |
| Next | **Phase 0 is done.** Then **phase 1: `AmbientCgReader`, `DinoV2Embedder`, `NumpyExactIndex`, `HybridSearcher`** — all the owner's |
| Blocked on the owner | Committing the scaffold. The scaffolding calls in `docs/decisions.md` ("Taken while scaffolding") |

## The owner's step-0 answers (2026-12-13)

| Question | Answer |
|---|---|
| Names | Repo `texture-rag`; import and CLI **`tessera`**, installed as `tessera-search`; env prefix `TESSERA_`. Renamed from `sift` the same day |
| Location | `D:\Projects\texture-rag` (already existed) |
| Python | **3.13**, the version installed |
| Package shape | One package in `sdk/`, extras `[server]`, `[models]`, `[dev]` |
| CLI | Typer |
| Migrations | Numbered `.sql` + `PRAGMA user_version`. No Alembic |
| Who writes what | As in the brief. Confirmed |
| Weights | Always download. Never copy from children-book-generator |

## Who writes what

| Done by Claude Code | Stubs for the owner |
|---|---|
| Docs, tracker, scripts, hook | `ingest/services/library.py` — `AmbientCgReader` |
| `pyproject.toml`, `.env.example`, gates | `embed/services/visual.py` — `DinoV2Embedder` |
| `core/` | `embed/services/semantic.py` — `Siglip2Embedder` |
| `catalog/` in full | `index/services/exact.py` — `NumpyExactIndex` |
| Every `protocols.py` and `schemas/` | `search/services/query.py` — `HybridSearcher` |
| `FakeEmbedder`, CLI shell, app factory, `/health` | `search/helpers/fusion.py`, `search/utils/colour.py` |
| Tests for all of the above | `eval/services/harness.py` — `RecallHarness` |

## Open checkpoints

- **⚑A** — SigLIP 2 base (768 dims, in the registry) vs so400m (1152, what
  PLAN.md's size check assumed). Before phase 3.
- **⚑B** — the diffusion model and the generate threshold. Before phase 5.

## Unverified assumptions

None open. SigLIP 2 base's 768 dims was confirmed by a forward pass on 2026-12-13.
