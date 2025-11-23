import time
import functools
import logging
import asyncio

logger = logging.getLogger("performance")

def log_execution_time(func):
    """Decorator to log the execution time of synchronous and asynchronous functions"""
    @functools.wraps(func)
    async def wrapper_async(*args, **kwargs):
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            duration = (time.time() - start_time) * 1000
            logger.info(f"call: {func.__qualname__} took {duration:.2f}ms")

    @functools.wraps(func)
    def wrapper_sync(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            duration = (time.time() - start_time) * 1000
            logger.info(f"call: {func.__qualname__} took {duration:.2f}ms")

    if asyncio.iscoroutinefunction(func):
        return wrapper_async
    else:
        return wrapper_sync
