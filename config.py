# config.py (simplified)
import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # Server Configuration
    APP_NAME: str = "Crypto MCP Server"
    VERSION: str = "1.0.0"
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    # Exchange Configuration
    EXCHANGES: dict = {
        "binance": {"rate_limit": 1200},
        "coinbase": {"rate_limit": 100},
        "kraken": {"rate_limit": 60}
    }
    
    # Cache Configuration
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    CACHE_TTL: int = int(os.getenv("CACHE_TTL", "300"))
    
    # API Keys
    COINMARKETCAP_API_KEY: str = os.getenv("COINMARKETCAP_API_KEY", "")

settings = Settings()