from typing import Dict, Any
from fastapi import HTTPException
from ..models.data_models import APIResponse

class CryptoMCPError(Exception):
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", status_code: int = 500):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(self.message)

class ExchangeError(CryptoMCPError):
    pass

class CacheError(CryptoMCPError):
    pass

class ValidationError(CryptoMCPError):
    pass

def create_error_response(error: Exception) -> APIResponse:
    if isinstance(error, CryptoMCPError):
        return APIResponse(
            success=False,
            error=f"{error.code}: {error.message}",
            data=None
        )
    else:
        return APIResponse(
            success=False,
            error=f"INTERNAL_ERROR: {str(error)}",
            data=None
        )

async def global_error_handler(request, exc):
    if isinstance(exc, CryptoMCPError):
        return create_error_response(exc)
    else:
        return APIResponse(
            success=False,
            error=f"UNKNOWN_ERROR: {str(exc)}",
            data=None
        )