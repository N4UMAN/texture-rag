"""Settings, read from the environment with the ``TESSERA_`` prefix.

Every implementation choice that a seam allows (which encoder, where the
catalog lives) is made here, so swapping one is a config change and never an
edit to the code that calls it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class Settings(BaseSettings):
    """Runtime configuration for the SDK, the CLI and the server.

    Relative paths resolve against the working directory, which is ``sdk/``
    when the commands in README.md are followed. Tests build this with
    ``Settings(_env_file=None, ...)`` so they never read a developer's ``.env``.

    Attributes:
        data_dir: Root for libraries, the catalog and query photos.
        catalog_path: The SQLite catalog file. Defaults to
            ``data_dir / "catalog.db"`` when not set.
        models_dir: Where ``scripts/fetch_weights.py`` puts weights, one folder
            per registry key.
        visual_encoder: Registry key of the image-similarity encoder.
        text_encoder: Registry key of the text-and-image encoder.
        search_top_k: How many materials a search returns by default.
        log_level: Root log level.
    """

    model_config = SettingsConfigDict(
        env_prefix="TESSERA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    data_dir: Path = Path("../data")
    catalog_path: Path | None = None
    models_dir: Path = Path("models")
    visual_encoder: str = "dinov2-s"
    text_encoder: str = "siglip2"
    search_top_k: int = Field(default=5, ge=1, le=100)
    log_level: LogLevel = "INFO"

    @model_validator(mode="after")
    def _default_catalog_path(self) -> Self:
        if self.catalog_path is None:
            self.catalog_path = self.data_dir / "catalog.db"
        return self

    @property
    def catalog_file(self) -> Path:
        """The catalog path, always set after validation."""
        assert self.catalog_path is not None  # set by the validator above
        return self.catalog_path


def get_settings() -> Settings:
    """Build settings from the environment and ``.env``.

    A function rather than a module global, so the CLI and tests can replace
    it without import-time side effects.
    """
    return Settings()
