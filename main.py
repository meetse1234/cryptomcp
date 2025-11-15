from src.server import server
import uvicorn
from config import settings

if __name__ == "__main__":
    uvicorn.run(
        "main:server.app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )