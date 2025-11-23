from fastapi import APIRouter, HTTPException
from backend.dependencies import db_service, recommendation_engine

router = APIRouter()

@router.get("/user/state")
def get_user_state():
    """Returns the current user state (ratings and watchlist)"""
    try:
        return {
            "user_ratings": db_service.get_user_ratings(),
            "to_watch_list": list(db_service.get_watchlist())
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/clear_data")
def clear_data():
    db_service.clear_data()
    
    # Also clear the vector database
    try:
        recommendation_engine.reset_collection()
        print("Vector database cleared", flush=True)
    except Exception as e:
        print(f"Error clearing vector database: {e}", flush=True)
        
    return {"message": "User data and vector database cleared successfully"}
