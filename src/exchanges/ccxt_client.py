import ccxt
import asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime
from ..models.data_models import TickerData, OHLCVData, OrderBook, TimeFrame
from .base import BaseExchange

class CCXTExchange(BaseExchange):
    def __init__(self, exchange_id: str, config: Dict[str, Any] = None):
        super().__init__(exchange_id)
        self.config = config or {}
        self._client = getattr(ccxt, exchange_id)({
            'enableRateLimit': True,
            **self.config
        })
    
    async def get_ticker(self, symbol: str) -> TickerData:
        try:
            ticker = await asyncio.get_event_loop().run_in_executor(
                None, self._client.fetch_ticker, symbol
            )
            return TickerData(
                symbol=symbol,
                price=ticker['last'],
                volume=ticker['baseVolume'],
                timestamp=datetime.fromtimestamp(ticker['timestamp'] / 1000),
                high_24h=ticker['high'],
                low_24h=ticker['low'],
                change_24h=ticker['percentage']
            )
        except Exception as e:
            raise Exception(f"Failed to fetch ticker for {symbol}: {str(e)}")
    
    async def get_ohlcv(
        self, 
        symbol: str, 
        timeframe: TimeFrame, 
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[OHLCVData]:
        try:
            since_timestamp = int(since.timestamp() * 1000) if since else None
            ohlcv_data = await asyncio.get_event_loop().run_in_executor(
                None, self._client.fetch_ohlcv, symbol, timeframe, since_timestamp, limit
            )
            
            return [
                OHLCVData(
                    timestamp=datetime.fromtimestamp(data[0] / 1000),
                    open=data[1],
                    high=data[2],
                    low=data[3],
                    close=data[4],
                    volume=data[5]
                ) for data in ohlcv_data
            ]
        except Exception as e:
            raise Exception(f"Failed to fetch OHLCV for {symbol}: {str(e)}")
    
    async def get_order_book(self, symbol: str, limit: int = 20) -> OrderBook:
        try:
            orderbook = await asyncio.get_event_loop().run_in_executor(
                None, self._client.fetch_order_book, symbol, limit
            )
            return OrderBook(
                symbol=symbol,
                bids=orderbook['bids'],
                asks=orderbook['asks'],
                timestamp=datetime.fromtimestamp(orderbook['timestamp'] / 1000)
            )
        except Exception as e:
            raise Exception(f"Failed to fetch order book for {symbol}: {str(e)}")
    
    async def get_symbols(self) -> List[str]:
        try:
            markets = await asyncio.get_event_loop().run_in_executor(
                None, self._client.load_markets
            )
            return list(markets.keys())
        except Exception as e:
            raise Exception(f"Failed to fetch symbols: {str(e)}")
    
    async def get_exchange_info(self) -> Dict[str, Any]:
        return {
            "name": self.exchange_name,
            "enabled": self.enabled,
            "rateLimit": self._client.rateLimit
        }