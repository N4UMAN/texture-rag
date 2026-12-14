# Board

Generated 2026-12-13T17:45:39+00:00 by `tracker/track.py export`. The database is the source of truth; this file is the readable copy.

**4/27 tasks** across 7 features (1 done, 0 in progress, 0 blocked).

## 1. Phase 0 - setup [done] 4/4

> Skeleton passes four gates.

- [x] `#1` ~~Scaffold the repo from SETUP brief~~
- [x] `#2` ~~Four gates clean on the empty skeleton~~
- [x] `#3` ~~Fetch DINOv2-S and SigLIP 2 weights~~
- [x] `#4` ~~Download 50 ambientCG materials into data/libraries/ambientcg~~

## 2. Phase 1 - baseline retrieval [active] 0/6

- [ ] `#5` AmbientCgReader: materials, maps, previews into the catalog
- [ ] `#6` Use shipped previews as the gallery; Blender spheres only if they disappoint
- [ ] `#7` DinoV2Embedder on CPU; embed every preview
- [ ] `#8` NumpyExactIndex: brute-force cosine top-k
- [ ] `#9` CLI search prints the top 5
- [ ] `#10` 10 phone photos queried; failures written down

## 3. Phase 2 - evaluation harness [planned] 0/3

- [ ] `#11` Label 50-100 real photos with their correct material
- [ ] `#12` Recall@1 and recall@5 from one command, into docs/measurements
- [ ] `#13` Optional: synthetic queries from Blender renders under several HDRIs

## 4. Phase 3 - hybrid search [planned] 0/5

> Measure each change alone.

- [ ] `#14` Siglip2Embedder: image and text; text queries work
- [ ] `#15` Score fusion of DINOv2 and SigLIP 2
- [ ] `#16` Colour rerank on Lab histograms
- [ ] `#17` Query crop plus multi-scale crops
- [ ] `#18` sqlite-vec once the gallery passes ~50k previews

## 5. Phase 4 - FastAPI test server [planned] 0/3

- [ ] `#19` POST /search and GET /materials/{id}
- [ ] `#20` POST /index to ingest a library folder
- [ ] `#21` Dockerfile for the server

## 6. Phase 5 - generation [planned] 0/4

> Adds the generate module and the [gen] extra.

- [ ] `#22` Confidence gate: below threshold, generate
- [ ] `#23` Weight loader: safetensors, pt, GGUF, ONNX
- [ ] `#24` Tileable albedo from the query crop, then deterministic maps
- [ ] `#25` Generated materials saved with a Generation row and re-indexed

## 7. Phase 6 - portfolio [planned] 0/2

- [ ] `#26` README with the eval chart: DINOv2 alone vs the hybrid pipeline
- [ ] `#27` Demo video: photo, match, generated fallback
