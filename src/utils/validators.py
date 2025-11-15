# src/utils/validators.py
"""
Validation utilities for market data requests
"""

import re
from typing import Optional
from .error_handler import ValidationError
from ..models.data_models import TimeFrame

def validate_symbol(symbol: str) -> bool:
    """
    Validate cryptocurrency symbol format
    """
    if not symbol:
        raise ValidationError("Symbol cannot be empty", "INVALID_SYMBOL", 400)
    
    # Basic symbol validation (e.g., BTCUSDT, ETH/USDT)
    pattern = r'^[A-Z0-9]+(/[A-Z0-9]+)?$'
    if not re.match(pattern, symbol):
        raise ValidationError(f"Invalid symbol format: {symbol}", "INVALID_SYMBOL", 400)
    
    return True

def validate_timeframe(timeframe: str) -> bool:
    """
    Validate timeframe format
    """
    valid_timeframes = [tf.value for tf in TimeFrame]
    if timeframe not in valid_timeframes:
        raise ValidationError(
            f"Invalid timeframe: {timeframe}. Valid values: {valid_timeframes}",
            "INVALID_TIMEFRAME", 
            400
        )
    return True

def validate_limit(limit: int, max_limit: int = 1000) -> bool:
    """
    Validate limit parameter
    """
    if not isinstance(limit, int) or limit < 1 or limit > max_limit:
        raise ValidationError(
            f"Limit must be between 1 and {max_limit}",
            "INVALID_LIMIT",
            400
        )
    return True