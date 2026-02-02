from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager

from app.routers.v1 import load_optimizer
from app.config import settings
from app.cache.redis_client import RedisClient
from app.cache.cache_service import OptimizationCacheService
from app.exceptions.validation import ValidationException
from app.exceptions.optimization import OptimizationException
from app.exceptions.handlers import (
    validation_exception_handler,
    optimization_exception_handler,
    validation_error_handler,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Redis client and cache service
    app.state.redis_client = RedisClient(settings.redis_url)
    app.state.cache_manager = OptimizationCacheService(app.state.redis_client)
    yield
    # Cleanup if needed
    pass


app = FastAPI(
    title=settings.app_title,
    description=settings.app_description,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_exception_handler(ValidationException, validation_exception_handler)
app.add_exception_handler(OptimizationException, optimization_exception_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)

app.include_router(load_optimizer.router, prefix="/api/v1")


@app.get("/test")
async def test_endpoint():
    """Test endpoint"""
    return {"status": "healthy"}
