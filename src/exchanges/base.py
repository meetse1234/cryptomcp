from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from ..models.data_models import TickerData, OHLCVData, OrderBook, TimeFrame

class BaseExchange(ABC):
    def __init__(self, exchange_name: str):
        self.exchange_name = exchange_name
        self.enabled = True
    
    @abstractmethod
    async def get_ticker(self, symbol: str) -> TickerData:
        pass
    
    @abstractmethod
    async def get_ohlcv(
        self, 
        symbol: str, 
        timeframe: TimeFrame, 
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[OHLCVData]:
        pass
    
    @abstractmethod
    async def get_order_book(self, symbol: str, limit: int = 20) -> OrderBook:
        pass
    
    @abstractmethod
    async def get_symbols(self) -> List[str]:
        pass
    
    @abstractmethod
    async def get_exchange_info(self) -> Dict[str, Any]:
        pass