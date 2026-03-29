import os
import redis.asyncio as redis

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

# Redis async connection pool
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

# Dependency for FastAPI
async def get_redis():
    return redis_client
