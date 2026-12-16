import { useEffect, useState } from 'react'
import { BrowserRouter, Link, Route, Routes, useLocation } from 'react-router-dom'
import Bi from './components/Bi.jsx'
import Footer from './components/Footer.jsx'
import Header from './components/Header.jsx'
import AdminPage from './pages/AdminPage.jsx'
import AllServicesPage from './pages/AllServicesPage.jsx'
import HomePage from './pages/HomePage.jsx'
import ListingPage from './pages/ListingPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import WorkerDetailsPage from './pages/WorkerDetailsPage.jsx'

function ScrollToTop() {
  const { pathname } = useLocation()
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])
  return null
}

// Shows a bar at the top when the phone has no internet.
function OfflineBar() {
  const [online, setOnline] = useState(() => navigator.onLine !== false)
  useEffect(() => {
    const on = () => setOnline(true)
    const off = () => setOnline(false)
    window.addEventListener('online', on)
    window.addEventListener('offline', off)
    return () => {
      window.removeEventListener('online', on)
      window.removeEventListener('offline', off)
    }
  }, [])
  if (online) return null
  return (
    <div className="offline-bar" role="status">
      📵 No internet. Please check your connection / ఇంటర్నెట్ లేదు. కనెక్షన్ చూడండి
    </div>
  )
}

function NotFoundPage() {
  return (
    <div className="container page">
      <div className="empty-state card">
        <div className="empty-emoji" aria-hidden="true">
          🤔
        </div>
        <h1 className="page-title">
          <Bi en="Page not found" te="పేజీ కనబడలేదు" />
        </h1>
        <Link to="/" className="btn btn-primary btn-big">
          <span aria-hidden="true">🏠</span>
          <Bi en="Go to Home" te="హోమ్‌కి వెళ్ళండి" />
        </Link>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <ScrollToTop />
      <Header />
      <OfflineBar />
      <main className="app-main">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/services" element={<AllServicesPage />} />
          <Route path="/services/:slug" element={<ListingPage />} />
          <Route path="/worker/:id" element={<WorkerDetailsPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </main>
      <Footer />
    </BrowserRouter>
  )
}
