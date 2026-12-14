from __future__ import annotations

import numpy as np
import pytest

from tessera.core.errors import ConflictError, InvalidInputError, NotFoundError
from tessera.modules.catalog.schemas import Tag, TextureMap
from tessera.modules.catalog.services.store import SqliteCatalogStore
from tests.conftest import material_with_parts


def test_material_round_trips_with_its_parts(store: SqliteCatalogStore) -> None:
    material, maps, previews = material_with_parts()
    tags = [Tag(material_id=material.id, tag="red")]
    store.add_material(material, maps, previews, tags)

    assert store.get_material(material.id) == material
    assert {m.kind for m in store.maps_for(material.id)} == {m.kind for m in maps}
    assert store.previews_for(material.id) == previews
    assert store.tags_for(material.id) == tags


def test_unknown_material_is_not_found(store: SqliteCatalogStore) -> None:
    with pytest.raises(NotFoundError):
        store.get_material("nope")


def test_duplicate_source_id_is_a_conflict(store: SqliteCatalogStore) -> None:
    store.add_material(material_with_parts("A")[0])
    with pytest.raises(ConflictError):
        store.add_material(material_with_parts("A")[0])


def test_add_is_all_or_nothing(store: SqliteCatalogStore) -> None:
    material, maps, previews = material_with_parts()
    clash = [
        *maps,
        TextureMap(
            id=maps[0].id, material_id=material.id, kind=maps[0].kind, path="dup.jpg"
        ),
    ]
    with pytest.raises(ConflictError):
        store.add_material(material, clash, previews)
    with pytest.raises(NotFoundError):
        store.get_material(material.id)
    assert store.counts().texture_maps == 0


def test_part_for_another_material_is_refused(store: SqliteCatalogStore) -> None:
    material, _, _ = material_with_parts("A")
    _, other_maps, _ = material_with_parts("B")
    with pytest.raises(InvalidInputError):
        store.add_material(material, other_maps)


def test_embedding_round_trips_as_float32(store: SqliteCatalogStore) -> None:
    material, maps, previews = material_with_parts()
    store.add_material(material, maps, previews)
    vector = np.array([0.6, 0.8, 0.0], dtype=np.float32)

    record = store.put_embedding(previews[0].id, "fake-3", vector)
    ids, matrix = store.load_vectors("fake-3")

    assert record.dim == 3
    assert ids == [previews[0].id]
    assert matrix.dtype == np.float32
    assert matrix.shape == (1, 3)
    np.testing.assert_allclose(matrix[0], vector, rtol=1e-6)


def test_vectors_are_little_endian_on_disk(store: SqliteCatalogStore) -> None:
    material, maps, previews = material_with_parts()
    store.add_material(material, maps, previews)
    record = store.put_embedding(
        previews[0].id, "fake-1", np.array([1.0], dtype=np.float32)
    )
    assert record.vector == np.array([1.0], dtype="<f4").tobytes()


def test_second_vector_for_same_encoder_is_a_conflict(
    store: SqliteCatalogStore,
) -> None:
    material, maps, previews = material_with_parts()
    store.add_material(material, maps, previews)
    store.put_embedding(previews[0].id, "fake-2", np.ones(2, dtype=np.float32))
    with pytest.raises(ConflictError):
        store.put_embedding(previews[0].id, "fake-2", np.ones(2, dtype=np.float32))
    # A different encoder adds a row instead of overwriting.
    store.put_embedding(previews[0].id, "other-2", np.ones(2, dtype=np.float32))
    assert store.counts().embeddings_by_encoder == {"fake-2": 1, "other-2": 1}


def test_embedding_for_unknown_preview_is_not_found(
    store: SqliteCatalogStore,
) -> None:
    with pytest.raises(NotFoundError):
        store.put_embedding("nope", "fake-2", np.ones(2, dtype=np.float32))


def test_malformed_vector_is_refused(store: SqliteCatalogStore) -> None:
    with pytest.raises(InvalidInputError):
        store.put_embedding("any", "fake", np.ones((2, 2), dtype=np.float32))


def test_missing_embeddings_are_per_encoder(store: SqliteCatalogStore) -> None:
    material, maps, previews = material_with_parts()
    store.add_material(material, maps, previews)
    assert store.previews_missing_embedding("fake-2") == previews
    store.put_embedding(previews[0].id, "fake-2", np.ones(2, dtype=np.float32))
    assert store.previews_missing_embedding("fake-2") == []
    assert store.previews_missing_embedding("other") == previews


def test_load_vectors_with_none_is_empty(store: SqliteCatalogStore) -> None:
    ids, matrix = store.load_vectors("fake-2")
    assert ids == []
    assert matrix.shape == (0, 0)


def test_counts_start_at_zero(store: SqliteCatalogStore) -> None:
    counts = store.counts()
    assert counts.materials == counts.previews == counts.embeddings == 0
    assert counts.embeddings_by_encoder == {}
