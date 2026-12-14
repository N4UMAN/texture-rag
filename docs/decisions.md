# Decisions — settled, open, and rejected

Each row records **what was decided and why**. If you want to reopen one, the
"why" is what you have to beat.

---

## Settled — do not re-litigate

| Date | Decision | Why |
|---|---|---|
| 2026-12-10 | **Retrieval and generation, not RAG; no LLM in the core** | Deterministic-first; no per-query cost; platforms will not want a third-party API dependency |
| 2026-12-10 | **DINOv2 for visual similarity** | MaRI (CVPR 2025) found DINOv2 the strongest backbone for material retrieval, ahead of CLIP, Swin and ConvNeXt |
| 2026-12-10 | **SigLIP 2 for text search, not CLIP** | Current open successor; text and images share one space, so no captions are needed. Text context is 64 tokens, ample for "wet mossy cobblestone" |
| 2026-12-10 | **Material side = rendered previews, not albedo** | MaRI's approach; a photo has lighting and normals baked in. Delighting the query is a research problem and is not attempted |
| 2026-12-10 | **No training or fine-tuning** | AI engineering, not ML engineering; no GPU budget |
| 2026-12-10 | **SQLite now, Postgres + pgvector only for a shared service** | SQLite's limit is one writer, not size |
| 2026-12-10 | **Embeddings belong to previews; an `encoder` column per row** | Several previews per material; swapping encoders adds rows instead of overwriting |
| 2026-12-10 | **Generation is optional and phase 5** | Search must stand on its own first |
| 2026-12-10 | **SDK-first for platforms; their catalog never leaves their servers** | Self-hosted indexing is the only model that works for a platform's catalog |
| 2026-12-13 | **Package `tessera` (import and CLI), distribution `tessera-search`; repo `texture-rag`, at `D:\Projects\texture-rag`** | Owner's choice, replacing `tessera` the same day: abstract but on purpose. A tessera is one tile of a mosaic: the library is the mosaic, a search picks one piece, and tileable textures are the material. `tessera` and `tessera-sdk` are taken on PyPI (a dormant 2017 Graphite dashboard; a data-contracts SDK), `tessera-search` was free on 2026-12-13. The import name stays `tessera`, like `pip install scikit-learn` / `import sklearn` |
| 2026-12-13 | **Python 3.13** (`requires-python >= 3.13`) | Owner's choice: the version installed. The brief recommended 3.12 to match the reference `inference/`; current torch ships 3.13 wheels |
| 2026-12-13 | **One package in `sdk/` with `[server]`, `[models]`, `[dev]` extras** | Brief's recommendation, accepted. Desktop app, Blender add-on and platform integrations come later as thin wrappers on the same import |
| 2026-12-13 | **Typer for the CLI** | Brief's recommendation, accepted |
| 2026-12-13 | **Migrations = numbered `.sql` files + `PRAGMA user_version`, no Alembic** | Owner's choice after discussion. Alembic is built around SQLAlchemy, which this project does not use, and runs as a separate command; numbered files ship inside the package and migrate on open, which is what an SDK installed by someone else needs |
| 2026-12-13 | **The Claude-Code / owner split as in the setup brief** | Owner confirmed. Claude Code writes plumbing, catalog, protocols, schemas, `FakeEmbedder`, tests; the owner writes every file that does AI or ranking (CLAUDE.md, non-negotiable 5) |
| 2026-12-13 | **`fetch_weights.py` always downloads; never copies from another project** | Owner's choice. Simpler script, no path to another repo |
| 2026-12-13 | **Licences verified on the model cards** | [facebook/dinov2-small](https://huggingface.co/facebook/dinov2-small): apache-2.0, hidden_size 384 ([config](https://huggingface.co/facebook/dinov2-small/raw/main/config.json)). [google/siglip2-base-patch16-384](https://huggingface.co/google/siglip2-base-patch16-384): apache-2.0. Its config.json omits `hidden_size`; **768 confirmed by a CPU forward pass** (image and text features, `tests/test_model_weights.py`, 2026-12-13) |
| 2026-12-13 | **`sqlite-vec==0.1.9` in the base install, now** | Owner's handoff, overriding the setup brief's "not yet". Pinned exactly because it is pre-v1. Installed and loadable; nothing queries it yet, the search path is still brute-force NumPy until phase 3 |
| 2026-12-13 | **SigLIP 2 registry key is `siglip2`** | Owner's handoff names it so. Trade-off: the key no longer says which variant, so if ⚑A moves to so400m, its vectors need a different key (e.g. `siglip2-so400m`) or they collide in the `encoder` column with base's |
| 2026-12-13 | **Gallery preview = ambientCG's `1024-PNG` sphere thumbnail, transparent background kept** | Owner. The handoff's `pbr-one-material-shading` preview is an interactive viewer page, not an image. The `thumbnails` field holds static sphere renders. Measured on 20 materials with DINOv2: PNG vs JPG cosine 0.991-0.998 (format does not matter); a white background cost top-1 (60% vs 75-80%); cropping to inside the sphere cut unrelated-preview similarity from ~0.56 to 0.31. Only the PNG keeps every fill or mask option open, so the fill/crop choice moves to the embedder and phase 2's eval |
| 2026-12-13 | **Maps = the 1K PNG zip, unzipped whole** | Handoff. ~21 MB a material, ~1 GB for 50. The zip also carries `.blend`, `.mtlx`, `.tres`, `.usdc` and a swatch PNG; they are kept, and `map_kinds` ignores them |
| 2026-12-13 | **CI will be GitHub Actions on a public repo** | Owner: standard GitHub-hosted runners are free for public repositories. Setting it up is the owner's exercise (`docs/devops.md`) |
| 2026-12-13 | **Pre-push hook runs the four gates; no CI yet** | `docs/devops.md`. Local gates catch a red push before it leaves the machine; CI is the owner's next learning step |

---

## Taken while scaffolding — the owner should confirm or overturn

Small calls the brief did not cover. Each is scaffolding, said so here so it
does not look decided.

| Decision | Why | Easy to change? |
|---|---|---|
| `catalog_path` defaults to `data_dir / "catalog.db"` when unset | The brief gave `../data` and `data/catalog.db` as two defaults that disagree from `sdk/`; deriving one from the other cannot drift | Yes, `core/config.py` |
| A second embedding for the same preview and encoder **raises `ConflictError`**, not upsert | Overwriting a vector silently is how a measurement stops being reproducible. Re-embedding means deleting first, on purpose | Yes, `store.put_embedding` |
| `generations.result_material_id` is `ON DELETE SET NULL` | The brief gave a bare FK. Deleting a generated material should keep the provenance row, not fail or vanish | New migration |
| `CHECK (length(vector) = dim * 4)` on `embeddings` | Catches a wrong-dtype write at the database, the last place it can be caught | New migration |
| `NormalGL` and `NormalDX` both map to `normal`; the reader picks one | ambientCG ships both. Which convention to keep is a reader decision, so it is left to the owner's `AmbientCgReader` | Yes |
| `tessera index` reads the library, then embeds previews missing a vector | The brief's "calls protocols through config". It is plumbing over the owner's stubs, not ranking | Yes, `cli.py` |
| One shared SQLite connection behind a lock | FastAPI runs sync routes in a threadpool; SQLite allows one writer anyway | Yes |
| `HybridSearcher` takes an `index_factory`, not an index | One index per encoder once text search joins | Owner's to change when writing it |

---

## Open

| Question | Where it is tracked |
|---|---|
| SigLIP 2 base (768) or so400m (1152)? | CLAUDE.md ⚑A |
| Diffusion model and the retrieve-or-generate threshold | CLAUDE.md ⚑B |

## Rejected

| Option | Why not |
|---|---|
| The reference project's devlogs and `commit.py` | Owner, 2026-12-13: commits are written by hand. A commit tool of the owner's own design may come later |
| Alembic | Needs SQLAlchemy for nothing else; a separate command an SDK user would have to run |
| Copying weights from children-book-generator | Owner chose always-download |
| Docker now | Arrives with the server in phase 4; `docs/devops.md` is the plan |
| A `generate/` module and `[gen]` extra now | Phase 5. A declared dependency with no code is the mistake the reference project made with Redis |
