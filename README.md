# Crypto MCP Server

A real-time cryptocurrency market data server with Claude AI integration, providing live prices, historical data, and market analytics from major exchanges.

## 🎯 Features

- **Real-time cryptocurrency prices** from Binance
- **Historical OHLCV data** with multiple timeframes
- **Redis caching** for high performance
- **REST API** with FastAPI
- **Claude AI integration** via MCP protocol
- **Multi-exchange support** (Binance-focused)

## 🚀 Quick Start

### 1. Installation

```bash
# Clone and setup
git clone <repository>
cd crypto-mcp-server

# Install dependencies
pip install -r requirements.txt

#To run the server
uvicorn src.server:app --host 0.0.0.0 --port 8000 --reload
```
