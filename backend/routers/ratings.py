from fastapi import APIRouter, BackgroundTasks
from backend.models import MovieRateRequest
from backend.dependencies import db_service
from backend.tasks import process_and_embed_movies

router = APIRouter()

@router.post("/rate")
def rate_movie(request: MovieRateRequest, background_tasks: BackgroundTasks):
    # Save rating
    db_service.add_rating(request.movie_id, request.rating, request.media_type)
    
    # Remove from to-watch list if it was there
    db_service.remove_from_watchlist(request.movie_id, request.media_type)
    
    # Trigger embedding for this movie
    # Note: process_and_embed_movies expects a dict with 'id' and 'media_type'
    background_tasks.add_task(process_and_embed_movies, [{'id': request.movie_id, 'media_type': request.media_type}])
    
    return {"message": "Rating saved"}
