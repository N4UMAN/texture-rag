"""``AmbientCgReader``: reads an ambientCG download folder. Owner writes this."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from tessera.modules.ingest.schemas import MaterialBundle


class AmbientCgReader:
    """A ``LibraryReader`` for materials downloaded from ambientCG.

    Reads exactly the layout ``scripts/fetch_library.py`` writes::

        data/libraries/ambientcg/
          Concrete049/
            asset.json                          the API record, as returned
            preview_sphere.png                  1024 px lit sphere, RGBA
            Concrete049_1K-PNG_Color.png        maps: <Id>_1K-PNG_<Map>.png
            Concrete049_1K-PNG_NormalGL.png
            Concrete049_1K-PNG_NormalDX.png
            Concrete049_1K-PNG_Roughness.png
            Concrete049_1K-PNG_Displacement.png
            Concrete049_1K-PNG_AmbientOcclusion.png
            ...                                 other files the zip carries
          Concrete049.part/                     an unfinished download: skip it

    A folder is complete only if it holds ``asset.json``. In it, ``id`` is the
    asset id, ``title`` the display name and ``tags`` a list of strings. The
    record has **no licence field**: every ambientCG asset is CC0 1.0.
    ``tests/fixtures/ambientcg_asset.json`` is a real record.

    ``helpers/map_kinds.py`` turns a map's filename into a ``MapKind``; files
    it returns ``None`` for (``.mtlx``, ``.usdc``, the zip's own swatch image)
    are not maps.

    Contract for ``read``:

    * One ``MaterialBundle`` per complete material folder; folders without
      ``asset.json``, or with no recognised map, are skipped, not errors.
    * ``Material.source`` is ``"ambientcg"``, ``source_id`` the asset id,
      ``name`` the title, ``license`` ``"CC0-1.0"``. ``(source, source_id)`` is
      unique in the catalog, so re-reading a folder must be handled by the
      caller. Tags become ``Tag`` rows with ``origin`` ``MANUAL``.
    * Exactly one map per ``MapKind``: when both ``NormalGL`` and ``NormalDX``
      exist, keep one (``map_kinds.normal_convention`` tells them apart).
    * ``preview_sphere.png`` becomes one ``Preview`` of kind ``SPHERE``. It is
      RGBA with a transparent background; how the background is filled or
      cropped before embedding is the embedder's decision, not the reader's.
      Paths are stored as given (absolute or relative to ``data_dir``, pick one
      and keep it).
    * Every part's ``material_id`` equals its bundle's ``material.id``.
    * Reading touches no network and no model.
    """

    source = "ambientcg"

    def read(self, folder: Path) -> Iterator[MaterialBundle]:
        """Yield one bundle per material under ``folder``.

        Args:
            folder: The library root, e.g. ``data/libraries/ambientcg``.

        Yields:
            A material with its maps and previews.

        Raises:
            NotFoundError: If ``folder`` does not exist.
        """
        raise NotImplementedError("ingest.services.library.AmbientCgReader")
