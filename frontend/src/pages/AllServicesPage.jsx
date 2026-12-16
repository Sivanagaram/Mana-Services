import { useEffect, useState } from 'react'
import { getCategories } from '../api.js'
import Bi from '../components/Bi.jsx'
import { CategoryGrid, RegisterButton } from './HomePage.jsx'
import LoadError from '../components/LoadError.jsx'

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

export default function AllServicesPage() {
  const { categories, loading, error } = useCategories()

  return (
    <div className="container page">
      <h1 className="page-title">
        <Bi en="All Services" te="అన్ని సేవలు" />
      </h1>
      {loading && <p className="loading">Loading… / లోడ్ అవుతోంది…</p>}
      {error && <LoadError message={error} />}
      {!loading && !error && <CategoryGrid categories={categories} />}
      <div className="home-actions">
        <RegisterButton />
      </div>
    </div>
  )
}
