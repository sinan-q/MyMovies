import React from 'react';
import { Link } from 'react-router-dom';

const PersonCard = ({ person, role }) => {
    // role can be character name (for cast) or job (for crew) or known_for (for search)
    const [imageError, setImageError] = React.useState(false);

    const profileUrl = person.profile_path
        ? `https://image.tmdb.org/t/p/w185${person.profile_path}`
        : null;

    return (
        <div className="person-card">
            <Link to={`/person/${person.id}`} style={{ textDecoration: 'none', color: 'inherit', display: 'flex', flexDirection: 'column', height: '100%' }}>
                <div style={{ position: 'relative' }}>
                    {imageError || !profileUrl ? (
                        <div className="no-image-placeholder" style={{
                            width: '100%',
                            aspectRatio: '2/3',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            fontSize: '3rem',
                            background: '#2c2c2c'
                        }}>
                            👤
                        </div>
                    ) : (
                        <img
                            src={profileUrl}
                            alt={person.name}
                            style={{
                                width: '100%',
                                aspectRatio: '2/3',
                                objectFit: 'cover',
                                display: 'block'
                            }}
                            onError={() => setImageError(true)}
                        />
                    )}
                    {/* Badge for search results to distinguish from movies */}
                    {person.media_type === 'person' && (
                        <div className="media-type-badge person" style={{
                            position: 'absolute',
                            top: '5px',
                            left: '5px',
                            zIndex: 1,
                            width: 'fit-content',
                            fontSize: '0.6rem',
                            padding: '2px 6px'
                        }}>
                            Person
                        </div>
                    )}
                </div>

                <div style={{ padding: '10px', flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
                    <h4 style={{
                        fontSize: '0.9rem',
                        fontWeight: 'bold',
                        margin: '0 0 4px 0',
                        lineHeight: '1.2'
                    }}>
                        {person.name}
                    </h4>

                    {/* Display character or job if available */}
                    {(person.character || role) && (
                        <p style={{
                            fontSize: '0.8rem',
                            color: '#b3b3b3',
                            margin: 0,
                            display: '-webkit-box',
                            WebkitLineClamp: 2,
                            WebkitBoxOrient: 'vertical',
                            overflow: 'hidden',
                            lineHeight: '1.2'
                        }}>
                            {person.character || role}
                        </p>
                    )}

                    {/* For search results, maybe show known for? */}
                    {person.known_for_department && !person.character && !role && (
                        <p style={{ fontSize: '0.75rem', color: '#b3b3b3', margin: 0 }}>
                            {person.known_for_department}
                        </p>
                    )}
                </div>
            </Link>
        </div>
    );
};

export default PersonCard;
