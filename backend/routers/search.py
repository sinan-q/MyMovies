from fastapi import APIRouter, HTTPException
from backend.dependencies import tmdb_service, db_service, recommendation_engine
import numpy as np

router = APIRouter()

@router.get("/search")
async def search_movies(query: str):
    try:
        import asyncio
        
        # Parallel Fetch: TMDB Search, User Ratings, Watchlist, Timestamp
        search_task = tmdb_service.search_multi(query)
        ratings_task = db_service.get_user_ratings_async()
        watchlist_task = db_service.get_watchlist_async()
        timestamp_task = db_service.get_latest_rating_timestamp_async()
        
        tmdb_results, user_ratings, to_watch_list, latest_rating_timestamp = await asyncio.gather(
            search_task, ratings_task, watchlist_task, timestamp_task
        )
        
        movies = tmdb_results.get('results', [])
        
        # Get user vectors (cached if possible)
        taste_vector, _ = await recommendation_engine.get_user_vectors_async(user_ratings, latest_rating_timestamp)
        
        # Add user ratings and watchlist status to each movie/TV show
        for movie in movies:
            # Ensure media_type is set (it should be from multi-search, but safe fallback)
            media_type = movie.get('media_type', 'movie')
            
            # Skip processing for person results (no ratings/match scores)
            if media_type == 'person':
                continue
                
            key = f"{media_type}:{movie['id']}"
            
            if key in user_ratings:
                movie['user_rating'] = user_ratings[key]
            movie['in_watchlist'] = key in to_watch_list
            
            # Calculate match score
            if taste_vector is not None:
                # Check if we have a full embedding in ChromaDB
                exists = await recommendation_engine.movie_exists_async(key)
                if exists:
                    movie_emb = await recommendation_engine.get_embedding_async(key)
                    if movie_emb is not None:
                        # Cosine similarity with full embedding
                        similarity = np.dot(taste_vector, movie_emb) / (np.linalg.norm(taste_vector) * np.linalg.norm(movie_emb))
                        match_score = max(0, min(100, similarity * 100))
                        movie['match_score'] = round(match_score)
                else:
                    # Calculate ephemeral match score (lightweight, no DB storage)
                    match_score = recommendation_engine.calculate_ephemeral_match_score(movie, taste_vector)
                    if match_score is not None:
                        movie['match_score'] = match_score
                        movie['is_ephemeral'] = True # Flag for UI to potentially show differently
        
        return {"results": movies}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
