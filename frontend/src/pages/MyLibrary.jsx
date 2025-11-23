import React, { useState, useEffect } from 'react';
import { NavLink } from 'react-router-dom';
import NavBar from '../components/NavBar';
import MovieCard from '../components/MovieCard';
import { useMovies } from '../context/MovieContext';

const MyLibrary = () => {
    const [activeTab, setActiveTab] = useState('towatch'); // 'towatch' or 'watched'
    const [movies, setMovies] = useState([]);
    const [loading, setLoading] = useState(true);
    const API_URL = import.meta.env.VITE_API_URL;
    const { watchlist } = useMovies();

    useEffect(() => {
        fetchMovies();
    }, [activeTab, watchlist]);

    const fetchMovies = async () => {
        setLoading(true);
        setMovies([]);
        try {
            const endpoint = activeTab === 'watched' ? '/list/watched' : '/list/towatch';
            const response = await fetch(`${API_URL}${endpoint}`);
            if (!response.ok) throw new Error('Failed to fetch movies');

            const data = await response.json();
            let results = data.results || [];

            // For 'towatch', filter by client-side watchlist to ensure consistency
            if (activeTab === 'towatch') {
                results = results.filter(m => {
                    const mediaType = m.media_type || (m.title ? 'movie' : 'tv');
                    return watchlist.has(`${mediaType}:${m.id}`);
                });
            }

            setMovies(results);
        } catch (error) {
            console.error(`Error fetching ${activeTab} movies:`, error);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="library-page">
            <header className="hero" style={{ minHeight: 'auto', padding: '2rem' }}>
                <NavBar />
            </header>

            <div className="tabs-container">
                <button
                    className={`tab-button ${activeTab === 'towatch' ? 'active' : ''}`}
                    onClick={() => setActiveTab('towatch')}
                >
                    To Watch
                </button>
                <button
                    className={`tab-button ${activeTab === 'watched' ? 'active' : ''}`}
                    onClick={() => setActiveTab('watched')}
                >
                    Watched
                </button>
            </div>

            <main style={{ padding: '2rem' }}>
                {loading ? (
                    <div className="movie-grid">
                        {[...Array(6)].map((_, i) => (
                            <div key={i} className="skeleton-card" />
                        ))}
                    </div>
                ) : movies.length === 0 ? (
                    <div className="empty-state">
                        <p>
                            {activeTab === 'towatch'
                                ? "No movies in your to-watch list yet. Start adding!"
                                : "No watched movies yet. Start watching!"}
                        </p>
                    </div>
                ) : (
                    <div className="movie-grid">
                        {movies.map(movie => (
                            <MovieCard key={movie.id} movie={movie} />
                        ))}
                    </div>
                )}
            </main>
        </div>
    );
};

export default MyLibrary;
