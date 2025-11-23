import json
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from backend.services.db_connection import get_db_connection

class TMDBCacheService:
    def __init__(self):
        pass
    
    def get_connection(self):
        """Get database connection"""
        return get_db_connection()
    
    def get_cached_item(self, item_id: int, media_type: str) -> Optional[Dict[str, Any]]:
        """Get cached TMDB data if valid, otherwise return None"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    'SELECT tmdb_data, cached_at FROM tmdb_cache WHERE id = %s AND media_type = %s',
                    (item_id, media_type)
                )
                result = cursor.fetchone()
                
                if not result:
                    return None
                
                tmdb_data = json.loads(result['tmdb_data'])
                cached_at = result['cached_at']
                
                # Check if cache is still valid
                if self._is_cache_valid(tmdb_data, cached_at, media_type):
                    return tmdb_data
                else:
                    return None
    
    def cache_item(self, item_id: int, media_type: str, data: Dict[str, Any]):
        """Store TMDB data in cache"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('''
                    INSERT INTO tmdb_cache (id, media_type, tmdb_data, cached_at)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (id, media_type)
                    DO UPDATE SET tmdb_data = EXCLUDED.tmdb_data, cached_at = EXCLUDED.cached_at
                ''', (item_id, media_type, json.dumps(data), datetime.now()))
                conn.commit()
    
    def _is_cache_valid(self, data: Dict[str, Any], cached_at: datetime, media_type: str) -> bool:
        """Check if cached data is still valid based on smart duration logic"""
        cache_duration = self._get_cache_duration(media_type, data)
        age = datetime.now() - cached_at
        return age < cache_duration
    
    def _get_cache_duration(self, media_type: str, data: Dict[str, Any]) -> timedelta:
        """Determine cache duration based on content age and status"""
        if media_type == 'movie':
            return self._get_movie_cache_duration(data)
        else:  # TV
            return self._get_tv_cache_duration(data)
    
    def _get_movie_cache_duration(self, data: Dict[str, Any]) -> timedelta:
        """Smart cache duration for movies based on release date"""
        release = data.get('release_date')
        if not release:
            return timedelta(days=1)  # No date, cache briefly
        
        try:
            release_date = datetime.strptime(release, '%Y-%m-%d')
            age_days = (datetime.now() - release_date).days
            
            if age_days < 0:  # Future release
                return timedelta(days=1)
            elif age_days < 90:  # < 3 months
                return timedelta(weeks=1)
            elif age_days < 365:  # < 1 year
                return timedelta(weeks=2)
            elif age_days < 1095:  # < 3 years
                return timedelta(days=30)
            else:  # Old movie
                return timedelta(days=90)
        except:
            return timedelta(days=7)  # Fallback
    
    def _get_tv_cache_duration(self, data: Dict[str, Any]) -> timedelta:
        """Smart cache duration for TV based on status and last air date"""
        status = data.get('status', '')
        
        # Ongoing shows: cache for 1 day
        if status in ['Returning Series', 'In Production', 'Planned']:
            return timedelta(days=1)
        
        # For ended/canceled shows, check how recent
        last_air = data.get('last_air_date')
        if not last_air:
            return timedelta(weeks=1)  # No date, cache briefly
        
        try:
            last_date = datetime.strptime(last_air, '%Y-%m-%d')
            age_days = (datetime.now() - last_date).days
            
            if age_days < 365:  # < 1 year
                return timedelta(weeks=2)
            elif age_days < 1825:  # < 5 years
                return timedelta(days=30)
            else:  # Old show
                return timedelta(days=90)
        except:
            return timedelta(weeks=1)  # Fallback
    
    def clear_cache(self):
        """Clear all cached data (admin function)"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute('DELETE FROM tmdb_cache')
                conn.commit()
                print("TMDB cache cleared", flush=True)
