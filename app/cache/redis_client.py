import redis
from typing import Optional
from app.config import settings


class RedisClient:
    """Handles Redis connection and basic operations"""
    
    def __init__(self, redis_url: str = None):
        self.redis_client = redis.from_url(
            redis_url or settings.redis_url, 
            decode_responses=True
        )
    
    def get(self, key: str) -> Optional[str]:
        """Get value from Redis"""
        return self.redis_client.get(key)
    
    def set(self, key: str, value: str, ttl: int = 3600) -> bool:
        """Set value in Redis with TTL"""
        return self.redis_client.setex(key, ttl, value)
    
    def delete(self, key: str) -> bool:
        """Delete key from Redis"""
        return bool(self.redis_client.delete(key))
    
    def exists(self, key: str) -> bool:
        """Check if key exists in Redis"""
        return bool(self.redis_client.exists(key))
