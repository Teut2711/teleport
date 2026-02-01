from fastapi import Request
from app.cache.redis_client import RedisClient
from app.cache.cache_service import OptimizationCacheService


def get_redis_client(request: Request) -> RedisClient:
    """Dependency to get Redis client from app state"""
    return request.app.state.redis_client


def get_cache_manager(request: Request) -> OptimizationCacheService:
    """Dependency to get cache manager from app state"""
    return request.app.state.cache_manager
