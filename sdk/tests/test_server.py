from __future__ import annotations

import io
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from tessera import __version__
from tessera.core.config import Settings
from tessera.main import create_app
from tessera.modules.catalog.services.store import SqliteCatalogStore
from tests.conftest import material_with_parts


@pytest.fixture
def client(store: SqliteCatalogStore, settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings, store=store)) as c:
        yield c


def test_health(client: TestClient, store: SqliteCatalogStore) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": __version__,
        "schema_version": store.schema_version,
    }


def test_docs_list_search_and_materials(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert "/search" in paths
    assert "/materials/{material_id}" in paths


def test_material_detail(client: TestClient, store: SqliteCatalogStore) -> None:
    material, maps, previews = material_with_parts()
    store.add_material(material, maps, previews)
    body = client.get(f"/materials/{material.id}").json()
    assert body["material"]["id"] == material.id
    assert len(body["maps"]) == 2
    assert body["previews"][0]["render_settings"] == {"hdri": "studio", "samples": 64}


def test_unknown_material_is_404(client: TestClient) -> None:
    response = client.get("/materials/nope")
    assert response.status_code == 404
    assert "nope" in response.json()["detail"]


def test_search_is_501_until_built(client: TestClient) -> None:
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buffer, format="PNG")
    response = client.post(
        "/search", files={"image": ("q.png", buffer.getvalue(), "image/png")}
    )
    assert response.status_code == 501
    assert response.json()["detail"].startswith("not built yet:")


def test_unreadable_upload_is_422(client: TestClient) -> None:
    response = client.post(
        "/search", files={"image": ("q.png", b"not an image", "image/png")}
    )
    assert response.status_code == 422
