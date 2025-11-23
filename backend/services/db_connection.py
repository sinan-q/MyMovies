import os
from urllib.parse import urlparse
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager

# Global connection pool
_pg_pool = None

def init_pool():
    """Initialize the connection pool"""
    global _pg_pool
    if _pg_pool is None:
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            raise ValueError("DATABASE_URL environment variable is not set")
            
        parsed = urlparse(database_url)
        
        _pg_pool = psycopg2.pool.ThreadedConnectionPool(
            minconn=5,
            maxconn=20,
            host=parsed.hostname,
            port=parsed.port or 5432,
            user=parsed.username,
            password=parsed.password,
            database=parsed.path[1:],
            cursor_factory=RealDictCursor
        )
        print("Database connection pool initialized", flush=True)

@contextmanager
def get_db_connection():
    """
    Get a connection from the pool.
    Usage:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(...)
    """
    global _pg_pool
    if _pg_pool is None:
        init_pool()
    
    conn = _pg_pool.getconn()
    try:
        yield conn
    finally:
        _pg_pool.putconn(conn)

def close_pool():
    """Close all connections in the pool"""
    global _pg_pool
    if _pg_pool is not None:
        _pg_pool.closeall()
        _pg_pool = None
        print("Database connection pool closed", flush=True)
