from collections.abc import Callable
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.types import Lifespan

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class Liveness(BaseModel):
    status: Literal["ok"]


def create_app(
    frontend_dist: Path = FRONTEND_DIST,
    *,
    check_store: Callable[[], bool] | None = None,
    lifespan: Lifespan | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Archive of Small Alibis",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    index = frontend_dist / "index.html"
    assets = frontend_dist / "assets"
    frontend_built = index.is_file() and assets.is_dir()

    @app.get("/health/live")
    def liveness() -> Liveness:
        return Liveness(status="ok")

    @app.get("/health/ready")
    def readiness() -> Liveness:
        if not frontend_built or (check_store is not None and not check_store()):
            raise HTTPException(503, "The game is not ready.")
        return Liveness(status="ok")

    @app.get("/", response_class=FileResponse)
    def case_file() -> FileResponse:
        if not frontend_built:
            raise HTTPException(
                status_code=503, detail="Frontend build is unavailable."
            )
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    if frontend_built:
        app.mount("/assets", StaticFiles(directory=assets), name="frontend-assets")

    return app


app = create_app()
