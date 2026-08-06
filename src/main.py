"""FastAPI application entrypoint for AI Document Intelligence."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from src.api.routes import router as documents_router
from src.database import Base, engine
from src.config import get_settings
from src.utils.logger import get_logger

settings = get_settings()
logger = get_logger(__name__, settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Auto-create tables in development; use Alembic migrations in production.
    if settings.app_env == "development":
        Base.metadata.create_all(bind=engine)
        logger.info("dev_tables_created")
    yield


app = FastAPI(
    title="AI Document Intelligence",
    description="OCR + LLM structured extraction pipeline for PDFs and images.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(documents_router)


@app.get("/health")
def health_check():
    return JSONResponse({"status": "ok"})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
