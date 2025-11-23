from typing import List
import asyncio
from backend.services.tmdb import TMDBService
from backend.services.engine import RecommendationEngine
from backend.dependencies import tmdb_service, recommendation_engine

async def process_and_embed_movies(movies: List[dict]):
    print(f"Starting background embedding for {len(movies)} items...")
    
    added_movies = 0
    added_tv = 0
    
    for movie in movies:
        try:
            # Get ID - handle case where 'id' might not be present
            movie_id = movie.get('id')
            if not movie_id:
                print(f"Skipping item without id: {movie}")
                continue
            
            # Determine media type
            media_type = movie.get('media_type', 'movie')
            composite_key = f"{media_type}:{movie_id}"
            
            # Check if item exists using composite key
            if recommendation_engine.movie_exists(composite_key):
                title = movie.get('title') or movie.get('name', 'Unknown')
                # print(f"Item already exists, skipping: {title} ({composite_key})")
                continue

            # For TV shows, we also need full details for good embeddings (cast, keywords)
            if media_type == 'tv':
                details = await tmdb_service.get_tv_details(movie_id)
                if 'name' in details and 'title' not in details:
                    details['title'] = details['name']
                if 'first_air_date' in details and 'release_date' not in details:
                    details['release_date'] = details['first_air_date']
                details['media_type'] = 'tv'
                recommendation_engine.add_movie(details)
                added_tv += 1
                # print(f"Added TV show: {details.get('title', 'Unknown')}")
            else:
                # For movies, fetch full details
                details = await tmdb_service.get_movie_details(movie_id)
                # Ensure media_type is set
                details['media_type'] = 'movie'
                recommendation_engine.add_movie(details)
                added_movies += 1
                # print(f"Added movie: {details['title']}")
            
            # Rate limiting: wait 400ms between requests to stay under TMDB limits (non-blocking)
            await asyncio.sleep(0.4)
            
        except Exception as e:
            title = movie.get('title') or movie.get('name', 'Unknown')
            print(f"Error adding item {title} ({movie.get('id', 'unknown')}): {e}")
            continue
            
    if added_movies > 0:
        print(f"Added {added_movies} movies")
    if added_tv > 0:
        print(f"Added {added_tv} TV shows")
        
    print("Background embedding complete.")
