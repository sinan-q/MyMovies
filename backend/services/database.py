import os
import asyncio
from datetime import datetime
from backend.services.db_connection import get_db_connection
from backend.utils.timing import log_execution_time

class DatabaseService:
    def __init__(self):
        self.init_db()

    async def get_user_ratings_async(self):
        return await asyncio.to_thread(self.get_user_ratings)

    async def get_watchlist_async(self):
        return await asyncio.to_thread(self.get_watchlist)

    async def get_latest_rating_timestamp_async(self):
        return await asyncio.to_thread(self.get_latest_rating_timestamp)

    async def get_latest_watchlist_timestamp_async(self):
        return await asyncio.to_thread(self.get_latest_watchlist_timestamp)

    async def get_detailed_ratings_async(self):
        return await asyncio.to_thread(self.get_detailed_ratings)

    async def get_detailed_watchlist_async(self):
        return await asyncio.to_thread(self.get_detailed_watchlist)

    def get_connection(self):
        return get_db_connection()

    def init_db(self):
        """Initialize the database with required tables"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                # Ratings Table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS ratings (
                        movie_id INTEGER NOT NULL,
                        rating INTEGER NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        media_type TEXT DEFAULT 'movie',
                        PRIMARY KEY (movie_id, media_type)
                    )
                ''')
                
                # Watchlist Table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS watchlist (
                        movie_id INTEGER NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        media_type TEXT DEFAULT 'movie',
                        PRIMARY KEY (movie_id, media_type)
                    )
                ''')
                
                # TMDB Cache Table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS tmdb_cache (
                        id INTEGER NOT NULL,
                        media_type TEXT NOT NULL,
                        tmdb_data TEXT NOT NULL,
                        cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (id, media_type)
                    )
                ''')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_cache_age ON tmdb_cache(cached_at)')
                
                # Enriched Cache Table (for trending, lists, recommendations)
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS enriched_cache (
                        cache_key TEXT PRIMARY KEY,
                        data TEXT NOT NULL,
                        rating_timestamp TEXT,
                        watchlist_timestamp TEXT,
                        chroma_timestamp REAL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                conn.commit()

    @log_execution_time
    def get_user_ratings(self):
        """Return dictionary {f"{media_type}:{movie_id}": rating}"""
        # Check cache
        if hasattr(self, '_user_ratings_cache') and self._user_ratings_cache is not None:
            return self._user_ratings_cache

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('SELECT movie_id, rating, media_type FROM ratings')
                data = {f"{row['media_type']}:{row['movie_id']}": row['rating'] for row in cursor.fetchall()}
                
                # Set cache
                self._user_ratings_cache = data
                return data

    @log_execution_time
    def get_detailed_ratings(self):
        """Return list of dicts with {movie_id, rating, media_type}"""
        # We can reconstruct this from the dict cache to save a DB call
        if hasattr(self, '_user_ratings_cache') and self._user_ratings_cache is not None:
            return [
                {'movie_id': int(k.split(':')[1]), 'rating': v, 'media_type': k.split(':')[0]}
                for k, v in self._user_ratings_cache.items()
            ]

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('SELECT movie_id, rating, media_type FROM ratings')
                return [dict(row) for row in cursor.fetchall()]

    @log_execution_time
    def get_latest_rating_timestamp(self):
        """Return the most recent timestamp from ratings table (Cached for 10s)"""
        import time
        current_time = time.time()
        
        # Check memory cache (10s TTL)
        if (hasattr(self, '_rating_ts_cache') and 
            self._rating_ts_cache['val'] is not None and 
            current_time - self._rating_ts_cache['time'] < 10):
            return self._rating_ts_cache['val']

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('SELECT MAX(timestamp) as last_update FROM ratings')
                result = cursor.fetchone()
                val = result['last_update'] if result and result['last_update'] else None
                
                # Update cache
                self._rating_ts_cache = {'val': val, 'time': current_time}
                return val

    @log_execution_time
    def get_latest_watchlist_timestamp(self):
        """Return the most recent timestamp from watchlist table (Cached for 10s)"""
        import time
        current_time = time.time()
        
        # Check memory cache (10s TTL)
        if (hasattr(self, '_watchlist_ts_cache') and 
            self._watchlist_ts_cache['val'] is not None and 
            current_time - self._watchlist_ts_cache['time'] < 10):
            return self._watchlist_ts_cache['val']

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('SELECT MAX(timestamp) as last_update FROM watchlist')
                result = cursor.fetchone()
                val = result['last_update'] if result and result['last_update'] else None
                
                # Update cache
                self._watchlist_ts_cache = {'val': val, 'time': current_time}
                return val

    @log_execution_time
    def get_watchlist(self):
        """Return set of f"{media_type}:{movie_id}" in watchlist"""
        # Check cache
        if hasattr(self, '_watchlist_cache') and self._watchlist_cache is not None:
            return self._watchlist_cache

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('SELECT movie_id, media_type FROM watchlist')
                data = {f"{row['media_type']}:{row['movie_id']}" for row in cursor.fetchall()}
                
                # Set cache
                self._watchlist_cache = data
                return data
            
    @log_execution_time
    def get_detailed_watchlist(self):
        """Return list of dicts with {movie_id, media_type}"""
        # Reconstruct from set cache
        if hasattr(self, '_watchlist_cache') and self._watchlist_cache is not None:
            return [
                {'movie_id': int(k.split(':')[1]), 'media_type': k.split(':')[0]}
                for k in self._watchlist_cache
            ]

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('SELECT movie_id, media_type FROM watchlist')
                return [dict(row) for row in cursor.fetchall()]

    @log_execution_time
    def add_rating(self, movie_id: int, rating: int, media_type: str = 'movie'):
        """Add or update a movie rating"""
        # Invalidate caches
        self._user_ratings_cache = None
        self._rating_ts_cache = {'val': None, 'time': 0}
        
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                # PostgreSQL: INSERT ... ON CONFLICT DO UPDATE
                cursor.execute('''
                    INSERT INTO ratings (movie_id, rating, media_type, timestamp)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (movie_id, media_type)
                    DO UPDATE SET rating = EXCLUDED.rating, timestamp = EXCLUDED.timestamp
                ''', (movie_id, rating, media_type, datetime.now()))
                conn.commit()

    @log_execution_time
    def add_to_watchlist(self, movie_id: int, media_type: str = 'movie'):
        """Add a movie to the watchlist"""
        # Invalidate caches
        self._watchlist_cache = None
        self._watchlist_ts_cache = {'val': None, 'time': 0}
        
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                # PostgreSQL: INSERT ... ON CONFLICT DO NOTHING
                cursor.execute('''
                    INSERT INTO watchlist (movie_id, media_type, timestamp)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (movie_id, media_type) DO NOTHING
                ''', (movie_id, media_type, datetime.now()))
                conn.commit()

    @log_execution_time
    def remove_from_watchlist(self, movie_id: int, media_type: str = 'movie'):
        """Remove a movie from the watchlist"""
        # Invalidate caches
        self._watchlist_cache = None
        self._watchlist_ts_cache = {'val': None, 'time': 0}
        
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('DELETE FROM watchlist WHERE movie_id = %s AND media_type = %s', (movie_id, media_type))
                conn.commit()

    @log_execution_time
    def clear_data(self):
        """Clear all user data"""
        # Invalidate all caches
        self._user_ratings_cache = None
        self._watchlist_cache = None
        self._rating_ts_cache = {'val': None, 'time': 0}
        self._watchlist_ts_cache = {'val': None, 'time': 0}
        
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('DELETE FROM ratings')
                cursor.execute('DELETE FROM watchlist')
                cursor.execute('DELETE FROM tmdb_cache')
                cursor.execute('DELETE FROM enriched_cache')
                conn.commit()
