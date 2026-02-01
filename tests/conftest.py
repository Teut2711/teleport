import pytest
import redis
from app.config import settings


@pytest.fixture(scope="session")
def redis_client():
    client = redis.from_url(settings.redis_url, decode_responses=True)
    
    try:
        client.ping()
        yield client
    except redis.ConnectionError:
        pytest.skip("Redis not available")
    except Exception:
        pytest.skip("Redis connection failed")
    finally:
        try:
            client.flushdb()
        except Exception:
            pass
        client.close()




@pytest.fixture(autouse=True)
def cleanup_redis(redis_client):
    yield
    try:
        redis_client.flushdb()
    except Exception:
        pass
