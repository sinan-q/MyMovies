from services.tmdb import TMDBService
from services.engine import RecommendationEngine
from services.database import DatabaseService
from services.enriched_cache import EnrichedCacheService
from dotenv import load_dotenv

load_dotenv()

# Initialize Services
tmdb_service = TMDBService()
recommendation_engine = RecommendationEngine()
db_service = DatabaseService()
enriched_cache = EnrichedCacheService()
