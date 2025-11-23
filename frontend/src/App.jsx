import React from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import MyLibrary from './pages/MyLibrary'
import MovieDetail from './pages/MovieDetail'
import PersonDetail from './pages/PersonDetail'
import Settings from './pages/Settings'
import './index.css'

import { MovieProvider } from './context/MovieContext'

function App() {
  return (
    <MovieProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/library" element={<MyLibrary />} />
          <Route path="/movie/:id" element={<MovieDetail />} />
          <Route path="/tv/:id" element={<MovieDetail />} />
          <Route path="/person/:id" element={<PersonDetail />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </BrowserRouter>
    </MovieProvider>
  )
}

export default App
