# src/exchanges/__init__.py
"""
Exchange integrations for cryptocurrency data
"""

from .base import BaseExchange
from .ccxt_client import CCXTExchange
from .coinmarketcap import CoinMarketCapExchange

__all__ = [
    "BaseExchange",
    "CCXTExchange", 
    "CoinMarketCapExchange"
]