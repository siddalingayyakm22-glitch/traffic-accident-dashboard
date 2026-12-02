"""FastAPI application entry point for Traffic Accident Data Analysis & Insights."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.config import FRONTEND_DIR
from backend.routes.analysis_routes import router as analysis_router
from backend.routes.data_routes import router as data_router
from backend.routes.ml_routes import router as ml_router
from backend.services.dataset_store import dataset_store


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Auto-load any existing dataset in data/raw/ on startup."""
    dataset_store.auto_load_existing()
    yield


app = FastAPI(
    title="Traffic Accident Data Analysis & Insights",
    description="Analytical web application for exploring traffic accident patterns, hotspots, and severity factors.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Prevent raw Python stack traces from leaking to end users."""
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected processing error occurred. Please verify your dataset or filter parameters."},
    )


app.include_router(data_router)
app.include_router(analysis_router)
app.include_router(ml_router)

# Serve frontend static assets
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_index():
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        return JSONResponse(status_code=404, content={"detail": "Frontend entry file not found."})
    return FileResponse(str(index_file))
