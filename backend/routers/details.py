from fastapi import APIRouter, HTTPException
from backend.dependencies import tmdb_service, db_service, recommendation_engine
import numpy as np

router = APIRouter()

@router.get("/movie/{movie_id}")
async def get_movie_details(movie_id: int):
    try:
        # Parallel Fetch: TMDB Details, User Ratings, Watchlist, Timestamp
        import asyncio
        
        details_task = tmdb_service.get_movie_details(movie_id)
        ratings_task = db_service.get_user_ratings_async()
        watchlist_task = db_service.get_watchlist_async()
        timestamp_task = db_service.get_latest_rating_timestamp_async()
        
        details, user_ratings, to_watch_list, latest_rating_timestamp = await asyncio.gather(
            details_task, ratings_task, watchlist_task, timestamp_task
        )
        
        details['media_type'] = 'movie'
        
        # Lazy Embedding: Add to ChromaDB if not exists (Async)
        composite_key = f"movie:{movie_id}"
        exists = await recommendation_engine.movie_exists_async(composite_key)
        if not exists:
            print(f"Lazy embedding movie: {details['title']}", flush=True)
            # Run in background to not block response
            await recommendation_engine.add_movie_async(details)
        
        # Add user rating and watchlist status
        if composite_key in user_ratings:
            details['user_rating'] = user_ratings[composite_key]
        details['in_watchlist'] = composite_key in to_watch_list
        
        # Calculate Match Score
        taste_vector, _ = await recommendation_engine.get_user_vectors_async(user_ratings, latest_rating_timestamp)
        if taste_vector is not None:
            movie_emb = await recommendation_engine.get_embedding_async(composite_key)
            if movie_emb is not None:
                similarity = np.dot(taste_vector, movie_emb) / (np.linalg.norm(taste_vector) * np.linalg.norm(movie_emb))
                match_score = max(0, min(100, similarity * 100))
                details['match_score'] = round(match_score)
                
        return details
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tv/{tv_id}")
async def get_tv_details(tv_id: int):
    try:
        # Parallel Fetch
        import asyncio
        
        details_task = tmdb_service.get_tv_details(tv_id)
        ratings_task = db_service.get_user_ratings_async()
        watchlist_task = db_service.get_watchlist_async()
        timestamp_task = db_service.get_latest_rating_timestamp_async()
        
        details, user_ratings, to_watch_list, latest_rating_timestamp = await asyncio.gather(
            details_task, ratings_task, watchlist_task, timestamp_task
        )
        
        details['media_type'] = 'tv'
        
        # Lazy Embedding: Add to ChromaDB if not exists
        composite_key = f"tv:{tv_id}"
        exists = await recommendation_engine.movie_exists_async(composite_key)
        if not exists:
            print(f"Lazy embedding TV show: {details['name']}", flush=True)
            # Ensure title/release_date fields exist for embedding
            if 'name' in details and 'title' not in details:
                details['title'] = details['name']
            if 'first_air_date' in details and 'release_date' not in details:
                details['release_date'] = details['first_air_date']
            await recommendation_engine.add_movie_async(details)
        
        # Add user rating and watchlist status
        if composite_key in user_ratings:
            details['user_rating'] = user_ratings[composite_key]
        details['in_watchlist'] = composite_key in to_watch_list
        
        # Calculate Match Score
        taste_vector, _ = await recommendation_engine.get_user_vectors_async(user_ratings, latest_rating_timestamp)
        if taste_vector is not None:
            movie_emb = await recommendation_engine.get_embedding_async(composite_key)
            if movie_emb is not None:
                similarity = np.dot(taste_vector, movie_emb) / (np.linalg.norm(taste_vector) * np.linalg.norm(movie_emb))
                match_score = max(0, min(100, similarity * 100))
                details['match_score'] = round(match_score)
                
        # Normalize title for frontend consistency
        if 'name' in details and 'title' not in details:
            details['title'] = details['name']
            
        # Normalize release_date
        if 'first_air_date' in details and 'release_date' not in details:
            details['release_date'] = details['first_air_date']
            
        # Normalize keywords (TV uses 'results', Movies uses 'keywords')
        if 'keywords' in details and 'results' in details['keywords']:
            details['keywords']['keywords'] = details['keywords']['results']
            
        return details
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/person/{person_id}")
async def get_person_details(person_id: int):
    try:
        details = await tmdb_service.get_person_details(person_id)
        details['media_type'] = 'person'
        return details
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
