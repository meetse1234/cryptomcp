import aiohttp
import asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime
from ..models.data_models import TickerData, TimeFrame
from .base import BaseExchange

class CoinMarketCapExchange(BaseExchange):
    def __init__(self, api_key: str):
        super().__init__("coinmarketcap")
        self.api_key = api_key
        self.base_url = "https://pro-api.coinmarketcap.com/v1"
        self.headers = {
            "X-CMC_PRO_API_KEY": api_key,
            "Accept": "application/json"
        }
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{self.base_url}/{endpoint}",
                headers=self.headers,
                params=params
            ) as response:
                if response.status != 200:
                    raise Exception(f"API request failed: {response.status}")
                return await response.json()
    
    async def get_ticker(self, symbol: str) -> TickerData:
        try:
            data = await self._make_request("cryptocurrency/quotes/latest", {"symbol": symbol})
            quote_data = data['data'][symbol]['quote']['USD']
            
            return TickerData(
                symbol=symbol,
                price=quote_data['price'],
                volume=quote_data['volume_24h'],
                timestamp=datetime.fromtimestamp(quote_data['last_updated']),
                high_24h=quote_data.get('high_24h'),
                low_24h=quote_data.get('low_24h'),
                change_24h=quote_data.get('percent_change_24h')
            )
        except Exception as e:
            raise Exception(f"Failed to fetch CMC ticker for {symbol}: {str(e)}")
    
    async def get_ohlcv(self, symbol: str, timeframe: TimeFrame, since: Optional[datetime] = None, limit: int = 100) -> List:
        # CoinMarketCap has limited OHLCV access in basic plans
        raise NotImplementedError("OHLCV data not fully supported in CoinMarketCap basic API")
    
    async def get_order_book(self, symbol: str, limit: int = 20) -> List:
        raise NotImplementedError("Order book data not available in CoinMarketCap API")
    
    async def get_symbols(self) -> List[str]:
        try:
            data = await self._make_request("cryptocurrency/map", {"limit": 5000})
            return [currency['symbol'] for currency in data['data']]
        except Exception as e:
            raise Exception(f"Failed to fetch CMC symbols: {str(e)}")
    
    async def get_exchange_info(self) -> Dict[str, Any]:
        return {
            "name": self.exchange_name,
            "enabled": self.enabled,
            "rateLimit": 333  # ~3 requests per second
        }