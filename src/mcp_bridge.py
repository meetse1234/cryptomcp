# src/mcp_bridge.py
#!/usr/bin/env python3
import sys
import json
import requests
import os
import logging

# Set up logging to stderr
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

def read_message():
    """Read a message from stdin"""
    try:
        line = sys.stdin.readline()
        if not line:
            return None
        return json.loads(line.strip())
    except Exception as e:
        logger.error(f"Error reading message: {e}")
        return None

def write_message(message):
    """Write a message to stdout"""
    try:
        sys.stdout.write(json.dumps(message) + '\n')
        sys.stdout.flush()
        logger.info(f"Sent: {message}")
    except Exception as e:
        logger.error(f"Error writing message: {e}")

def handle_initialize(request_id):
    """Handle initialization request"""
    response = {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "roots": {},
                "completion": {},
                "tools": {}
            },
            "serverInfo": {
                "name": "crypto-mcp-server",
                "version": "1.0.0"
            }
        }
    }
    write_message(response)

def handle_tools_list(request_id):
    """Handle tools/list request"""
    response = {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": {
            "tools": [
                {
                    "name": "get_crypto_price",
                    "description": "Get current cryptocurrency price from Binance exchange",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "symbol": {
                                "type": "string",
                                "description": "Cryptocurrency trading symbol like BTCUSDT, ETHUSDT, ADAUSDT"
                            }
                        },
                        "required": ["symbol"]
                    }
                },
                {
                    "name": "get_crypto_history",
                    "description": "Get historical OHLCV price data for cryptocurrency",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "symbol": {
                                "type": "string",
                                "description": "Cryptocurrency trading symbol"
                            },
                            "timeframe": {
                                "type": "string",
                                "enum": ["1m", "5m", "15m", "1h", "4h", "1d"],
                                "description": "Timeframe for historical data",
                                "default": "1h"
                            },
                            "limit": {
                                "type": "number",
                                "description": "Number of data points to return (1-1000)",
                                "default": 10
                            }
                        },
                        "required": ["symbol"]
                    }
                }
            ]
        }
    }
    write_message(response)

def handle_tool_call(request_id, tool_name, arguments):
    """Handle tools/call request"""
    try:
        logger.info(f"Executing tool: {tool_name} with args: {arguments}")
        
        if tool_name == "get_crypto_price":
            symbol = arguments.get("symbol", "").upper()
            if not symbol:
                raise ValueError("Symbol is required")
                
            # Call your existing API
            response = requests.get(f"http://localhost:8000/price/{symbol}", timeout=10)
            data = response.json()
            
            if data.get("success"):
                price_data = data["data"]
                result_text = (
                    f"💰 **{symbol} Price**\n\n"
                    f"**Current Price:** ${price_data['price']:,.2f}\n"
                    f"**24h Change:** {price_data.get('change_24h', 'N/A')}%\n"
                    f"**24h High:** ${price_data.get('high_24h', 'N/A'):,.2f}\n"
                    f"**24h Low:** ${price_data.get('low_24h', 'N/A'):,.2f}\n"
                    f"**Volume:** {price_data.get('volume', 'N/A'):,.2f}\n"
                    f"**Last Updated:** {price_data.get('timestamp', 'N/A')}"
                )
            else:
                result_text = f"❌ Error: {data.get('error', 'Failed to fetch price')}"
                
        elif tool_name == "get_crypto_history":
            symbol = arguments.get("symbol", "").upper()
            if not symbol:
                raise ValueError("Symbol is required")
                
            timeframe = arguments.get("timeframe", "1h")
            limit = arguments.get("limit", 10)
            
            logger.info(f"Fetching {limit} candles for {symbol} with {timeframe} timeframe")
            
            # Call your existing API
            response = requests.get(
                f"http://localhost:8000/ohlcv/{symbol}",
                params={"timeframe": timeframe, "limit": limit},
                timeout=10
            )
            data = response.json()
            
            if data.get("success"):
                candles = data["data"]
                actual_count = len(candles)
                
                logger.info(f"Received {actual_count} candles from API")
                
                result_text = f"📊 **{symbol} Historical Data ({timeframe})**\n"
                result_text += f"**Requested:** {limit} candles | **Received:** {actual_count} candles\n\n"
                
                # Show ALL candles, not just last 5
                for i, candle in enumerate(candles):
                    timestamp = candle.get('timestamp', 'N/A')
                    
                    # Format timestamp based on timeframe
                    if timeframe == "1d":
                        # For daily data, show full date
                        if 'T' in timestamp:
                            date_part = timestamp.split('T')[0]
                            result_text += f"**{date_part}** - "
                        else:
                            result_text += f"**{timestamp}** - "
                    else:
                        # For intraday, show time only
                        if 'T' in timestamp:
                            time_part = timestamp.split('T')[1].split('.')[0]
                            result_text += f"**{time_part}** - "
                        else:
                            result_text += f"**{timestamp}** - "
                    
                    result_text += (
                        f"O:${candle.get('open', 0):,.2f} "
                        f"H:${candle.get('high', 0):,.2f} "
                        f"L:${candle.get('low', 0):,.2f} "
                        f"C:${candle.get('close', 0):,.2f}\n"
                    )
                    
                    # Add separator every 5 candles for readability
                    if (i + 1) % 5 == 0 and (i + 1) < actual_count:
                        result_text += "---\n"
                
                # Add summary if we have multiple candles
                if actual_count > 1:
                    first_candle = candles[0]
                    last_candle = candles[-1]
                    price_change = last_candle.get('close', 0) - first_candle.get('close', 0)
                    percent_change = (price_change / first_candle.get('close', 1)) * 100
                    
                    result_text += f"\n**Summary:** {percent_change:+.2f}% change over {actual_count} periods"
                    
            else:
                result_text = f"❌ Error: {data.get('error', 'Failed to fetch historical data')}"
                
        else:
            result_text = f"❌ Unknown tool: {tool_name}"
        
        # Success response
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": result_text
                    }
                ]
            }
        }
        
    except Exception as e:
        logger.error(f"Tool execution error: {e}")
        # Error response
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": -32000,
                "message": f"Tool execution failed: {str(e)}"
            }
        }

def main():
    """Main MCP server loop"""
    logger.info("🚀 Crypto MCP Server Starting...")
    
    try:
        while True:
            message = read_message()
            if not message:
                logger.info("No message received, exiting")
                break
                
            logger.info(f"Received message: {json.dumps(message)}")
            
            # Extract message ID safely
            message_id = message.get("id")
            method = message.get("method")
            
            # Handle different message types
            if method == "initialize":
                if message_id is not None:
                    handle_initialize(message_id)
                else:
                    logger.error("Initialize message missing ID")
                    
            elif method == "tools/list":
                if message_id is not None:
                    handle_tools_list(message_id)
                else:
                    logger.error("Tools/list message missing ID")
                    
            elif method == "tools/call":
                if message_id is not None:
                    tool_name = message["params"]["name"]
                    arguments = message["params"]["arguments"]
                    response = handle_tool_call(message_id, tool_name, arguments)
                    write_message(response)
                else:
                    logger.error("Tools/call message missing ID")
                    
            elif method == "ping":
                # Handle ping with proper ID
                if message_id is not None:
                    response = {
                        "jsonrpc": "2.0",
                        "id": message_id,
                        "result": {}
                    }
                    write_message(response)
                    
            elif method == "shutdown":
                # Handle shutdown
                if message_id is not None:
                    response = {
                        "jsonrpc": "2.0",
                        "id": message_id,
                        "result": None
                    }
                    write_message(response)
                break
                
            else:
                # Unknown method - respond with error but only if we have an ID
                if message_id is not None:
                    response = {
                        "jsonrpc": "2.0",
                        "id": message_id,
                        "error": {
                            "code": -32601,
                            "message": f"Method not found: {method}"
                        }
                    }
                    write_message(response)
                else:
                    logger.error(f"Unknown method without ID: {method}")
                    
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
    finally:
        logger.info("Crypto MCP Server Stopped")

if __name__ == "__main__":
    main()