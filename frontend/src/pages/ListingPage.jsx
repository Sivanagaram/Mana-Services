import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { getCategories, getWorkers } from '../api.js'
import Bi from '../components/Bi.jsx'
import VillagePicker from '../components/VillagePicker.jsx'
import WorkerCard from '../components/WorkerCard.jsx'
import { RegisterButton } from './HomePage.jsx'
import LoadError from '../components/LoadError.jsx'

const VILLAGE_KEY = 'mana_village'

function readStoredVillage() {
  try {
    return localStorage.getItem(VILLAGE_KEY) || ''
  } catch {
    return ''
  }
}

function storeVillage(v) {
  try {
    if (v) localStorage.setItem(VILLAGE_KEY, v)
    else localStorage.removeItem(VILLAGE_KEY)
  } catch {
    // storage blocked: just don't remember
  }
}

// slug "all" = every category (used by the home page search).
export default function ListingPage() {
  const { slug } = useParams()
  const [params, setParams] = useSearchParams()
  const isAll = slug === 'all'
  const q = params.get('q') || ''
  const urlVillage = params.get('village')
  const village = urlVillage ?? readStoredVillage()

  // Loaded results remember which request they belong to; "loading" = no result for the current one yet.
  const requestKey = JSON.stringify([slug, village, q])
  const [categories, setCategories] = useState(null) // null = not loaded yet
  const [result, setResult] = useState({ key: null, workers: [], error: '' })
  const loading = result.key !== requestKey
  const workers = loading ? [] : result.workers
  const error = loading ? '' : result.error
  const category = isAll || !categories ? null : categories.find((c) => c.slug === slug) || null
  const unknownService = !isAll && Array.isArray(categories) && categories.length > 0 && !category

  // Put the remembered village into the URL the first time.
  useEffect(() => {
    if (urlVillage === null && village) {
      const next = new URLSearchParams(params)
      next.set('village', village)
      setParams(next, { replace: true })
    }
  }, [urlVillage, village, params, setParams])

  useEffect(() => {
    let alive = true
    getCategories()
      .then((list) => alive && setCategories(Array.isArray(list) ? list : []))
      .catch(() => alive && setCategories([]))
    return () => {
      alive = false
    }
  }, [])

  useEffect(() => {
    let alive = true
    getWorkers({ category: isAll ? undefined : slug, village, q })
      .then((list) => alive && setResult({ key: requestKey, workers: Array.isArray(list) ? list : [], error: '' }))
      .catch((err) => alive && setResult({ key: requestKey, workers: [], error: err.message }))
    return () => {
      alive = false
    }
  }, [slug, isAll, village, q, requestKey])

  function changeVillage(v) {
    storeVillage(v)
    const next = new URLSearchParams(params)
    if (v) next.set('village', v)
    else next.set('village', '') // empty = all villages (and don't re-apply the remembered one)
    setParams(next, { replace: true })
  }

  let title
  if (isAll) {
    title = q ? (
      <Bi en={`Workers for "${q}"`} te={`"${q}" కోసం పనివారు`} />
    ) : (
      <Bi en="All workers" te="అందరు పనివారు" />
    )
  } else if (category) {
    title = <Bi en={category.name_en} te={category.name_te} />
  } else {
    title = <Bi en="Workers" te="పనివారు" />
  }

  if (unknownService) {
    return (
      <div className="container page">
        <div className="card empty-state">
          <div className="empty-emoji" aria-hidden="true">
            🔍
          </div>
          <h1 className="page-title">
            <Bi en="Service not found" te="ఈ సేవ కనబడలేదు" />
          </h1>
          <Link to="/services" className="btn btn-primary btn-big">
            <span className="btn-icon" aria-hidden="true">
              📋
            </span>
            <Bi en="See all services" te="అన్ని సేవలు చూడండి" />
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="container page">
      <h1 className="page-title listing-title">
        {category && (
          <span className="listing-icon" aria-hidden="true">
            {category.icon}
          </span>
        )}
        {title}
      </h1>

      <VillagePicker value={village} onChange={changeVillage} />

      {loading && <p className="loading">Loading… / లోడ్ అవుతోంది…</p>}
      {error && <LoadError message={error} />}

      {!loading && !error && workers.length > 0 && (
        <>
          <p className="muted result-count">
            {workers.length} {workers.length === 1 ? 'worker found' : 'workers found'} /{' '}
            {workers.length} పనివారు దొరికారు
          </p>
          <ul className="worker-list">
            {workers.map((w) => (
              <li key={w.id}>
                <WorkerCard worker={w} />
              </li>
            ))}
          </ul>
        </>
      )}

      {!loading && !error && workers.length === 0 && (
        <div className="card empty-state">
          <div className="empty-emoji" aria-hidden="true">
            🙏
          </div>
          <p>
            <Bi
              en={village ? `No workers in ${village} yet.` : 'No workers here yet.'}
              te={village ? `${village}లో ఇంకా పనివారు లేరు.` : 'ఇక్కడ ఇంకా పనివారు లేరు.'}
            />
          </p>
          {village && (
            <button type="button" className="btn btn-outline btn-big" onClick={() => changeVillage('')}>
              <span className="btn-icon" aria-hidden="true">
                🗺️
              </span>
              <Bi en="See all villages" te="అన్ని గ్రామాలు చూడండి" />
            </button>
          )}
          <p className="muted">
            <Bi en="Do you do this work? Join for free." te="మీరు ఈ పని చేస్తారా? ఉచితంగా చేరండి." />
          </p>
          <RegisterButton />
        </div>
      )}
    </div>
  )
}
