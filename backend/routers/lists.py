from fastapi import APIRouter, HTTPException, BackgroundTasks
from backend.dependencies import tmdb_service, db_service, recommendation_engine, enriched_cache
from backend.tasks import process_and_embed_movies
import numpy as np

router = APIRouter()

@router.get("/list/watched")
async def get_watched_list():
    try:
        import asyncio
        
        # Get latest rating timestamp for caching
        latest_rating_timestamp = await db_service.get_latest_rating_timestamp_async()
        
        # Check enriched cache
        cached_data = enriched_cache.get(
            "watched_list",
            rating_timestamp=str(latest_rating_timestamp)
        )
        
        if cached_data is not None:
            print("Using cached watched list", flush=True)
            return {"results": cached_data}
            
        print("Calculating watched list (cache miss)...", flush=True)

        # Parallel Fetch: Detailed Ratings, Watchlist, User Ratings
        detailed_ratings_task = db_service.get_detailed_ratings_async()
        watchlist_task = db_service.get_watchlist_async()
        user_ratings_task = db_service.get_user_ratings_async()
        
        detailed_ratings, to_watch_list, user_ratings = await asyncio.gather(
            detailed_ratings_task, watchlist_task, user_ratings_task
        )
        
        # Calculate taste vector for match scoring
        taste_vector, _ = await recommendation_engine.get_user_vectors_async(user_ratings, latest_rating_timestamp)
        
        # Helper function to fetch details for a single item
        async def fetch_item_details(item):
            movie_id = item['movie_id']
            rating = item['rating']
            media_type = item.get('media_type', 'movie')
            
            try:
                if media_type == 'tv':
                    details = await tmdb_service.get_tv_details(int(movie_id))
                    # Normalize TV details
                    if 'name' in details and 'title' not in details:
                        details['title'] = details['name']
                    if 'first_air_date' in details and 'release_date' not in details:
                        details['release_date'] = details['first_air_date']
                else:
                    details = await tmdb_service.get_movie_details(int(movie_id))
                    
                # Add user rating and watchlist status
                details['user_rating'] = rating
                details['in_watchlist'] = f"{media_type}:{movie_id}" in to_watch_list
                details['media_type'] = media_type # Ensure media_type is set
                
                # Calculate match score if taste vector exists
                if taste_vector is not None:
                    movie_emb = await recommendation_engine.get_embedding_async(f"{media_type}:{movie_id}")
                    if movie_emb is not None:
                        # Cosine similarity
                        similarity = np.dot(taste_vector, movie_emb) / (np.linalg.norm(taste_vector) * np.linalg.norm(movie_emb))
                        match_score = max(0, min(100, similarity * 100))
                        details['match_score'] = round(match_score)
                
                return details
            except Exception as e:
                print(f"Error fetching details for watched item {movie_id} ({media_type}): {e}")
                return None

        # Fetch all item details in parallel
        movies = await asyncio.gather(*[fetch_item_details(item) for item in detailed_ratings])
        movies = [m for m in movies if m is not None]
        
        # Update enriched cache
        enriched_cache.set(
            "watched_list",
            movies,
            rating_timestamp=str(latest_rating_timestamp)
        )
        
        return {"results": movies}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/list/towatch")
async def get_towatch_list():
    try:
        import asyncio
        
        # Parallel Fetch: Timestamps
        rating_ts_task = db_service.get_latest_rating_timestamp_async()
        watchlist_ts_task = db_service.get_latest_watchlist_timestamp_async()
        
        latest_rating_timestamp, latest_watchlist_timestamp = await asyncio.gather(rating_ts_task, watchlist_ts_task)
        
        # Check enriched cache
        cached_data = enriched_cache.get(
            "towatch_list",
            rating_timestamp=str(latest_rating_timestamp),
            watchlist_timestamp=str(latest_watchlist_timestamp)
        )
        
        if cached_data is not None:
            print("Using cached to-watch list", flush=True)
            return {"results": cached_data}
            
        print("Calculating to-watch list (cache miss)...", flush=True)

        # Parallel Fetch: User Ratings, Detailed Watchlist
        user_ratings_task = db_service.get_user_ratings_async()
        detailed_watchlist_task = db_service.get_detailed_watchlist_async()
        
        user_ratings, detailed_watchlist = await asyncio.gather(user_ratings_task, detailed_watchlist_task)
        
        # Calculate taste vector for match scoring
        taste_vector, _ = await recommendation_engine.get_user_vectors_async(user_ratings, latest_rating_timestamp)
        
        # Helper function to fetch details for a single item
        async def fetch_item_details(item):
            movie_id = item['movie_id']
            media_type = item.get('media_type', 'movie')
            
            try:
                if media_type == 'tv':
                    details = await tmdb_service.get_tv_details(int(movie_id))
                    # Normalize TV details
                    if 'name' in details and 'title' not in details:
                        details['title'] = details['name']
                    if 'first_air_date' in details and 'release_date' not in details:
                        details['release_date'] = details['first_air_date']
                else:
                    details = await tmdb_service.get_movie_details(int(movie_id))
                    
                # Add user rating and watchlist status if exists
                key = f"{media_type}:{movie_id}"
                if key in user_ratings:
                    details['user_rating'] = user_ratings[key]
                details['in_watchlist'] = True
                details['media_type'] = media_type
                
                # Calculate match score if taste vector exists
                if taste_vector is not None:
                    movie_emb = await recommendation_engine.get_embedding_async(f"{media_type}:{movie_id}")
                    if movie_emb is not None:
                        # Cosine similarity
                        similarity = np.dot(taste_vector, movie_emb) / (np.linalg.norm(taste_vector) * np.linalg.norm(movie_emb))
                        match_score = max(0, min(100, similarity * 100))
                        details['match_score'] = round(match_score)
                
                return details
            except Exception as e:
                print(f"Error fetching details for to-watch item {movie_id} ({media_type}): {e}")
                return None

        # Fetch all item details in parallel
        movies = await asyncio.gather(*[fetch_item_details(item) for item in detailed_watchlist])
        movies = [m for m in movies if m is not None]
        
        # Update enriched cache
        enriched_cache.set(
            "towatch_list",
            movies,
            rating_timestamp=str(latest_rating_timestamp),
            watchlist_timestamp=str(latest_watchlist_timestamp)
        )
        
        return {"results": movies}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/list/watched")
def add_to_watched(movie_id: int, media_type: str = 'movie', background_tasks: BackgroundTasks = None):
    # Only set to 0 if not already rated (preserve existing rating)
    user_ratings = db_service.get_user_ratings()
    key = f"{media_type}:{movie_id}"
    if key not in user_ratings:
        db_service.add_rating(movie_id, 0, media_type)
        
    # Remove from to-watch list if present
    db_service.remove_from_watchlist(movie_id, media_type)
    
    # Trigger embedding for this movie
    if background_tasks:
        background_tasks.add_task(process_and_embed_movies, [{'id': movie_id, 'media_type': media_type}])
    
    return {"message": "Added to watched"}

@router.post("/list/towatch")
def add_to_towatch(movie_id: int, media_type: str = 'movie', background_tasks: BackgroundTasks = None):
    db_service.add_to_watchlist(movie_id, media_type)
    
    # Trigger embedding for this movie
    if background_tasks:
        background_tasks.add_task(process_and_embed_movies, [{'id': movie_id, 'media_type': media_type}])
    
    return {"message": "Added to to-watch"}
