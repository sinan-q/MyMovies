from pydantic import BaseModel
from typing import Optional

class MovieRateRequest(BaseModel):
    movie_id: int
    rating: int # 1-5
    media_type: str = 'movie'

class SearchRequest(BaseModel):
    query: str
