"""Typed exceptions. The mapping to HTTP status codes lives in ``main.py``.

A stub raises ``NotImplementedError`` with its dotted location as the message
(``"embed.services.visual.DinoV2Embedder"``). The CLI prints that as
``not built yet: <location>`` and the server answers 501 with it.
"""

from __future__ import annotations


class TesseraError(Exception):
    """Base class for every error this package raises on purpose."""


class NotFoundError(TesseraError):
    """A record that was asked for by id does not exist."""


class ConflictError(TesseraError):
    """A write would break a uniqueness rule.

    For example, a second embedding for the same preview and encoder.
    """


class InvalidInputError(TesseraError):
    """The caller passed something malformed: a bad image, a wrong vector shape."""


class UnknownModelError(TesseraError):
    """A registry key in settings names no registered model."""


class MigrationError(TesseraError):
    """The catalog schema cannot be brought up to date."""
