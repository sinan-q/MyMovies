import React, { useState } from 'react';

const StarRating = ({ rating, onRate, size = 24 }) => {
    const [hoverRating, setHoverRating] = useState(0);

    return (
        <div className="rating-stars" style={{ padding: '0 1rem' }} onMouseLeave={() => setHoverRating(0)}>
            {[1, 2, 3, 4, 5].map((star) => (
                <span
                    key={star}
                    className={`star ${star <= (hoverRating || rating || 0) ? 'filled' : ''}`}
                    onMouseEnter={() => setHoverRating(star)}
                    onClick={() => onRate(star)}
                    style={{ display: 'inline-block', cursor: 'pointer' }}
                >
                    <svg
                        xmlns="http://www.w3.org/2000/svg"
                        width={size}
                        height={size}
                        viewBox="0 0 24 24"
                        fill={star <= (hoverRating || rating || 0) ? "#ffd700" : "none"}
                        stroke={star <= (hoverRating || rating || 0) ? "#ffd700" : "currentColor"}
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                    >
                        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
                    </svg>
                </span>
            ))}
        </div>
    );
};

export default StarRating;
