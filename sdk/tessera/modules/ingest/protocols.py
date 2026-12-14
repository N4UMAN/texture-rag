"""The ingest seam: something that reads a material library off disk."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Protocol

from tessera.modules.ingest.schemas import MaterialBundle


class LibraryReader(Protocol):
    """Turns a folder of downloaded materials into catalog records."""

    source: str
    """The ``Material.source`` value this reader writes, e.g. ``"ambientcg"``."""

    def read(self, folder: Path) -> Iterator[MaterialBundle]:
        """Yield one bundle per material found under ``folder``.

        Args:
            folder: The library root, e.g. ``data/libraries/ambientcg``.

        Yields:
            A material with its maps and previews, ready for
            ``CatalogStore.add_material``.

        Raises:
            NotFoundError: If ``folder`` does not exist.
        """
        ...
