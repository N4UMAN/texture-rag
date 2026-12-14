-- 0001_init: the six records from docs/data-model.md.
--
-- Applied by helpers/migrate.py inside one transaction, which also sets
-- PRAGMA user_version = 1. IDs are UUID4 strings. Timestamps are ISO 8601 UTC.
-- Foreign keys are enforced only because the store turns them on for every
-- connection: SQLite ships with them OFF.

CREATE TABLE materials (
    id           TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    source       TEXT NOT NULL,
    source_id    TEXT NOT NULL,
    license      TEXT NOT NULL,
    category     TEXT,
    is_generated INTEGER NOT NULL DEFAULT 0 CHECK (is_generated IN (0, 1)),
    created_at   TEXT NOT NULL,
    UNIQUE (source, source_id)
);

CREATE TABLE texture_maps (
    id          TEXT PRIMARY KEY,
    material_id TEXT NOT NULL REFERENCES materials (id) ON DELETE CASCADE,
    kind        TEXT NOT NULL
                CHECK (kind IN ('albedo', 'normal', 'roughness', 'height', 'ao', 'metalness')),
    path        TEXT NOT NULL,
    width       INTEGER,
    height      INTEGER
);
CREATE INDEX ix_texture_maps_material ON texture_maps (material_id);

CREATE TABLE previews (
    id              TEXT PRIMARY KEY,
    material_id     TEXT NOT NULL REFERENCES materials (id) ON DELETE CASCADE,
    kind            TEXT NOT NULL CHECK (kind IN ('sphere', 'flat', 'swatch')),
    path            TEXT NOT NULL,
    render_settings TEXT /* JSON */
);
CREATE INDEX ix_previews_material ON previews (material_id);

-- Vectors are float32 little-endian bytes, dim * 4 long.
CREATE TABLE embeddings (
    id         TEXT PRIMARY KEY,
    preview_id TEXT NOT NULL REFERENCES previews (id) ON DELETE CASCADE,
    encoder    TEXT NOT NULL,
    dim        INTEGER NOT NULL CHECK (dim > 0),
    vector     BLOB NOT NULL CHECK (length(vector) = dim * 4),
    UNIQUE (preview_id, encoder)
);
CREATE INDEX ix_embeddings_encoder ON embeddings (encoder);

CREATE TABLE tags (
    material_id TEXT NOT NULL REFERENCES materials (id) ON DELETE CASCADE,
    tag         TEXT NOT NULL,
    origin      TEXT NOT NULL DEFAULT 'manual' CHECK (origin IN ('manual', 'auto')),
    PRIMARY KEY (material_id, tag)
);

CREATE TABLE generations (
    id                 TEXT PRIMARY KEY,
    query_image        TEXT NOT NULL,
    crop               TEXT /* JSON */,
    model              TEXT NOT NULL,
    params             TEXT NOT NULL DEFAULT '{}' /* JSON */,
    result_material_id TEXT REFERENCES materials (id) ON DELETE SET NULL
);
