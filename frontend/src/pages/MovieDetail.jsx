import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, useLocation } from 'react-router-dom';
import StarRating from '../components/StarRating';
import PersonCard from '../components/PersonCard';
import { useMovies } from '../context/MovieContext';

const MovieDetail = () => {
    const { id } = useParams();
    const navigate = useNavigate();
    const location = useLocation();
    const isTv = location.pathname.includes('/tv/');
    const [movie, setMovie] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const API_URL = import.meta.env.VITE_API_URL;

    const { rateMovie, addToWatchlist, markAsWatched, getRating, isInWatchlist, isWatched } = useMovies();

    const movieId = parseInt(id);
    const mediaType = isTv ? 'tv' : 'movie';
    const userRating = getRating(movieId, mediaType);
    const inWatchlist = isInWatchlist(movieId, mediaType);
    const watched = isWatched(movieId, mediaType);

    useEffect(() => {
        const fetchMovieDetails = async () => {
            try {
                setLoading(true);
                const endpoint = isTv ? `/tv/${id}` : `/movie/${id}`;
                const res = await fetch(`${API_URL}${endpoint}`);
                if (!res.ok) {
                    throw new Error('Failed to fetch movie details');
                }
                const data = await res.json();
                setMovie(data);
            } catch (err) {
                console.error(err);
                setError(err.message);
            } finally {
                setLoading(false);
            }
        };
        fetchMovieDetails();
    }, [id]);

    const handleRate = async (rating) => {
        // Capture current state before optimistic update
        const prevMovie = movie;

        try {
            // Optimistic update
            setMovie(prev => ({ ...prev, user_rating: rating }));

            // API call
            const response = await fetch(`${API_URL}/rate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ movie_id: id, rating, media_type: isTv ? 'tv' : 'movie' }),
            });

            if (!response.ok) {
                throw new Error('Failed to save rating');
            }

            alert(`Rated ${rating} stars!`);
        } catch (err) {
            console.error('Error rating movie:', err);

            // Rollback - revert to previous state
            setMovie(prevMovie);

            alert('Failed to save rating. Please try again.');
        }
    };

    const handleWatchlist = async () => {
        await fetch(`${API_URL}/list/towatch?movie_id=${id}&media_type=${isTv ? 'tv' : 'movie'}`, { method: 'POST' });
        alert('Added to Watchlist');
    };

    const handleWatched = async () => {
        await fetch(`${API_URL}/list/watched?movie_id=${id}&media_type=${isTv ? 'tv' : 'movie'}`, { method: 'POST' });
        alert('Marked as Watched');
    };

    if (loading) return <div className="loading">Loading movie details...</div>;
    if (error) return <div className="error-message" style={{ color: 'red', textAlign: 'center', margin: '2rem' }}>{error}</div>;
    if (!movie) return <div>Movie not found</div>;

    const posterUrl = movie.poster_path
        ? `https://image.tmdb.org/t/p/w500${movie.poster_path}`
        : 'https://via.placeholder.com/500x750?text=No+Poster';

    const backdropUrl = movie.backdrop_path
        ? `https://image.tmdb.org/t/p/original${movie.backdrop_path}`
        : null;

    return (
        <div className="movie-detail">
            <button onClick={() => navigate(-1)} className="back-button" style={{
                position: 'absolute',
                top: '1rem',
                left: '1rem',
                padding: '0.5rem 1rem',
                background: 'rgba(0,0,0,0.7)',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer',
                zIndex: 10
            }}>
                ← Back
            </button>

            {backdropUrl && (
                <div className="backdrop" style={{
                    width: '100%',
                    height: '400px',
                    backgroundImage: `linear-gradient(to bottom, rgba(0,0,0,0.3), rgba(0,0,0,0.8)), url(${backdropUrl})`,
                    backgroundSize: 'cover',
                    backgroundPosition: 'center',
                    position: 'relative',
                    marginBottom: '2rem'
                }}></div>
            )}

            <div className="detail-container" style={{
                maxWidth: '1200px',
                margin: '0 auto',
                padding: '2rem',
                marginTop: backdropUrl ? '-200px' : '2rem',
                position: 'relative'
            }}>
                <div style={{ display: 'flex', gap: '2rem', flexWrap: 'wrap' }}>
                    <img
                        src={posterUrl}
                        alt={movie.title}
                        style={{
                            width: '300px',
                            borderRadius: '8px',
                            boxShadow: '0 4px 12px rgba(0,0,0,0.3)'
                        }}
                    />

                    <div style={{ flex: 1, minWidth: '300px' }}>
                        <h1 style={{ fontSize: '2.5rem', marginBottom: '0.5rem' }}>{movie.title}</h1>

                        {movie.match_score !== undefined && (
                            <div style={{
                                display: 'inline-block',
                                backgroundColor: movie.match_score >= 70 ? '#2ecc71' : movie.match_score >= 40 ? '#f1c40f' : '#e74c3c',
                                color: 'white',
                                padding: '4px 8px',
                                borderRadius: '4px',
                                fontWeight: 'bold',
                                marginBottom: '0.5rem',
                                fontSize: '0.9rem'
                            }}>
                                {movie.match_score}% Match
                            </div>
                        )}

                        {movie.release_date && (
                            <p style={{ color: '#888', marginBottom: '1rem' }}>
                                {new Date(movie.release_date).getFullYear()}
                                {movie.runtime > 0 && ` • ${Math.floor(movie.runtime / 60)}h ${movie.runtime % 60}m`}
                                {isTv && movie.status && ` • ${movie.status}`}
                                {isTv && ` • ${movie.number_of_seasons} Seasons (${movie.number_of_episodes} Episodes)`}
                            </p>
                        )}

                        {movie.tagline && (
                            <p style={{ fontStyle: 'italic', color: '#aaa', marginBottom: '1rem', fontSize: '1.1rem' }}>
                                "{movie.tagline}"
                            </p>
                        )}

                        {movie.genres && movie.genres.length > 0 && (
                            <div style={{ marginBottom: '1rem' }}>
                                {movie.genres.map(genre => (
                                    <span key={genre.id} style={{
                                        display: 'inline-block',
                                        background: '#333',
                                        padding: '4px 12px',
                                        borderRadius: '16px',
                                        marginRight: '8px',
                                        marginBottom: '8px',
                                        fontSize: '0.9rem'
                                    }}>
                                        {genre.name}
                                    </span>
                                ))}
                            </div>
                        )}

                        {movie.overview && (
                            <div style={{ marginBottom: '1.5rem' }}>
                                <h3>Overview</h3>
                                <p style={{ lineHeight: '1.6', color: '#ccc' }}>{movie.overview}</p>
                            </div>
                        )}

                        <div style={{ marginBottom: '1.5rem' }}>
                            <h3>Rate this movie</h3>
                            <StarRating
                                rating={userRating}
                                onRate={(rating) => rateMovie(movieId, rating)}
                                size={32}
                            />
                        </div>

                        <div className="list-buttons" style={{ display: 'flex', gap: '1rem' }}>
                            <button
                                onClick={() => addToWatchlist(movieId)}
                                disabled={inWatchlist || watched}
                                style={{
                                    padding: '0.75rem 1.5rem',
                                    background: '#3498db',
                                    color: 'white',
                                    border: 'none',
                                    borderRadius: '4px',
                                    cursor: (inWatchlist || watched) ? 'not-allowed' : 'pointer',
                                    opacity: (inWatchlist || watched) ? 0.5 : 1
                                }}
                            >
                                + Add to Watchlist
                            </button>
                            <button
                                onClick={() => markAsWatched(movieId)}
                                disabled={watched}
                                style={{
                                    padding: '0.75rem 1.5rem',
                                    background: '#2ecc71',
                                    color: 'white',
                                    border: 'none',
                                    borderRadius: '4px',
                                    cursor: watched ? 'not-allowed' : 'pointer',
                                    opacity: watched ? 0.5 : 1
                                }}
                            >
                                ✓ Mark as Watched
                            </button>
                        </div>
                    </div>
                </div>

                {
                    movie.credits && movie.credits.cast && movie.credits.cast.length > 0 && (
                        <div style={{ marginTop: '3rem' }}>
                            <h2>Cast</h2>
                            <div style={{
                                display: 'grid',
                                gridTemplateColumns: 'repeat(auto-fill, minmax(120px, 1fr))',
                                gap: '1rem',
                                marginTop: '1rem'
                            }}>
                                {movie.credits.cast.slice(0, 10).map((person) => (
                                    <PersonCard key={person.id} person={person} role={person.character} />
                                ))}
                            </div>
                        </div>
                    )
                }

                {
                    movie.credits && movie.credits.crew && (
                        <div style={{ marginTop: '2rem' }}>
                            <h3>Crew</h3>
                            {movie.credits.crew.filter(c => c.job === 'Director').map(director => (
                                <p key={director.id} style={{ color: '#ccc' }}>
                                    <strong>Director:</strong> {director.name}
                                </p>
                            ))}
                        </div>
                    )
                }

                {/* TV Specific: Creators */}
                {isTv && movie.created_by && movie.created_by.length > 0 && (
                    <div style={{ marginTop: '2rem' }}>
                        <h3>Created By</h3>
                        <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
                            {movie.created_by.map(creator => (
                                <div key={creator.id} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                    {creator.profile_path && (
                                        <img
                                            src={`https://image.tmdb.org/t/p/w45${creator.profile_path}`}
                                            alt={creator.name}
                                            style={{ width: '30px', height: '30px', borderRadius: '50%', objectFit: 'cover' }}
                                        />
                                    )}
                                    <span style={{ color: '#ccc' }}>{creator.name}</span>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* TV Specific: Networks */}
                {isTv && movie.networks && movie.networks.length > 0 && (
                    <div style={{ marginTop: '1.5rem' }}>
                        <h3>Networks</h3>
                        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', background: 'rgba(255,255,255,0.1)', padding: '1rem', borderRadius: '8px', width: 'fit-content' }}>
                            {movie.networks.map(network => (
                                <div key={network.id} title={network.name}>
                                    {network.logo_path ? (
                                        <img
                                            src={`https://image.tmdb.org/t/p/w92${network.logo_path}`}
                                            alt={network.name}
                                            style={{ maxHeight: '30px', filter: 'brightness(0) invert(1)' }}
                                        />
                                    ) : (
                                        <span>{network.name}</span>
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Movie Specific: Production Companies */}
                {!isTv && movie.production_companies && movie.production_companies.length > 0 && (
                    <div style={{ marginTop: '1.5rem' }}>
                        <h3>Production</h3>
                        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', flexWrap: 'wrap', background: 'rgba(255,255,255,0.05)', padding: '1rem', borderRadius: '8px' }}>
                            {movie.production_companies.map(company => (
                                <div key={company.id} title={company.name} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                    {company.logo_path ? (
                                        <img
                                            src={`https://image.tmdb.org/t/p/w92${company.logo_path}`}
                                            alt={company.name}
                                            style={{ maxHeight: '25px', filter: 'brightness(0) invert(1)' }}
                                        />
                                    ) : (
                                        <span style={{ fontSize: '0.9rem', color: '#ccc' }}>{company.name}</span>
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Movie Specific: Box Office */}
                {!isTv && movie.revenue > 0 && (
                    <div style={{ marginTop: '1.5rem', display: 'flex', gap: '2rem' }}>
                        {movie.budget > 0 && (
                            <div>
                                <h4 style={{ margin: '0 0 0.5rem 0', color: '#888' }}>Budget</h4>
                                <p style={{ fontSize: '1.1rem', fontWeight: 'bold' }}>
                                    ${movie.budget.toLocaleString()}
                                </p>
                            </div>
                        )}
                        <div>
                            <h4 style={{ margin: '0 0 0.5rem 0', color: '#888' }}>Revenue</h4>
                            <p style={{ fontSize: '1.1rem', fontWeight: 'bold', color: '#4ade80' }}>
                                ${movie.revenue.toLocaleString()}
                            </p>
                        </div>
                    </div>
                )}

                {/* TV Specific: Seasons */}
                {isTv && movie.seasons && movie.seasons.length > 0 && (
                    <div style={{ marginTop: '3rem' }}>
                        <h2>Seasons</h2>
                        <div className="horizontal-scroll" style={{
                            display: 'flex',
                            overflowX: 'auto',
                            gap: '1rem',
                            paddingBottom: '1rem',
                            marginTop: '1rem'
                        }}>
                            {movie.seasons.map(season => (
                                <div key={season.id} style={{ minWidth: '140px', maxWidth: '140px' }}>
                                    <div style={{ position: 'relative', aspectRatio: '2/3', marginBottom: '0.5rem' }}>
                                        {season.poster_path ? (
                                            <img
                                                src={`https://image.tmdb.org/t/p/w185${season.poster_path}`}
                                                alt={season.name}
                                                style={{ width: '100%', height: '100%', objectFit: 'cover', borderRadius: '8px' }}
                                            />
                                        ) : (
                                            <div style={{
                                                width: '100%',
                                                height: '100%',
                                                background: '#333',
                                                borderRadius: '8px',
                                                display: 'flex',
                                                alignItems: 'center',
                                                justifyContent: 'center'
                                            }}>
                                                No Poster
                                            </div>
                                        )}
                                        <div style={{
                                            position: 'absolute',
                                            bottom: '5px',
                                            right: '5px',
                                            background: 'rgba(0,0,0,0.8)',
                                            padding: '2px 6px',
                                            borderRadius: '4px',
                                            fontSize: '0.8rem'
                                        }}>
                                            {season.episode_count} eps
                                        </div>
                                    </div>
                                    <h4 style={{ margin: '0 0 4px 0', fontSize: '0.95rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{season.name}</h4>
                                    <p style={{ margin: 0, fontSize: '0.8rem', color: '#888' }}>
                                        {season.air_date ? new Date(season.air_date).getFullYear() : 'TBA'}
                                    </p>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {
                    movie.keywords && movie.keywords.keywords && movie.keywords.keywords.length > 0 && (
                        <div style={{ marginTop: '2rem' }}>
                            <h3>Keywords</h3>
                            <div>
                                {movie.keywords.keywords.map(keyword => (
                                    <span key={keyword.id} style={{
                                        display: 'inline-block',
                                        background: '#444',
                                        padding: '4px 12px',
                                        borderRadius: '16px',
                                        marginRight: '8px',
                                        marginBottom: '8px',
                                        fontSize: '0.85rem',
                                        color: '#aaa'
                                    }}>
                                        {keyword.name}
                                    </span>
                                ))}
                            </div>
                        </div>
                    )
                }
            </div >
        </div >
    );
};

export default MovieDetail;
