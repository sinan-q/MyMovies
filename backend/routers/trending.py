from fastapi import APIRouter, HTTPException, BackgroundTasks
from backend.dependencies import tmdb_service, db_service, recommendation_engine, enriched_cache
from backend.tasks import process_and_embed_movies
import numpy as np
import traceback

router = APIRouter()

@router.get("/trending/movies")
async def get_trending_movies(background_tasks: BackgroundTasks):
    """Get trending movies with match scores based on user taste"""
    try:
        import asyncio
        
        # Parallel Fetch: Timestamp, Trending Movies
        timestamp_task = db_service.get_latest_rating_timestamp_async()
        trending_task = tmdb_service.get_trending_movies()
        
        latest_rating_timestamp, tmdb_results = await asyncio.gather(timestamp_task, trending_task)
        
        # Check enriched cache
        cached_data = enriched_cache.get(
            "trending_movies",
            rating_timestamp=str(latest_rating_timestamp)
        )
        
        if cached_data is not None:
            print("Using cached enriched trending movies", flush=True)
            return {"results": cached_data}

        print("Enriched cache invalid (taste changed or empty), recalculating...", flush=True)

        movies = tmdb_results.get('results', [])
        
        # Parallel Fetch: User Ratings, Watchlist
        ratings_task = db_service.get_user_ratings_async()
        watchlist_task = db_service.get_watchlist_async()
        
        user_ratings, to_watch_list = await asyncio.gather(ratings_task, watchlist_task)
        
        # Trigger background embedding
        background_tasks.add_task(process_and_embed_movies, movies)
        
        # Get user vectors (cached if possible)
        taste_vector, _ = await recommendation_engine.get_user_vectors_async(user_ratings, latest_rating_timestamp)
        
        # Enrich movies with user data and match scores
        for movie in movies:
            key = f"movie:{movie['id']}"
            if key in user_ratings:
                movie['user_rating'] = user_ratings[key]
            movie['in_watchlist'] = key in to_watch_list
            
            # Remove old match_score if it exists (to ensure clean state)
            if 'match_score' in movie:
                del movie['match_score']
            
            # Calculate match score if taste vector exists
            if taste_vector is not None:
                movie_emb = await recommendation_engine.get_embedding_async(key)
                if movie_emb is not None:
                    # Cosine similarity
                    similarity = np.dot(taste_vector, movie_emb) / (np.linalg.norm(taste_vector) * np.linalg.norm(movie_emb))
                    match_score = max(0, min(100, similarity * 100))
                    movie['match_score'] = round(match_score)
        
        # Update enriched cache
        enriched_cache.set(
            "trending_movies",
            movies[:20],
            rating_timestamp=str(latest_rating_timestamp)
        )
        
        return {"results": movies[:20]}  # Limit to 20
    except Exception as e:
        print(f"Error in get_trending_movies: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/trending/tv")
async def get_trending_tv(background_tasks: BackgroundTasks):
    """Get trending TV shows with match scores based on user taste"""
    try:
        import asyncio
        
        # Parallel Fetch: Timestamp, Trending TV
        timestamp_task = db_service.get_latest_rating_timestamp_async()
        trending_task = tmdb_service.get_trending_tv()
        
        latest_rating_timestamp, tmdb_results = await asyncio.gather(timestamp_task, trending_task)
        
        # Check enriched cache
        cached_data = enriched_cache.get(
            "trending_tv",
            rating_timestamp=str(latest_rating_timestamp)
        )
        
        if cached_data is not None:
            print("Using cached enriched trending TV", flush=True)
            return {"results": cached_data}

        print("Enriched cache invalid (taste changed or empty), recalculating...", flush=True)

        shows = tmdb_results.get('results', [])
        
        # Parallel Fetch: User Ratings, Watchlist
        ratings_task = db_service.get_user_ratings_async()
        watchlist_task = db_service.get_watchlist_async()
        
        user_ratings, to_watch_list = await asyncio.gather(ratings_task, watchlist_task)
        
        # Trigger background embedding
        background_tasks.add_task(process_and_embed_movies, shows)
        
        # Get user vectors (cached if possible)
        taste_vector, _ = await recommendation_engine.get_user_vectors_async(user_ratings, latest_rating_timestamp)
        
        # Enrich shows with user data and match scores
        for show in shows:
            key = f"tv:{show['id']}"
            if key in user_ratings:
                show['user_rating'] = user_ratings[key]
            show['in_watchlist'] = key in to_watch_list
            
            # Remove old match_score if it exists (to ensure clean state)
            if 'match_score' in show:
                del show['match_score']
            
            # Calculate match score if taste vector exists
            if taste_vector is not None:
                show_emb = await recommendation_engine.get_embedding_async(key)
                if show_emb is not None:
                    # Cosine similarity
                    similarity = np.dot(taste_vector, show_emb) / (np.linalg.norm(taste_vector) * np.linalg.norm(show_emb))
                    match_score = max(0, min(100, similarity * 100))
                    show['match_score'] = round(match_score)
        
        # Update enriched cache
        enriched_cache.set(
            "trending_tv",
            shows[:20],
            rating_timestamp=str(latest_rating_timestamp)
        )
        
        return {"results": shows[:20]}  # Limit to 20
    except Exception as e:
        print(f"Error in get_trending_tv: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
