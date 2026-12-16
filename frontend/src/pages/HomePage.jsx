import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { getCategories } from '../api.js'
import Bi from '../components/Bi.jsx'
import LoadError from '../components/LoadError.jsx'

// Shared by HomePage and AllServicesPage.
export function CategoryGrid({ categories }) {
  return (
    <ul className="category-grid">
      {categories.map((c) => (
        <li key={c.slug}>
          <Link to={`/services/${c.slug}`} className="category-tile">
            <span className="category-icon" aria-hidden="true">
              {c.icon}
            </span>
            <Bi en={c.name_en} te={c.name_te} />
            <span className="category-count">
              {c.worker_count ?? 0} {c.worker_count === 1 ? 'worker' : 'workers'} / పనివారు
            </span>
          </Link>
        </li>
      ))}
    </ul>
  )
}

function useCategories() {
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    getCategories()
      .then((list) => alive && setCategories(Array.isArray(list) ? list : []))
      .catch((err) => alive && setError(err.message))
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
  }, [])

  return { categories, loading, error }
}

export function RegisterButton() {
  return (
    <Link to="/register" className="btn btn-primary btn-big">
      <span className="btn-icon" aria-hidden="true">
        👷
      </span>
      <Bi en="Register as Worker" te="పనివారిగా నమోదు" />
    </Link>
  )
}

export default function HomePage() {
  const { categories, loading, error } = useCategories()
  const [search, setSearch] = useState('')
  const navigate = useNavigate()

  const q = search.trim().toLowerCase()
  const shown = q
    ? categories.filter(
        (c) =>
          c.name_en.toLowerCase().includes(q) ||
          c.name_te.includes(search.trim()) ||
          c.slug.includes(q),
      )
    : categories

  function searchWorkers(e) {
    e.preventDefault()
    const text = search.trim()
    if (!text) return
    if (shown.length === 1) navigate(`/services/${shown[0].slug}`)
    else navigate(`/services/all?q=${encodeURIComponent(text)}`)
  }

  return (
    <div className="container page">
      <section className="welcome">
        <h1 className="page-title">
          <Bi en="Find a worker near you" te="మీ దగ్గర పనివారిని కనుగొనండి" />
        </h1>
        <p className="muted">
          <Bi en="Choose a service and call directly." te="సేవను ఎంచుకుని నేరుగా కాల్ చేయండి." />
        </p>
      </section>

      <form className="search-box" role="search" onSubmit={searchWorkers}>
        <label htmlFor="home-search" className="sr-only">
          Search / వెతకండి
        </label>
        <span className="search-icon" aria-hidden="true">
          🔍
        </span>
        <input
          id="home-search"
          type="search"
          className="input search-input"
          placeholder="Search / వెతకండి (e.g. Plumber)"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          autoComplete="off"
          enterKeyHint="search"
        />
      </form>

      {loading && <p className="loading">Loading… / లోడ్ అవుతోంది…</p>}
      {error && <LoadError message={error} />}

      {!loading && !error && shown.length > 0 && <CategoryGrid categories={shown} />}

      {!loading && !error && q && shown.length === 0 && (
        <div className="card empty-state">
          <p>
            <Bi en="No service with this name." te="ఈ పేరుతో సేవ లేదు." />
          </p>
          <Link
            to={`/services/all?q=${encodeURIComponent(search.trim())}`}
            className="btn btn-primary btn-big"
          >
            <span className="btn-icon" aria-hidden="true">
              🔍
            </span>
            <Bi en={`Search workers for "${search.trim()}"`} te={`"${search.trim()}" కోసం పనివారిని వెతకండి`} />
          </Link>
        </div>
      )}

      <div className="home-actions">
        <RegisterButton />
        <Link to="/services" className="btn btn-outline btn-big">
          <span className="btn-icon" aria-hidden="true">
            📋
          </span>
          <Bi en="All Services" te="అన్ని సేవలు" />
        </Link>
      </div>
    </div>
  )
}
