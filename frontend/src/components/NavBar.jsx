import React from 'react';
import { NavLink } from 'react-router-dom';

const NavBar = () => {
    return (
        <nav className="navigation">
            <NavLink to="/" className="nav-link">Home</NavLink>
            <NavLink to="/library" className="nav-link">My Library</NavLink>
            <NavLink to="/settings" className="nav-link">Settings</NavLink>
        </nav>
    );
};

export default NavBar;
