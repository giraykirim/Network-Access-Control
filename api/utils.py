from passlib.context import CryptContext
import redis.asyncio as redis
from fastapi import HTTPException

# Security Context for hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

async def check_rate_limit(redis_client: redis.Redis, limit_identifier: str, limit: int = 5, window: int = 60):
    """
    Blocks repeated failed authentication attempts.
    Max `limit` requests per `window` seconds for the given identifier.
    """
    key = f"rate_limit:{limit_identifier}"
    current_count = await redis_client.get(key)
    if current_count and int(current_count) >= limit:
        raise HTTPException(status_code=429, detail="Too many authentication attempts")
    
    pipe = redis_client.pipeline()
    pipe.incr(key)
    pipe.expire(key, window)
    await pipe.execute()
