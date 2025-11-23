from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from backend.routers import search, details, ratings, recommendations, lists, trending, user

load_dotenv()

app = FastAPI(title="Movie Recommendation Engine")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add Performance Middleware
from backend.middleware.performance import PerformanceMiddleware
app.add_middleware(PerformanceMiddleware)

@app.get("/")
def read_root():
    return {"message": "Movie Recommendation Engine API is running"}

# Include Routers
app.include_router(search.router)
app.include_router(details.router)
app.include_router(ratings.router)
app.include_router(recommendations.router)
app.include_router(lists.router)
app.include_router(trending.router)
app.include_router(user.router)

@app.on_event("shutdown")
async def shutdown_event():
    from backend.dependencies import tmdb_service
    from backend.services.db_connection import close_pool
    await tmdb_service.close()
    close_pool()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
