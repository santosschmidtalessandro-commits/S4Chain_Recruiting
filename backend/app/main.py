"""FastAPI application. Start with: python -m uvicorn app.main:app"""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from app import __version__
from app.auth.router import router as auth_router
from app.core.config import get_settings
from app.core.crud import STALE
from app.core.deps import DB
from app.core.router import router as overview_router
from app.freelancers.router import router as freelancers_router
from app.kpis.router import router as kpis_router
from app.privacy.router import router as privacy_router
from app.recruiting.router import router as recruiting_router
from app.tenders.router import router as tenders_router

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="SAP Business Platform API",
        version=__version__,
        description="Tenders, freelancer sourcing and recruiting. Sign in under Sign-in, then use Authorize.",
    )
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
        )

    for router in (
        auth_router,
        overview_router,
        tenders_router,
        freelancers_router,
        recruiting_router,
        privacy_router,
        kpis_router,
    ):
        app.include_router(router, prefix=API_PREFIX)

    @app.exception_handler(IntegrityError)
    async def _conflict(_request: Request, _exc: IntegrityError) -> JSONResponse:
        return JSONResponse({"detail": "The change conflicts with existing data"}, status.HTTP_409_CONFLICT)

    @app.exception_handler(StaleDataError)
    async def _stale(_request: Request, _exc: StaleDataError) -> JSONResponse:
        return JSONResponse({"detail": STALE}, status.HTTP_409_CONFLICT)

    @app.get("/health", tags=["Overview"])
    def health(db: DB) -> dict[str, str]:
        """Checks that the API and the database answer. No sign-in needed."""
        db.execute(text("SELECT 1"))
        return {"status": "ok", "version": __version__}

    return app


app = create_app()
