# Data model — six records

Raw SQL, no ORM. The schema is `sdk/tessera/modules/catalog/helpers/migrations/`,
applied in order on open; the Python types are
`sdk/tessera/modules/catalog/schemas/records.py`, field for field.

```
Material 1──N TextureMap
    │
    ├──N Preview 1──N Embedding     (one per preview per encoder)
    │
    └──N Tag

Generation 1──1 Material            (result_material_id)
```

| Record | Fields | Why it exists |
|---|---|---|
| **Material** | id, name, source, source_id, license, category, is_generated, created_at | What the user wants back. `(source, source_id)` is unique, so the same asset is never in the catalog twice |
| **TextureMap** | id, material_id, kind (albedo, normal, roughness, height, ao, metalness), path, width, height | A material is a set of maps, not one image |
| **Preview** | id, material_id, kind (sphere, flat, swatch), path, render_settings (JSON) | **What gets embedded.** Several per material are allowed, so new render styles never change the schema |
| **Embedding** | id, preview_id, encoder, dim, vector | One per preview per encoder. Swapping an encoder adds rows under a new `encoder` value, never overwrites |
| **Tag** | material_id, tag, origin (manual or auto) | Filters and keyword search |
| **Generation** | id, query_image, crop (JSON), model, params (JSON), result_material_id | Provenance for every generated material |

## How a search uses it

A search scores **previews**, then returns each preview's parent material,
keeping the best preview per material. That is why embeddings hang off
previews and not materials.

## Rules the schema enforces

- IDs are UUID4 strings; timestamps ISO 8601 in UTC.
- Children cascade on delete. **Only because the store runs `PRAGMA
  foreign_keys = ON`** on every connection: SQLite ships with it off.
- `kind` and `origin` columns are `CHECK`ed against the enum values.
- A vector is float32 little-endian bytes, and `length(vector) = dim * 4` is
  checked.
- `UNIQUE (preview_id, encoder)`: a second vector for the same pair is a
  conflict, not an overwrite.

## Where vectors live later

Today vectors sit in the `embeddings` table and `load_vectors` pulls one
encoder's matrix into NumPy. Below ~50k previews brute force is fast enough
(PLAN.md). Past that, sqlite-vec (installed and pinned since phase 0, wired in phase 3); for a shared service, pgvector.
