# src/server.py
import asyncio
import redis.asyncio as redis
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import json

from .models.data_models import (
    TickerData, OHLCVData, OrderBook, TimeFrame, 
    ExchangeInfo, APIResponse
)
from .exchanges.ccxt_client import CCXTExchange
from .utils.error_handler import CryptoMCPError, create_error_response
from config import settings

class MemoryCache:
    """Fallback in-memory cache"""
    def __init__(self, default_ttl: int = 300):
        self.default_ttl = default_ttl
        self._storage = {}
    
    async def get(self, key: str) -> Optional[Any]:
        if key in self._storage:
            data, expiry = self._storage[key]
            if datetime.now() < expiry:
                return data
            else:
                del self._storage[key]
        return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        ttl = ttl or self.default_ttl
        expiry = datetime.now() + timedelta(seconds=ttl)
        self._storage[key] = (value, expiry)
        return True
    
    async def delete(self, key: str) -> bool:
        if key in self._storage:
            del self._storage[key]
            return True
        return False
    
    async def clear_pattern(self, pattern: str) -> None:
        keys_to_delete = [k for k in self._storage.keys() if pattern in k]
        for key in keys_to_delete:
            del self._storage[key]

class RedisCache:
    """Redis cache with connection handling"""
    def __init__(self, redis_url: str, default_ttl: int = 300):
        self.redis_url = redis_url
        self.default_ttl = default_ttl
        self._client = None
        self.connected = False
    
    async def connect(self):
        try:
            self._client = redis.from_url(
                self.redis_url, 
                encoding="utf-8", 
                decode_responses=True
            )
            await self._client.ping()
            self.connected = True
            print("✅ Redis connected successfully!")
        except Exception as e:
            print(f"❌ Redis connection failed: {e}")
            self.connected = False
    
    async def get(self, key: str) -> Optional[Any]:
        if not self.connected:
            return None
        try:
            data = await self._client.get(key)
            return json.loads(data) if data else None
        except Exception:
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        if not self.connected:
            return False
        try:
            ttl = ttl or self.default_ttl
            await self._client.setex(key, ttl, json.dumps(value, default=str))
            return True
        except Exception:
            return False
    
    async def delete(self, key: str) -> bool:
        if not self.connected:
            return False
        try:
            return await self._client.delete(key) > 0
        except Exception:
            return False
    
    async def clear_pattern(self, pattern: str) -> None:
        if not self.connected:
            return
        try:
            keys = await self._client.keys(pattern)
            if keys:
                await self._client.delete(*keys)
        except Exception:
            pass

class HybridCache:
    """Uses Redis if available, falls back to memory"""
    def __init__(self, redis_url: str, default_ttl: int = 300):
        self.redis = RedisCache(redis_url, default_ttl)
        self.memory = MemoryCache(default_ttl)
        self.use_redis = False
    
    async def initialize(self):
        await self.redis.connect()
        self.use_redis = self.redis.connected
        print(f"🔧 Cache mode: {'Redis' if self.use_redis else 'Memory'}")
    
    async def get(self, key: str) -> Optional[Any]:
        if self.use_redis:
            return await self.redis.get(key)
        return await self.memory.get(key)
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        if self.use_redis:
            return await self.redis.set(key, value, ttl)
        return await self.memory.set(key, value, ttl)
    
    async def delete(self, key: str) -> bool:
        if self.use_redis:
            return await self.redis.delete(key)
        return await self.memory.delete(key)
    
    async def clear_pattern(self, pattern: str) -> None:
        if self.use_redis:
            await self.redis.clear_pattern(pattern)
        else:
            await self.memory.clear_pattern(pattern)

# Create FastAPI app instance first
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    debug=settings.DEBUG
)

class CryptoMCPServer:
    def __init__(self):
        # Use hybrid cache (auto-detects Redis)
        self.cache = HybridCache(settings.REDIS_URL, settings.CACHE_TTL)
        
        # Only use Binance exchange
        self.exchanges: Dict[str, Any] = {}
        self.setup_exchanges()
        self.setup_middleware()
        self.setup_routes()
    
    async def startup(self):
        """Initialize cache on startup"""
        await self.cache.initialize()
    
    def setup_exchanges(self):
        # Setup only Binance exchange
        try:
            self.exchanges["binance"] = CCXTExchange("binance", {})
            print("✅ Binance exchange initialized")
        except Exception as e:
            print(f"❌ Failed to initialize Binance: {e}")
    
    def setup_middleware(self):
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    
    def setup_routes(self):
        @app.get("/", response_model=APIResponse)
        async def root():
            cache_type = "Redis" if self.cache.use_redis else "Memory"
            return APIResponse(
                success=True,
                data={
                    "message": "Crypto MCP Server (Binance Only)",
                    "cache": cache_type,
                    "exchange": "binance",
                    "status": "healthy"
                }
            )
        
        @app.get("/health", response_model=APIResponse)
        async def health_check():
            """Simple health check endpoint"""
            return APIResponse(
                success=True,
                data={
                    "status": "healthy",
                    "timestamp": datetime.utcnow().isoformat(),
                    "exchange": "binance"
                }
            )
        
        @app.get("/price/{symbol}", response_model=APIResponse)
        async def get_price(symbol: str):
            """Get price for a symbol from Binance"""
            try:
                cache_key = f"price:{symbol}"
                cached_data = await self.cache.get(cache_key)
                
                if cached_data:
                    return APIResponse(success=True, data=cached_data)
                
                ticker_data = await self.exchanges["binance"].get_ticker(symbol)
                
                response_data = {
                    "symbol": ticker_data.symbol,
                    "price": ticker_data.price,
                    "volume": ticker_data.volume,
                    "timestamp": ticker_data.timestamp.isoformat() if hasattr(ticker_data.timestamp, 'isoformat') else str(ticker_data.timestamp),
                    "high_24h": ticker_data.high_24h,
                    "low_24h": ticker_data.low_24h,
                    "change_24h": ticker_data.change_24h,
                    "exchange": "binance"
                }
                
                await self.cache.set(cache_key, response_data)
                return APIResponse(success=True, data=response_data)
                
            except Exception as e:
                return create_error_response(e)
        
        @app.get("/prices", response_model=APIResponse)
        async def get_multiple_prices(symbols: str = Query(..., description="Comma-separated symbols")):
            """Get prices for multiple symbols"""
            try:
                symbol_list = [s.strip().upper() for s in symbols.split(',')]
                results = {}
                
                for symbol in symbol_list:
                    try:
                        cache_key = f"price:{symbol}"
                        cached_data = await self.cache.get(cache_key)
                        
                        if cached_data:
                            results[symbol] = cached_data
                        else:
                            ticker_data = await self.exchanges["binance"].get_ticker(symbol)
                            price_data = {
                                "symbol": symbol,
                                "price": ticker_data.price,
                                "volume": ticker_data.volume,
                                "timestamp": ticker_data.timestamp.isoformat(),
                                "exchange": "binance"
                            }
                            await self.cache.set(cache_key, price_data)
                            results[symbol] = price_data
                            
                    except Exception as e:
                        results[symbol] = {
                            "error": str(e),
                            "success": False
                        }
                
                return APIResponse(success=True, data=results)
                
            except Exception as e:
                return create_error_response(e)
        
        @app.get("/ohlcv/{symbol}", response_model=APIResponse)
        async def get_ohlcv(
            symbol: str,
            timeframe: TimeFrame = Query(TimeFrame.ONE_HOUR),
            limit: int = Query(10, ge=1, le=1000)
        ):
            """Get OHLCV data for a symbol"""
            try:
                cache_key = f"ohlcv:{symbol}:{timeframe}:{limit}"
                cached_data = await self.cache.get(cache_key)
                
                if cached_data:
                    return APIResponse(success=True, data=cached_data)
                
                ohlcv_data = await self.exchanges["binance"].get_ohlcv(
                    symbol, timeframe, None, limit
                )
                
                # Convert to serializable format
                data_dict = []
                for item in ohlcv_data:
                    data_dict.append({
                        "timestamp": item.timestamp.isoformat() if hasattr(item.timestamp, 'isoformat') else str(item.timestamp),
                        "open": item.open,
                        "high": item.high,
                        "low": item.low,
                        "close": item.close,
                        "volume": item.volume
                    })
                
                await self.cache.set(cache_key, data_dict, ttl=60)
                return APIResponse(success=True, data=data_dict)
                
            except Exception as e:
                return create_error_response(e)
        
        @app.get("/symbols", response_model=APIResponse)
        async def get_symbols(limit: int = Query(50, ge=1, le=200)):
            """Get available symbols from Binance"""
            try:
                cache_key = f"symbols:{limit}"
                cached_data = await self.cache.get(cache_key)
                
                if cached_data:
                    return APIResponse(success=True, data=cached_data)
                
                symbols = await self.exchanges["binance"].get_symbols()
                
                # Filter for USDT pairs and limit results
                usdt_symbols = [s for s in symbols if 'USDT' in s][:limit]
                
                await self.cache.set(cache_key, usdt_symbols, ttl=3600)
                return APIResponse(success=True, data=usdt_symbols)
                
            except Exception as e:
                return create_error_response(e)

# Create server instance
server = CryptoMCPServer()

# Add startup event
@app.on_event("startup")
async def startup_event():
    await server.startup()

# For direct execution
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )