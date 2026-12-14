"""``POST /search``."""

from __future__ import annotations

import io
from typing import Annotated

from fastapi import APIRouter, File, Form, Request, UploadFile
from PIL import Image, UnidentifiedImageError

from tessera.core.errors import InvalidInputError
from tessera.modules.search.protocols import Searcher
from tessera.modules.search.schemas import SearchRequest, SearchResult

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResult)
async def search(
    request: Request,
    image: Annotated[UploadFile | None, File()] = None,
    text: Annotated[str | None, Form()] = None,
    top_k: Annotated[int, Form(ge=1, le=100)] = 5,
) -> SearchResult:
    """Search by photo, by text, or both. 501 until the searcher is built."""
    photo: Image.Image | None = None
    if image is not None:
        try:
            photo = Image.open(io.BytesIO(await image.read()))
            photo.load()
        except UnidentifiedImageError as exc:
            raise InvalidInputError("upload is not a readable image") from exc
    searcher: Searcher = request.app.state.get_searcher()
    return searcher.search(SearchRequest(text=text, top_k=top_k), photo)
