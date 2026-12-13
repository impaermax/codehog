"""Versioned public JSON API assembled from resource-specific routers."""

from fastapi import APIRouter

from app.api.routes import admin, assistant, auth, bootstrap, game, learning, placement
from app.schemas.common import ErrorOut

api_router = APIRouter(
    prefix="/hog",
    responses={
        400: {"model": ErrorOut},
        401: {"model": ErrorOut},
        403: {"model": ErrorOut},
        404: {"model": ErrorOut},
        422: {"model": ErrorOut},
        429: {"model": ErrorOut},
    },
)
for router in (
    bootstrap.router,
    auth.router,
    placement.router,
    learning.router,
    assistant.router,
    game.router,
    admin.router,
):
    api_router.include_router(router)
