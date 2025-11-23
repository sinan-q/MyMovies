import httpx
import os
import asyncio
from .tmdb_cache import TMDBCacheService
from backend.utils.timing import log_execution_time

class TMDBService:
    def __init__(self):
        self.api_key = os.getenv("TMDB_API_KEY")
        self.base_url = "https://api.themoviedb.org/3"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json;charset=utf-8"
        }
        # For v3 API key as query param
        self.params = {"api_key": self.api_key}
        
        # Initialize cache service
        self.cache = TMDBCacheService()
        
        # Cache for trending results
        self.trending_movies_cache = {'data': None, 'timestamp': 0}
        self.trending_tv_cache = {'data': None, 'timestamp': 0}
        self.CACHE_DURATION = 24 * 60 * 60  # 24 hours in seconds
        
        # Async client
        self.client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        await self.client.aclose()

    @log_execution_time
    async def search_movies(self, query: str):
        url = f"{self.base_url}/search/movie"
        # print(f"TMDB Request: {url} (query={query})", flush=True)
        response = await self.client.get(url, params={**self.params, "query": query})
        response.raise_for_status()
        return response.json()

    @log_execution_time
    async def search_multi(self, query: str):
        url = f"{self.base_url}/search/multi"
        # print(f"TMDB Request: {url} (query={query})", flush=True)
        response = await self.client.get(url, params={**self.params, "query": query})
        response.raise_for_status()
        return response.json()

    @log_execution_time
    async def get_movie_details(self, movie_id: int):
        # Check cache first
        cached_data = self.cache.get_cached_item(movie_id, 'movie')
        if cached_data:
            return cached_data
        
        # Cache miss - fetch from TMDB
        url = f"{self.base_url}/movie/{movie_id}"
        # Append credits to get cast/crew
        # print(f"TMDB Request: {url}", flush=True)
        response = await self.client.get(url, params={**self.params, "append_to_response": "credits,keywords"})
        response.raise_for_status()
        data = response.json()
        
        # Store in cache
        self.cache.cache_item(movie_id, 'movie', data)
        
        return data

    @log_execution_time
    async def get_tv_details(self, tv_id: int):
        # Check cache first
        cached_data = self.cache.get_cached_item(tv_id, 'tv')
        if cached_data:
            return cached_data
        
        # Cache miss - fetch from TMDB
        url = f"{self.base_url}/tv/{tv_id}"
        # Append credits to get cast/crew
        # print(f"TMDB Request: {url}", flush=True)
        response = await self.client.get(url, params={**self.params, "append_to_response": "credits,keywords"})
        response.raise_for_status()
        data = response.json()
        
        # Store in cache
        self.cache.cache_item(tv_id, 'tv', data)
        
        return data

    @log_execution_time
    async def get_trending_movies(self):
        """Get trending movies for the week (cached for 24h)"""
        import time
        current_time = time.time()
        
        if (self.trending_movies_cache['data'] is not None and 
            current_time - self.trending_movies_cache['timestamp'] < self.CACHE_DURATION):
            print("Using cached TMDB trending movies", flush=True)
            return self.trending_movies_cache['data']
            
        print("Fetching trending movies from TMDB...", flush=True)
        url = f"{self.base_url}/trending/movie/week"
        # print(f"TMDB Request: {url}", flush=True)
        response = await self.client.get(url, params=self.params)
        response.raise_for_status()
        data = response.json()
        
        self.trending_movies_cache = {
            'data': data,
            'timestamp': current_time
        }
        return data

    @log_execution_time
    async def get_trending_tv(self):
        """Get trending TV shows for the week (cached for 24h)"""
        import time
        current_time = time.time()
        
        if (self.trending_tv_cache['data'] is not None and 
            current_time - self.trending_tv_cache['timestamp'] < self.CACHE_DURATION):
            print("Using cached TMDB trending TV", flush=True)
            return self.trending_tv_cache['data']
            
        print("Fetching trending TV from TMDB...", flush=True)
        url = f"{self.base_url}/trending/tv/week"
        # print(f"TMDB Request: {url}", flush=True)
        response = await self.client.get(url, params=self.params)
        response.raise_for_status()
        data = response.json()
        
        self.trending_tv_cache = {
            'data': data,
            'timestamp': current_time
        }
        return data

    @log_execution_time
    async def get_person_details(self, person_id: int):
        # Check cache first
        cached_data = self.cache.get_cached_item(person_id, 'person')
        if cached_data:
            return cached_data
        
        # Cache miss - fetch from TMDB
        url = f"{self.base_url}/person/{person_id}"
        # print(f"TMDB Request: {url}", flush=True)
        response = await self.client.get(url, params={**self.params, "append_to_response": "movie_credits,tv_credits,external_ids"})
        response.raise_for_status()
        data = response.json()
        
        # Store in cache
        self.cache.cache_item(person_id, 'person', data)
        
        return data
