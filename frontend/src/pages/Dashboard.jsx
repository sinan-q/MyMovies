import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import MovieCard from '../components/MovieCard';
import PersonCard from '../components/PersonCard';
import NavBar from '../components/NavBar';

const Dashboard = () => {
    const [query, setQuery] = useState('');
    const [movies, setMovies] = useState([]);
    const [recommendations, setRecommendations] = useState([]);
    const [trendingMovies, setTrendingMovies] = useState([]);
    const [trendingShows, setTrendingShows] = useState([]);
    const [loading, setLoading] = useState(false);
    const [recommendationsLoading, setRecommendationsLoading] = useState(false);
    const [trendingLoading, setTrendingLoading] = useState(false);

    const [error, setError] = useState(null);
    const API_URL = import.meta.env.VITE_API_URL;

    // Fetch trending first, then recommendations
    React.useEffect(() => {
        const fetchData = async () => {
            // 1. Fetch trending content
            try {
                setTrendingLoading(true);
                const [moviesRes, showsRes] = await Promise.all([
                    fetch(`${API_URL}/trending/movies`),
                    fetch(`${API_URL}/trending/tv`)
                ]);

                if (moviesRes.ok) {
                    const data = await moviesRes.json();
                    setTrendingMovies(data.results);
                }
                if (showsRes.ok) {
                    const data = await showsRes.json();
                    setTrendingShows(data.results);
                }
            } catch (err) {
                console.error("Failed to load trending content", err);
            } finally {
                setTrendingLoading(false);
            }

            // 2. Fetch recommendations (after trending is done)
            try {
                setRecommendationsLoading(true);
                const res = await fetch(`${API_URL}/recommend?query=`);
                if (res.ok) {
                    const data = await res.json();
                    setRecommendations(data.results);
                }
            } catch (err) {
                console.error("Failed to load initial recommendations", err);
            } finally {
                setRecommendationsLoading(false);
            }
        };
        fetchData();
    }, []);

    const handleSearch = async (e) => {
        e.preventDefault();
        if (!query) {
            setMovies([]);
            setRecommendations([]);
            setError(null);
            return;
        }
        setLoading(true);
        setRecommendationsLoading(true);
        setError(null);
        try {
            const res = await fetch(`${API_URL}/search?query=${query}`);
            if (!res.ok) {
                const errData = await res.json();
                throw new Error(errData.detail || 'Search failed');
            }
            const data = await res.json();
            setMovies(data.results);
            setLoading(false);

            // Also fetch recommendations based on this query (hybrid approach for prototype)
            const recRes = await fetch(`${API_URL}/recommend?query=${query}`);
            if (recRes.ok) {
                const recData = await recRes.json();
                setRecommendations(recData.results);
            }
        } catch (err) {
            console.error(err);
            setError(err.message);
            setMovies([]);
            setLoading(false);
        } finally {
            setRecommendationsLoading(false);
        }
    };

    const handleRate = async (movieId, rating, mediaType = 'movie') => {
        // Capture current state before optimistic update
        const prevMovies = movies;
        const prevRecommendations = recommendations;

        try {
            // Optimistic update - update UI immediately
            setMovies(prevMovies => prevMovies.map(m =>
                m.id === movieId ? { ...m, user_rating: rating } : m
            ));
            setRecommendations(prevRecs => prevRecs.map(m =>
                m.id === movieId ? { ...m, user_rating: rating } : m
            ));

            // API call
            const response = await fetch(`${API_URL}/rate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ movie_id: movieId, rating, media_type: mediaType }),
            });

            if (!response.ok) {
                throw new Error('Failed to save rating');
            }

            alert(`Rated ${rating} stars!`);
        } catch (err) {
            console.error('Error rating movie:', err);

            // Rollback - revert to previous state
            setMovies(prevMovies);
            setRecommendations(prevRecommendations);

            alert('Failed to save rating. Please try again.');
        }
    };

    const handleWatchlist = async (movieId, mediaType = 'movie') => {
        const prevMovies = movies;
        const prevRecommendations = recommendations;

        try {
            // Optimistic update - mark as in watchlist
            setMovies(prev => prev.map(m => m.id === movieId ? { ...m, in_watchlist: true } : m));
            setRecommendations(prev => prev.map(m => m.id === movieId ? { ...m, in_watchlist: true } : m));

            const response = await fetch(`${API_URL}/list/towatch?movie_id=${movieId}&media_type=${mediaType}`, { method: 'POST' });

            if (!response.ok) {
                throw new Error('Failed to add to watchlist');
            }

            alert('Added to Watchlist');
        } catch (err) {
            console.error('Error adding to watchlist:', err);

            // Rollback
            setMovies(prevMovies);
            setRecommendations(prevRecommendations);

            alert('Failed to add to watchlist. Please try again.');
        }
    };

    const handleWatched = async (movieId, mediaType = 'movie') => {
        const prevMovies = movies;
        const prevRecommendations = recommendations;

        try {
            // Optimistic update - mark as watched (user_rating = 0)
            setMovies(prev => prev.map(m => m.id === movieId ? { ...m, user_rating: 0 } : m));
            setRecommendations(prev => prev.map(m => m.id === movieId ? { ...m, user_rating: 0 } : m));

            const response = await fetch(`${API_URL}/list/watched?movie_id=${movieId}&media_type=${mediaType}`, { method: 'POST' });

            if (!response.ok) {
                throw new Error('Failed to mark as watched');
            }

            alert('Marked as Watched');
        } catch (err) {
            console.error('Error marking as watched:', err);

            // Rollback
            setMovies(prevMovies);
            setRecommendations(prevRecommendations);

            alert('Failed to mark as watched. Please try again.');
        }
    };

    const [sortBy, setSortBy] = useState('default');

    const sortedMovies = [...movies].sort((a, b) => {
        if (sortBy === 'match') {
            return (b.match_score || 0) - (a.match_score || 0);
        }
        return 0;
    });

    return (
        <div className="dashboard">
            <header className="hero">
                <NavBar />
                <form onSubmit={handleSearch} className="search-bar">
                    <input
                        type="text"
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        placeholder="Search movies or describe what you want to watch..."
                    />
                    <button type="submit">Search</button>
                </form>
            </header>

            {/* Global loading / error */}
            {loading && <div className="loading">Loading...</div>}
            {error && <div className="error-message" style={{ color: 'red', textAlign: 'center', margin: '1rem' }}>{error}</div>}

            {/* Search Results */}
            {movies.length > 0 && (
                <section className="results-section">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                        <h2>Search Results</h2>
                        <button
                            onClick={() => setSortBy(prev => prev === 'default' ? 'match' : 'default')}
                            style={{
                                padding: '0.5rem 1rem',
                                background: sortBy === 'match' ? '#2ecc71' : '#333',
                                color: 'white',
                                border: 'none',
                                borderRadius: '4px',
                                cursor: 'pointer',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '0.5rem'
                            }}
                        >
                            {sortBy === 'match' ? 'Sorted by Match Score' : 'Sort by Match Score'}
                            {sortBy === 'match' ? '↓' : '↕'}
                        </button>
                    </div>
                    <div className="movie-grid">
                        {sortedMovies.map(item => (
                            item.media_type === 'person'
                                ? <PersonCard key={item.id} person={item} />
                                : <MovieCard key={item.id} movie={item} />
                        ))}
                    </div>
                </section>
            )}

            {/* Trending Movies */}
            {trendingLoading && trendingMovies.length === 0 && (
                <section className="results-section">
                    <h2>Trending Movies This Week</h2>
                    <div className="horizontal-scroll">
                        {[...Array(5)].map((_, i) => (
                            <div key={i} className="skeleton-card" />
                        ))}
                    </div>
                </section>
            )}
            {!trendingLoading && trendingMovies.length > 0 && (
                <section className="results-section">
                    <h2>Trending Movies This Week</h2>
                    <div className="horizontal-scroll">
                        {trendingMovies.map(movie => (
                            <MovieCard key={movie.id} movie={movie} />
                        ))}
                    </div>
                </section>
            )}

            {/* Trending TV Shows */}
            {trendingLoading && trendingShows.length === 0 && (
                <section className="results-section">
                    <h2>Trending Shows This Week</h2>
                    <div className="horizontal-scroll">
                        {[...Array(5)].map((_, i) => (
                            <div key={i} className="skeleton-card" />
                        ))}
                    </div>
                </section>
            )}
            {!trendingLoading && trendingShows.length > 0 && (
                <section className="results-section">
                    <h2>Trending Shows This Week</h2>
                    <div className="horizontal-scroll">
                        {trendingShows.map(show => (
                            <MovieCard key={show.id} movie={show} />
                        ))}
                    </div>
                </section>
            )}

            {/* Recommendations */}
            {recommendationsLoading && recommendations.length === 0 && (
                <section className="results-section">
                    <h2>Recommended for You</h2>
                    <div className="movie-grid">
                        {[...Array(6)].map((_, i) => (
                            <div key={i} className="skeleton-card" />
                        ))}
                    </div>
                </section>
            )}
            {!recommendationsLoading && recommendations.length > 0 && (
                <section className="results-section">
                    <h2>Recommended for You</h2>
                    <div className="movie-grid">
                        {recommendations.map(movie => (
                            <MovieCard key={movie.id} movie={movie} />
                        ))}
                    </div>
                </section>
            )}
        </div>
    );
};

export default Dashboard;
