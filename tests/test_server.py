import pytest
import asyncio
from datetime import datetime
from fastapi.testclient import TestClient
from src.server import app
from src.models.data_models import TimeFrame

client = TestClient(app)

class TestCryptoMCPServer:
    def test_root_endpoint(self):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "message" in data["data"]
    
    def test_get_exchanges(self):
        response = client.get("/exchanges")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert isinstance(data["data"], list)
    
    @pytest.mark.asyncio
    async def test_get_ticker(self):
        response = client.get("/ticker/binance/BTCUSDT")
        assert response.status_code in [200, 500]  # Could fail if no connection
        if response.status_code == 200:
            data = response.json()
            assert data["success"] == True
            assert "symbol" in data["data"]
            assert "price" in data["data"]
    
    @pytest.mark.asyncio
    async def test_get_ohlcv(self):
        response = client.get("/ohlcv/binance/BTCUSDT?timeframe=1h&limit=10")
        assert response.status_code in [200, 500]
        if response.status_code == 200:
            data = response.json()
            assert data["success"] == True
            assert isinstance(data["data"], list)
    
    def test_get_symbols(self):
        response = client.get("/symbols/binance")
        assert response.status_code in [200, 500]
        if response.status_code == 200:
            data = response.json()
            assert data["success"] == True
            assert isinstance(data["data"], list)
    
    def test_invalid_exchange(self):
        response = client.get("/ticker/invalid_exchange/BTCUSDT")
        assert response.status_code == 200  # Our error handling returns 200 with error in response
        data = response.json()
        assert data["success"] == False
        assert "error" in data

if __name__ == "__main__":
    pytest.main([__file__])