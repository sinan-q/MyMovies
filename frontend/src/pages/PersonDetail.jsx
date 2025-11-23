import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useMovies } from '../context/MovieContext';
import MovieCard from '../components/MovieCard';

const PersonDetail = () => {
    const { id } = useParams();
    const navigate = useNavigate();
    const [person, setPerson] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchPersonDetails = async () => {
            try {
                setLoading(true);
                const response = await fetch(`http://localhost:8000/person/${id}`);
                if (!response.ok) {
                    throw new Error('Failed to fetch person details');
                }
                const data = await response.json();
                setPerson(data);
            } catch (err) {
                console.error("Error fetching person details:", err);
                setError(err.message);
            } finally {
                setLoading(false);
            }
        };

        if (id) {
            fetchPersonDetails();
        }
    }, [id]);

    if (loading) return <div className="loading">Loading...</div>;
    if (error) return <div className="error">Error: {error}</div>;
    if (!person) return <div className="error">Person not found</div>;

    const profileUrl = person.profile_path
        ? `https://image.tmdb.org/t/p/w500${person.profile_path}`
        : 'https://via.placeholder.com/500x750?text=No+Photo';

    // Combine movie and TV credits, sort by popularity or release date
    const castCredits = [
        ...(person.movie_credits?.cast || []).map(c => ({ ...c, media_type: 'movie' })),
        ...(person.tv_credits?.cast || []).map(c => ({ ...c, media_type: 'tv' }))
    ].sort((a, b) => b.popularity - a.popularity); // Sort by popularity for now

    return (
        <div className="movie-detail-container">
            <button className="back-button" onClick={() => navigate(-1)}>
                ← Back
            </button>

            <div className="movie-header">
                <div>
                    <img
                        src={profileUrl}
                        alt={person.name}
                        style={{
                            width: '300px',
                            borderRadius: '12px',
                            boxShadow: '0 4px 20px rgba(0,0,0,0.5)',
                            objectFit: 'cover'
                        }}
                    />
                </div>

                <div className="movie-info-header">
                    <h1>{person.name}</h1>

                    <div className="movie-meta">
                        {person.known_for_department && (
                            <span className="meta-item">
                                <span className="label">Known For:</span> {person.known_for_department}
                            </span>
                        )}
                        {person.birthday && (
                            <span className="meta-item">
                                <span className="label">Born:</span> {new Date(person.birthday).toLocaleDateString()}
                                {person.place_of_birth && ` in ${person.place_of_birth}`}
                            </span>
                        )}
                        {person.deathday && (
                            <span className="meta-item">
                                <span className="label">Died:</span> {new Date(person.deathday).toLocaleDateString()}
                            </span>
                        )}
                    </div>

                    {person.biography && (
                        <div className="movie-overview">
                            <h3>Biography</h3>
                            <p style={{ whiteSpace: 'pre-line' }}>{person.biography}</p>
                        </div>
                    )}
                </div>
            </div>

            {castCredits.length > 0 && (
                <div className="cast-section">
                    <h3>Known For</h3>
                    <div className="movie-grid">
                        {castCredits.slice(0, 20).map(credit => (
                            <MovieCard key={`${credit.media_type}-${credit.id}`} movie={credit} />
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
};

export default PersonDetail;
