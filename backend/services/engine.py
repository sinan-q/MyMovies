from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.utils import embedding_functions
import os
import asyncio
from backend.utils.timing import log_execution_time

class RecommendationEngine:
    def __init__(self):
        # Use a lightweight multilingual model
        self.model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
        
        # Check if ChromaDB cloud credentials are provided
        chroma_api_key = os.getenv('CHROMA_API_KEY')
        chroma_tenant = os.getenv('CHROMA_TENANT')
        chroma_database = os.getenv('CHROMA_DATABASE')
        
        if chroma_api_key and chroma_tenant and chroma_database:
            # Use ChromaDB Cloud
            print(f"Connecting to ChromaDB Cloud (tenant: {chroma_tenant}, database: {chroma_database})", flush=True)
            self.chroma_client = chromadb.HttpClient(
                host="api.trychroma.com",
                port=8000,
                ssl=True,
                headers={
                    "x-chroma-token": chroma_api_key
                },
                tenant=chroma_tenant,
                database=chroma_database
            )
        else:
            # Use local ChromaDB
            print("Using local ChromaDB (./chroma_db)", flush=True)
            self.chroma_client = chromadb.PersistentClient(path="./chroma_db")
        
        # Cache for user vectors
        self.cached_taste_vector = None
        self.cached_dislike_vector = None
        self.last_calc_timestamp = None
        # Initialize ChromaDB collection with HNSW ANN index for fast nearest‑neighbor search
        self.collection = self.chroma_client.get_or_create_collection(
            name="movies",
            metadata={"hnsw:space": "cosine"}
        )
        
        # Track collection updates for caching
        import time
        self.last_collection_update_timestamp = time.time()

    async def movie_exists_async(self, composite_id: str):
        return await asyncio.to_thread(self.movie_exists, composite_id)

    async def get_embedding_async(self, composite_id: str):
        return await asyncio.to_thread(self.get_embedding, composite_id)
        
    async def get_user_vectors_async(self, user_ratings, latest_rating_timestamp):
        return await asyncio.to_thread(self.get_user_vectors, user_ratings, latest_rating_timestamp)

    async def add_movie_async(self, movie_data):
        return await asyncio.to_thread(self.add_movie, movie_data)

    def create_soup(self, movie_data):
        # Combine fields into a single string
        title = movie_data.get('title', '')
        overview = movie_data.get('overview', '')
        genres = ", ".join([g['name'] for g in movie_data.get('genres', [])])
        
        # Extract top 3 cast
        cast = ", ".join([c['name'] for c in movie_data.get('credits', {}).get('cast', [])[:3]])
        
        # Extract director
        crew = movie_data.get('credits', {}).get('crew', [])
        director = next((c['name'] for c in crew if c['job'] == 'Director'), '')
        
        # Extract extra fields
        tagline = movie_data.get('tagline', '')
        production = ", ".join([p['name'] for p in movie_data.get('production_companies', [])])
        creators = ", ".join([c['name'] for c in movie_data.get('created_by', [])])
        
        # Extract keywords (handle both Movie 'keywords' and TV 'results')
        keywords_data = movie_data.get('keywords', {})
        keywords_list = keywords_data.get('keywords', keywords_data.get('results', []))
        keywords = ", ".join([k['name'] for k in keywords_list])
        soup = f"Title: {title}. Genre: {genres}. Overview: {overview}. Cast: {cast}. Director: {director}. Creators: {creators}. Production: {production}. Tagline: {tagline}. Keywords: {keywords}"
        return soup

    @log_execution_time
    def add_movie(self, movie_data):
        soup = self.create_soup(movie_data)
        embedding = self.model.encode(soup, normalize_embeddings=True).tolist()
        
        # Determine media type
        media_type = movie_data.get('media_type', 'movie')
        # If it has a name but no title, it's likely TV
        if 'name' in movie_data and 'title' not in movie_data:
            media_type = 'tv'
            
        composite_id = f"{media_type}:{movie_data['id']}"
        
        self.collection.upsert(
            ids=[composite_id],
            embeddings=[embedding],
            metadatas=[{
                "title": movie_data.get('title', movie_data.get('name', '')),
                "poster_path": movie_data.get('poster_path', ''),
                "release_date": movie_data.get('release_date', movie_data.get('first_air_date', '')),
                "media_type": media_type
            }],
            documents=[soup]
        )
        
        import time
        self.last_collection_update_timestamp = time.time()

    @log_execution_time
    def search(self, query: str, n_results=5):
        query_embedding = self.model.encode(query, normalize_embeddings=True).tolist()
        return self.search_by_vector(query_embedding, n_results)

    @log_execution_time
    def search_by_vector(self, vector, n_results=5):
        # Ensure vector is a list, not a numpy array
        if hasattr(vector, 'tolist'):
            vector = vector.tolist()
            
        results = self.collection.query(
            query_embeddings=[vector],
            n_results=n_results,
            include=['documents', 'metadatas', 'distances']
        )
        return results

    @log_execution_time
    async def search_by_vector_async(self, vector, n_results=5):
        """Async wrapper for search_by_vector"""
        import asyncio
        return await asyncio.to_thread(self.search_by_vector, vector, n_results)

    @log_execution_time
    def get_embedding(self, composite_id: str):
        """Get embedding for a composite ID (e.g. 'movie:123')"""
        result = self.collection.get(
            ids=[str(composite_id)],
            include=['embeddings']
        )
        embeddings = result['embeddings']
        if embeddings is not None and len(embeddings) > 0:
            return embeddings[0]
        return None

    @log_execution_time
    def calculate_ephemeral_match_score(self, movie_data, taste_vector):
        """
        Calculate a match score on the fly without adding to ChromaDB.
        Uses a lightweight soup (Title + Overview) for speed.
        """
        if taste_vector is None:
            return None
            
        # Create lightweight soup
        title = movie_data.get('title', movie_data.get('name', ''))
        overview = movie_data.get('overview', '')
        soup = f"Title: {title}. Overview: {overview}"
        
        # Generate embedding
        import numpy as np
        embedding = self.model.encode(soup, normalize_embeddings=True)
        
        # Calculate similarity
        similarity = np.dot(taste_vector, embedding) / (np.linalg.norm(taste_vector) * np.linalg.norm(embedding))
        match_score = max(0, min(100, similarity * 100))
        
        return round(match_score)

    @log_execution_time
    def movie_exists(self, composite_id: str) -> bool:
        """Check if movie exists using composite ID"""
        result = self.collection.get(ids=[str(composite_id)])
        return len(result['ids']) > 0

    @log_execution_time
    def reset_collection(self):
        """Deletes and recreates the collection to clear all data"""
        # Delete and recreate the collection with HNSW ANN index for fast nearest‑neighbor search
        self.chroma_client.delete_collection("movies")
        self.collection = self.chroma_client.get_or_create_collection(
            name="movies",
            metadata={"hnsw:space": "cosine"}
        )
        import time
        self.last_collection_update_timestamp = time.time()

    @log_execution_time
    def get_user_vectors(self, user_ratings, latest_rating_timestamp):
        """
        Get user taste and dislike vectors, using cache if available.
        Returns (taste_vector, dislike_vector)
        """
        import numpy as np
        
        # Check if cache is valid
        if (self.last_calc_timestamp == latest_rating_timestamp and 
            self.cached_taste_vector is not None and 
            latest_rating_timestamp is not None):
            print("Using cached user vectors", flush=True)
            return self.cached_taste_vector, self.cached_dislike_vector
            
        print("Calculating user vectors (cache miss or update needed)...", flush=True)
        
        taste_embeddings = []
        taste_weights = []
        
        dislike_embeddings = []
        dislike_weights = []
        
        # Batch Fetch: Get all embeddings at once
        if not user_ratings:
            return None, None
            
        composite_ids = list(user_ratings.keys())
        
        # Fetch from ChromaDB in one go
        try:
            result = self.collection.get(
                ids=composite_ids,
                include=['embeddings']
            )
        except Exception as e:
            print(f"Error fetching batch embeddings: {e}")
            return None, None
            
        # Map IDs to Embeddings
        id_to_emb = {}
        embeddings = result.get('embeddings')
        if embeddings is not None and len(embeddings) > 0:
            for i, cid in enumerate(result['ids']):
                if embeddings[i] is not None:
                    id_to_emb[cid] = embeddings[i]
        
        # Process ratings
        for composite_key, rating in user_ratings.items():
            if composite_key not in id_to_emb:
                continue
                
            emb = id_to_emb[composite_key]
                
            # Taste Vector Logic (Positive & Neutral)
            if rating == 5:
                taste_embeddings.append(emb)
                taste_weights.append(3.0) # Strongest Love
            elif rating == 4:
                taste_embeddings.append(emb)
                taste_weights.append(2.0) # Love
            elif rating == 3:
                taste_embeddings.append(emb)
                taste_weights.append(1.0) # Like / Okay
            elif rating == 0: # Watched
                taste_embeddings.append(emb)
                taste_weights.append(1.0) # Interested
                
            # Dislike Vector Logic (Negative)
            elif rating == 2:
                dislike_embeddings.append(emb)
                dislike_weights.append(1.0) # Dislike
            elif rating == 1:
                dislike_embeddings.append(emb)
                dislike_weights.append(2.0) # Hate
        
        # Calculate Weighted Averages
        taste_vector = None
        if taste_embeddings:
            taste_vector = np.average(taste_embeddings, axis=0, weights=taste_weights).tolist()
            
        dislike_vector = None
        if dislike_embeddings:
            dislike_vector = np.average(dislike_embeddings, axis=0, weights=dislike_weights).tolist()
                
        # Update cache
        self.cached_taste_vector = taste_vector
        self.cached_dislike_vector = dislike_vector
        self.last_calc_timestamp = latest_rating_timestamp
        
        return taste_vector, dislike_vector
