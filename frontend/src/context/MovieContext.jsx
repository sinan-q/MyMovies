import React, { createContext, useContext, useState, useEffect } from 'react';
import Toast from '../components/Toast';

const MovieContext = createContext();

export const useMovies = () => {
    return useContext(MovieContext);
};

export const MovieProvider = ({ children }) => {
    const [ratings, setRatings] = useState({}); // { movieId: rating }
    const [watchlist, setWatchlist] = useState(new Set()); // Set of movieIds
    const [loading, setLoading] = useState(true);
    const [toast, setToast] = useState(null); // { message, type }
    const API_URL = import.meta.env.VITE_API_URL;

    // Helper to show toast
    const showToast = (message, type = 'success') => {
        setToast({ message, type });
    };

    // Fetch initial state
    useEffect(() => {
        const fetchState = async () => {
            try {
                const res = await fetch(`${API_URL}/user/state`);
                if (!res.ok) throw new Error('Failed to fetch user state');
                const data = await res.json();

                // Ratings are now returned as { "media_type:id": rating }
                setRatings(data.user_ratings);

                // Watchlist is now returned as [ "media_type:id" ]
                setWatchlist(new Set(data.to_watch_list));
            } catch (err) {
                console.error('Error fetching user state:', err);
            } finally {
                setLoading(false);
            }
        };
        fetchState();
    }, []);

    // Rate a movie
    const rateMovie = async (movieId, rating, mediaType = 'movie') => {
        const prevRatings = { ...ratings };
        const key = `${mediaType}:${movieId}`;

        try {
            // Optimistic update
            setRatings(prev => ({ ...prev, [key]: rating }));

            const response = await fetch(`${API_URL}/rate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ movie_id: movieId, rating, media_type: mediaType }),
            });

            if (!response.ok) throw new Error('Failed to save rating');
            showToast(`Rated ${rating} star${rating !== 1 ? 's' : ''}!`, 'success');
        } catch (err) {
            console.error('Error rating movie:', err);
            // Rollback
            setRatings(prevRatings);
            showToast('Failed to save rating', 'error');
        }
    };

    // Add to Watchlist
    const addToWatchlist = async (movieId, mediaType = 'movie') => {
        const key = `${mediaType}:${movieId}`;
        if (watchlist.has(key)) return; // Already in watchlist

        const prevWatchlist = new Set(watchlist);

        try {
            // Optimistic update
            setWatchlist(prev => {
                const newSet = new Set(prev);
                newSet.add(key);
                return newSet;
            });

            const response = await fetch(`${API_URL}/list/towatch?movie_id=${movieId}&media_type=${mediaType}`, { method: 'POST' });
            if (!response.ok) throw new Error('Failed to add to watchlist');
            showToast('Added to watchlist!', 'success');
        } catch (err) {
            console.error('Error adding to watchlist:', err);
            // Rollback
            setWatchlist(prevWatchlist);
            showToast('Failed to add to watchlist', 'error');
        }
    };

    // Mark as Watched
    const markAsWatched = async (movieId, mediaType = 'movie') => {
        const prevRatings = { ...ratings };
        const prevWatchlist = new Set(watchlist);
        const key = `${mediaType}:${movieId}`;

        try {
            // Optimistic update: 
            // 1. Set rating to 0 (watched) if not already rated
            // 2. Remove from watchlist

            setRatings(prev => {
                if (prev[key] > 0) return prev; // Keep existing rating
                return { ...prev, [key]: 0 };
            });

            setWatchlist(prev => {
                const newSet = new Set(prev);
                newSet.delete(key);
                return newSet;
            });

            const response = await fetch(`${API_URL}/list/watched?movie_id=${movieId}&media_type=${mediaType}`, { method: 'POST' });
            if (!response.ok) throw new Error('Failed to mark as watched');
            showToast('Marked as watched!', 'success');
        } catch (err) {
            console.error('Error marking as watched:', err);
            // Rollback
            setRatings(prevRatings);
            setWatchlist(prevWatchlist);
            showToast('Failed to mark as watched', 'error');
        }
    };

    // Clear all data
    const clearData = async () => {
        try {
            const response = await fetch(`${API_URL}/clear_data`, { method: 'POST' });
            if (!response.ok) throw new Error('Failed to clear data');

            // Reset local state
            setRatings({});
            setWatchlist(new Set());
            showToast('All data cleared successfully', 'success');
        } catch (err) {
            console.error('Error clearing data:', err);
            showToast('Failed to clear data', 'error');
        }
    };

    // Helper to check if movie is in watchlist
    const isInWatchlist = (movieId, mediaType = 'movie') => watchlist.has(`${mediaType}:${movieId}`);

    // Helper to check if movie is watched (has any rating, including 0)
    const isWatched = (movieId, mediaType = 'movie') => `${mediaType}:${movieId}` in ratings;

    // Helper to get rating
    const getRating = (movieId, mediaType = 'movie') => ratings[`${mediaType}:${movieId}`] || 0;

    return (
        <MovieContext.Provider value={{
            ratings,
            watchlist,
            rateMovie,
            addToWatchlist,
            markAsWatched,
            clearData,
            isInWatchlist,
            isWatched,
            getRating,
            loading
        }}>
            {children}
            {toast && (
                <Toast
                    message={toast.message}
                    type={toast.type}
                    onClose={() => setToast(null)}
                />
            )}
        </MovieContext.Provider>
    );
};
