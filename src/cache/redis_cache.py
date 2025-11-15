import redis.asyncio as redis
import json
from typing import Optional, Any
from datetime import timedelta

class RedisCache:
    def __init__(self, redis_url: str, default_ttl: int = 300):
        self.redis_url = redis_url
        self.default_ttl = default_ttl
        self._client: Optional[redis.Redis] = None
    
    async def connect(self):
        if not self._client:
            self._client = redis.from_url(self.redis_url, encoding="utf-8", decode_responses=True)
    
    async def disconnect(self):
        if self._client:
            await self._client.close()
    
    async def get(self, key: str) -> Optional[Any]:
        await self.connect()
        data = await self._client.get(key)
        if data:
            return json.loads(data)
        return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        await self.connect()
        ttl = ttl or self.default_ttl
        return await self._client.setex(key, ttl, json.dumps(value, default=str))
    
    async def delete(self, key: str) -> bool:
        await self.connect()
        return await self._client.delete(key) > 0
    
    async def clear_pattern(self, pattern: str) -> None:
        await self.connect()
        keys = await self._client.keys(pattern)
        if keys:
            await self._client.delete(*keys)