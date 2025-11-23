import React from 'react'
import { Link } from 'react-router-dom'
import StarRating from './StarRating'
import { useMovies } from '../context/MovieContext'

const MovieCard = ({ movie }) => {
    const [imageError, setImageError] = React.useState(false);
    const { rateMovie, addToWatchlist, markAsWatched, getRating, isInWatchlist, isWatched, loading } = useMovies();

    const isTv = movie.media_type === 'tv' || (!movie.title && movie.name);
    const mediaType = isTv ? 'tv' : 'movie';
    const linkPath = isTv ? `/tv/${movie.id}` : `/movie/${movie.id}`;

    // Use context state, fallback to prop if context is loading (to prevent flash)
    const userRating = loading ? (movie.user_rating || 0) : getRating(movie.id, mediaType);
    const inWatchlist = loading ? (movie.in_watchlist || false) : isInWatchlist(movie.id, mediaType);
    const watched = loading ? (movie.user_rating !== undefined) : isWatched(movie.id, mediaType);

    const posterUrl = movie.poster_path
        ? `https://image.tmdb.org/t/p/w342${movie.poster_path}`
        : null;

    return (
        <div className="movie-card">
            <Link to={linkPath} style={{ textDecoration: 'none', color: 'inherit' }}>
                <div className="movie-poster-container" style={{ position: 'relative' }}>
                    <div className={`media-type-badge ${isTv ? 'tv' : 'movie'}`} style={{
                        position: 'absolute',
                        top: '10px',
                        left: '10px',
                        zIndex: 1,
                        width: 'fit-content'
                    }}>
                        {isTv ? 'TV Series' : 'Movie'}
                    </div>
                    {imageError || !posterUrl ? (
                        <div className="no-image-placeholder">
                            🎬
                        </div>
                    ) : (
                        <img
                            src={posterUrl}
                            alt={movie.title || movie.name}
                            className="movie-poster"
                            onError={() => setImageError(true)}
                        />
                    )}
                    {/* Match score badge */}
                    {movie.match_score !== undefined && (
                        <div className={`match-score-badge ${movie.is_ephemeral ? 'ephemeral' : 'full'}`} style={{
                            position: 'absolute',
                            bottom: '10px',
                            right: '10px',
                            backgroundColor: movie.match_score >= 70 ? '#2ecc71' : movie.match_score >= 40 ? '#f1c40f' : '#e74c3c',
                            color: movie.match_score >= 70 ? 'white' : movie.match_score >= 40 ? '#1a1a1a' : 'white',
                            padding: '6px 10px',
                            borderRadius: '4px',
                            fontWeight: 'bold',
                            fontSize: '0.85rem',
                            boxShadow: '0 2px 8px rgba(0,0,0,0.5)',
                            border: movie.is_ephemeral ? '2px solid rgba(255,255,255,0.9)' : 'none',
                            zIndex: 2
                        }}>
                            {movie.match_score}%
                        </div>
                    )}
                </div>
                <div className="movie-info">
                    <h3>{movie.title || movie.name}</h3>
                    <p className="movie-year">
                        {movie.release_date ? new Date(movie.release_date).getFullYear() :
                            (movie.first_air_date ? new Date(movie.first_air_date).getFullYear() : 'TBA')}
                    </p>
                </div>
            </Link>

            <div className="movie-actions">
                <StarRating
                    rating={userRating}
                    onRate={(rating) => rateMovie(movie.id, rating, isTv ? 'tv' : 'movie')}
                    size={24}
                />
                <div className="list-buttons">
                    <button
                        onClick={() => addToWatchlist(movie.id, isTv ? 'tv' : 'movie')}
                        disabled={inWatchlist || watched}
                        style={(inWatchlist || watched) ? { opacity: 0.5, cursor: 'not-allowed' } : {}}
                    >
                        + Watchlist
                    </button>
                    <button
                        onClick={() => markAsWatched(movie.id, isTv ? 'tv' : 'movie')}
                        disabled={watched}
                        style={watched ? { opacity: 0.5, cursor: 'not-allowed' } : {}}
                    >
                        ✓ Watched
                    </button>
                </div>
            </div>
        </div>
    );
};

export default MovieCard;
