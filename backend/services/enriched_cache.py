import json
import os
from typing import Optional, Any
from backend.services.db_connection import get_db_connection

class EnrichedCacheService:
    """Service for caching enriched results (trending, lists, recommendations)"""
    
    def __init__(self):
        # In-memory cache for instant lookups
        self._memory_cache = {}  # {cache_key: {'data': [...], 'rating_ts': ..., 'watchlist_ts': ..., 'chroma_ts': ...}}
        
    def get_connection(self):
        """Get database connection"""
        return get_db_connection()
    
    def get(
        self,
        cache_key: str,
        rating_timestamp: Optional[str] = None,
        watchlist_timestamp: Optional[str] = None,
        chroma_timestamp: Optional[float] = None
    ) -> Optional[list]:
        """
        Get cached data if it's still valid.
        
        Returns None if:
        - Cache doesn't exist
        - Any of the provided timestamps don't match
        
        Args:
            cache_key: Unique identifier for the cache entry
            rating_timestamp: Current user ratings timestamp (for invalidation)
            watchlist_timestamp: Current watchlist timestamp (for invalidation)
            chroma_timestamp: Current ChromaDB update timestamp (for invalidation)
        """
        # Check in-memory cache first
        if cache_key in self._memory_cache:
            cached = self._memory_cache[cache_key]
            
            # Validate timestamps
            timestamps_valid = True
            if rating_timestamp is not None and str(cached.get('rating_ts')) != str(rating_timestamp):
                timestamps_valid = False
            if watchlist_timestamp is not None and str(cached.get('watchlist_ts')) != str(watchlist_timestamp):
                timestamps_valid = False
            if chroma_timestamp is not None and cached.get('chroma_ts') != chroma_timestamp:
                timestamps_valid = False
            
            if timestamps_valid:
                # print(f"[EnrichedCache] Memory hit for {cache_key}", flush=True)
                return cached['data']
            else:
                # Timestamps don't match, invalidate memory cache
                del self._memory_cache[cache_key]
        
        # Fallback to DB cache
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('''
                    SELECT data, rating_timestamp, watchlist_timestamp, chroma_timestamp
                    FROM enriched_cache
                    WHERE cache_key = %s
                ''', (cache_key,))
                
                row = cursor.fetchone()
                if not row:
                    return None
                
                # Check if timestamps match (only check if provided)
                if rating_timestamp is not None and str(row['rating_timestamp']) != str(rating_timestamp):
                    return None
                if watchlist_timestamp is not None and str(row['watchlist_timestamp']) != str(watchlist_timestamp):
                    return None
                if chroma_timestamp is not None and row['chroma_timestamp'] != chroma_timestamp:
                    return None
                
                # Timestamps match, parse and cache in memory
                try:
                    data = json.loads(row['data'])
                    
                    # Store in memory for next time
                    self._memory_cache[cache_key] = {
                        'data': data,
                        'rating_ts': row['rating_timestamp'],
                        'watchlist_ts': row['watchlist_timestamp'],
                        'chroma_ts': row['chroma_timestamp']
                    }
                    
                    return data
                except json.JSONDecodeError:
                    return None
    
    def set(
        self,
        cache_key: str,
        data: list,
        rating_timestamp: Optional[str] = None,
        watchlist_timestamp: Optional[str] = None,
        chroma_timestamp: Optional[float] = None
    ):
        """
        Store enriched data in cache.
        
        Args:
            cache_key: Unique identifier for the cache entry
            data: List of enriched results to cache
            rating_timestamp: Current user ratings timestamp
            watchlist_timestamp: Current watchlist timestamp
            chroma_timestamp: Current ChromaDB update timestamp
        """
        # Update memory cache
        self._memory_cache[cache_key] = {
            'data': data,
            'rating_ts': rating_timestamp,
            'watchlist_ts': watchlist_timestamp,
            'chroma_ts': chroma_timestamp
        }
        
        # Persist to DB
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('''
                    INSERT INTO enriched_cache
                    (cache_key, data, rating_timestamp, watchlist_timestamp, chroma_timestamp, created_at)
                    VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                    ON CONFLICT (cache_key)
                    DO UPDATE SET 
                        data = EXCLUDED.data,
                        rating_timestamp = EXCLUDED.rating_timestamp,
                        watchlist_timestamp = EXCLUDED.watchlist_timestamp,
                        chroma_timestamp = EXCLUDED.chroma_timestamp,
                        created_at = EXCLUDED.created_at
                ''', (
                    cache_key,
                    json.dumps(data),
                    rating_timestamp,
                    watchlist_timestamp,
                    chroma_timestamp
                ))
                conn.commit()
    
    def invalidate(self, cache_key: str):
        """Remove a specific cache entry"""
        # Remove from memory
        if cache_key in self._memory_cache:
            del self._memory_cache[cache_key]
        
        # Remove from DB
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('DELETE FROM enriched_cache WHERE cache_key = %s', (cache_key,))
                conn.commit()
    
    def clear_all(self):
        """Clear all enriched cache entries"""
        # Clear memory
        self._memory_cache.clear()
        
        # Clear DB
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('DELETE FROM enriched_cache')
                conn.commit()
