from fastapi import APIRouter, HTTPException
from typing import Optional
from backend.dependencies import db_service, recommendation_engine, enriched_cache
import numpy as np
import traceback

router = APIRouter()

@router.get("/recommend")
async def recommend_movies(query: Optional[str] = None):
    try:
        print(f"Recommend request for query: {query}", flush=True)
        import asyncio
        
        # Parallel Fetch: User Ratings, Watchlist, Timestamp
        ratings_task = db_service.get_user_ratings_async()
        watchlist_task = db_service.get_watchlist_async()
        timestamp_task = db_service.get_latest_rating_timestamp_async()
        
        user_ratings, to_watch_list, latest_rating_timestamp = await asyncio.gather(
            ratings_task, watchlist_task, timestamp_task
        )
        
        # 1. Determine Search Vector
        search_vector = None
        query_vector = None
        taste_vector = None
        
        # Calculate query embedding if query exists
        if query and query.strip():
            print(f"Encoding query: {query}", flush=True)
            query_vector = recommendation_engine.model.encode(query, normalize_embeddings=True).tolist()
        
        # Check Recommendation Cache
        cache_key = f"recommendations:{query if query else ''}"
        cached_data = enriched_cache.get(
            cache_key,
            rating_timestamp=str(latest_rating_timestamp),
            chroma_timestamp=recommendation_engine.last_collection_update_timestamp
        )
        
        if cached_data is not None:
            print(f"Using cached recommendations for query: '{query}'", flush=True)
            return {"results": cached_data}
            
        print(f"Cache miss for query '{query}'. Recalculating...", flush=True)
        
        # Get user vectors (cached if possible)
        taste_vector, dislike_vector = await recommendation_engine.get_user_vectors_async(user_ratings, latest_rating_timestamp)
        
        # Blend vectors
        if query_vector is not None and taste_vector is not None:
            print("Blending query vector (50%) with taste vector (50%)", flush=True)
            search_vector = (0.5 * np.array(query_vector) + 0.5 * np.array(taste_vector))
        elif taste_vector is not None:
            print("Using taste vector only", flush=True)
            search_vector = np.array(taste_vector)
        elif query_vector is not None:
            print("Using query vector only", flush=True)
            search_vector = np.array(query_vector)
            
        # Apply Dislike Penalty
        if search_vector is not None and dislike_vector is not None:
            print("Applying dislike penalty...", flush=True)
            penalty_weight = 0.3
            search_vector = search_vector - (penalty_weight * np.array(dislike_vector))
            
        # Convert back to list for Chroma
        if search_vector is not None:
            search_vector = search_vector.tolist()
        
        # If we have a search vector, use it
        if search_vector is not None:
            print(f"Searching by vector... Type: {type(search_vector)}", flush=True)
            vector_results = await recommendation_engine.search_by_vector_async(search_vector, n_results=20)
        else:
            # Fallback: return empty results or could return popular movies
            print("No query or taste data available", flush=True)
            return {"results": []}
        
        ids = vector_results['ids'][0]
        distances = vector_results['distances'][0]
        metadatas = vector_results['metadatas'][0] if 'metadatas' in vector_results else [{}] * len(ids)
        print(f"Found {len(ids)} candidate movies")
        
        # Filter out watched/rated movies
        exclude_keys = set(user_ratings.keys()) | to_watch_list
        
        # Helper function to process a single result
        async def process_result(i, composite_id):
            # Check if already rated/watched
            if composite_id in exclude_keys:
                return None
                
            try:
                # Parse composite ID
                if ':' in composite_id:
                    media_type, item_id = composite_id.split(':')
                else:
                    media_type = 'movie'
                    item_id = composite_id
                
                # Use metadata if available to avoid API call
                metadata = metadatas[i] if i < len(metadatas) else {}
                
                if metadata and 'title' in metadata:
                    # Construct details from metadata
                    details = {
                        'id': int(item_id),
                        'title': metadata.get('title'),
                        'name': metadata.get('title'), # For TV compatibility
                        'overview': metadata.get('overview'),
                        'poster_path': metadata.get('poster_path'),
                        'backdrop_path': metadata.get('backdrop_path'),
                        'release_date': metadata.get('release_date'),
                        'first_air_date': metadata.get('release_date'), # For TV compatibility
                        'media_type': metadata.get('media_type', media_type),
                        'popularity': metadata.get('popularity'),
                        'vote_average': metadata.get('vote_average')
                    }
                else:
                    # Fallback to API if metadata missing
                    print(f"Metadata missing for {composite_id}, fetching from API...", flush=True)
                    from backend.dependencies import tmdb_service
                    
                    if media_type == 'tv':
                        details = await tmdb_service.get_tv_details(int(item_id))
                        if 'name' in details and 'title' not in details:
                            details['title'] = details['name']
                        if 'first_air_date' in details and 'release_date' not in details:
                            details['release_date'] = details['first_air_date']
                        details['media_type'] = 'tv'
                    else:
                        details = await tmdb_service.get_movie_details(int(item_id))
                        details['media_type'] = 'movie'
                
                # Calculate Match Score
                if i < len(distances):
                    dist = distances[i]
                    match_score = max(0, min(100, (1 - dist/2) * 100))
                    details['match_score'] = round(match_score)
                
                return details
            except Exception as e:
                print(f"Error fetching details for {composite_id}: {e}")
                return None

        # Process all results in parallel
        movies = await asyncio.gather(*[process_result(i, cid) for i, cid in enumerate(ids)])
        movies = [m for m in movies if m is not None]
                
        # Limit to top 10
        movies = movies[:10]
        
        # Update Cache
        enriched_cache.set(
            cache_key,
            movies,
            rating_timestamp=str(latest_rating_timestamp),
            chroma_timestamp=recommendation_engine.last_collection_update_timestamp
        )
        
        return {"results": movies}
    except Exception as e:
        print("ERROR in recommend_movies:")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
