import time
import logging
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("performance")

class PerformanceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Process request
        response = await call_next(request)
        
        # Calculate duration
        process_time = (time.time() - start_time) * 1000
        
        # Log slow requests (> 500ms)
        if process_time > 500:
            logger.warning(f"SLOW REQUEST: {request.method} {request.url.path} took {process_time:.2f}ms")
        else:
            logger.info(f"Request: {request.method} {request.url.path} took {process_time:.2f}ms")
            
        return response
