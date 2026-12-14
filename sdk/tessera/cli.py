"""The ``tessera`` command: ``index``, ``search`` and ``info``.

Each command calls protocols through config. A stub that is not written yet
prints ``not built yet: <module>`` and exits 1, never a traceback.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated

import typer
from PIL import Image

from tessera.core.config import Settings, get_settings
from tessera.core.errors import TesseraError
from tessera.modules.catalog.services.store import SqliteCatalogStore
from tessera.modules.embed.helpers.factory import build_visual_embedder
from tessera.modules.ingest.services.library import AmbientCgReader
from tessera.modules.search.helpers.build import build_searcher
from tessera.modules.search.schemas import SearchRequest

app = typer.Typer(
    help="Texture search: a photo or text in, the closest PBR material out.",
    no_args_is_help=True,
    add_completion=False,
)

# Replaced in tests so the CLI never reads a developer's .env.
settings_factory: Callable[[], Settings] = get_settings


@contextmanager
def _friendly_errors() -> Iterator[None]:
    try:
        yield
    except NotImplementedError as exc:
        typer.echo(f"not built yet: {exc}", err=True)
        raise typer.Exit(code=1) from None
    except TesseraError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from None


@app.command()
def index(
    folder: Annotated[Path, typer.Argument(help="A library folder to ingest.")],
) -> None:
    """Read a material library into the catalog, then embed new previews."""
    settings = settings_factory()
    with _friendly_errors(), SqliteCatalogStore(settings.catalog_file) as store:
        reader = AmbientCgReader()
        added = 0
        for bundle in reader.read(folder):
            store.add_material(
                bundle.material, bundle.maps, bundle.previews, bundle.tags
            )
            added += 1
        typer.echo(f"added {added} materials")

        embedder = build_visual_embedder(settings)
        pending = store.previews_missing_embedding(embedder.encoder)
        for preview in pending:
            with Image.open(preview.path) as image:
                vector = embedder.embed_images([image])[0]
            store.put_embedding(preview.id, embedder.encoder, vector)
        typer.echo(f"embedded {len(pending)} previews with {embedder.encoder}")


@app.command()
def search(
    image: Annotated[Path, typer.Argument(help="The query photo.")],
    text: Annotated[
        str | None, typer.Option("--text", help="Optional text query.")
    ] = None,
    top_k: Annotated[
        int | None, typer.Option("--top-k", min=1, max=100, help="Results to show.")
    ] = None,
) -> None:
    """Find the materials closest to a photo."""
    settings = settings_factory()
    with _friendly_errors(), SqliteCatalogStore(settings.catalog_file) as store:
        searcher = build_searcher(settings, store)
        request = SearchRequest(text=text, top_k=top_k or settings.search_top_k)
        with Image.open(image) as photo:
            result = searcher.search(request, photo)
        for rank, hit in enumerate(result.hits, start=1):
            typer.echo(f"{rank:>2}. {hit.score:.3f}  {hit.name}  ({hit.material_id})")


@app.command()
def info() -> None:
    """Show catalog row counts per table and embeddings per encoder."""
    settings = settings_factory()
    with _friendly_errors(), SqliteCatalogStore(settings.catalog_file) as store:
        counts = store.counts()
        typer.echo(f"catalog: {settings.catalog_file}")
        typer.echo(f"schema:  {store.schema_version}")
        for table in (
            "materials",
            "texture_maps",
            "previews",
            "embeddings",
            "tags",
            "generations",
        ):
            typer.echo(f"  {table:<13} {getattr(counts, table)}")
        for encoder, n in counts.embeddings_by_encoder.items():
            typer.echo(f"  embeddings[{encoder}] {n}")
