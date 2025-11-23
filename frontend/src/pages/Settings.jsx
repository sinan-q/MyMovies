import React from 'react';
import { NavLink } from 'react-router-dom';
import NavBar from '../components/NavBar';
import { useMovies } from '../context/MovieContext';

const Settings = () => {
    const { clearData } = useMovies();

    const handleClearData = async () => {
        if (window.confirm("Are you sure you want to clear all your data? This cannot be undone.")) {
            await clearData();
        }
    };

    return (
        <div className="settings-page">
            <header className="hero" style={{ minHeight: 'auto', padding: '2rem' }}>
                <NavBar />
            </header>

            <main style={{ padding: '2rem', maxWidth: '800px', margin: '0 auto' }}>
                <section className="settings-section" style={{ background: '#1a1a1a', padding: '2rem', borderRadius: '8px' }}>
                    <h2>Data Management</h2>
                    <p style={{ color: '#ccc', marginBottom: '1rem' }}>
                        Clear all your ratings, watched list, and to-watch list. This action is irreversible.
                    </p>
                    <button
                        onClick={handleClearData}
                        style={{
                            backgroundColor: '#e74c3c',
                            color: 'white',
                            border: 'none',
                            padding: '10px 20px',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            fontSize: '1rem'
                        }}
                    >
                        Clear Database
                    </button>
                </section>
            </main>
        </div>
    );
};

export default Settings;
