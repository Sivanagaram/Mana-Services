import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getWorker } from '../api.js'
import Bi from '../components/Bi.jsx'
import CallButton, { ShareButton, WhatsAppButton } from '../components/CallButton.jsx'
import { formatPhone } from '../phone.js'
import ReviewForm from '../components/reviews/ReviewForm.jsx'
import ReviewList from '../components/reviews/ReviewList.jsx'
import StarRating from '../components/reviews/StarRating.jsx'
import { Avatar, Experience } from '../components/WorkerCard.jsx'
import LoadError from '../components/LoadError.jsx'

export default function WorkerDetailsPage() {
  const { id } = useParams()
  // result.id tells which worker the loaded data belongs to; a different id = still loading.
  const [result, setResult] = useState({ id: null, worker: null, error: null })
  const [refreshKey, setRefreshKey] = useState(0)
  const loading = result.id !== id
  const worker = loading ? null : result.worker
  const error = loading ? null : result.error

  const load = useCallback(
    () =>
      getWorker(id)
        .then((w) => setResult({ id, worker: w, error: null }))
        .catch((err) => setResult((r) => ({ id, worker: r.id === id ? r.worker : null, error: err }))),
    [id],
  )

  useEffect(() => {
    load()
  }, [load])

  function handleReviewed() {
    setRefreshKey((k) => k + 1)
    load() // refresh the average rating; the page stays visible meanwhile
  }

  if (loading && !worker) {
    return (
      <div className="container page">
        <p className="loading">Loading… / లోడ్ అవుతోంది…</p>
      </div>
    )
  }

  if (error && !worker) {
    // 400/404/422 = bad or old link (deleted worker, typo in the address).
    const notFound = [400, 404, 422].includes(error.status)
    return (
      <div className="container page">
        <div className="card empty-state">
          <div className="empty-emoji" aria-hidden="true">
            {notFound ? '🔍' : '⚠️'}
          </div>
          {notFound ? (
            <h1 className="page-title">
              <Bi en="Worker not found" te="పనివారు కనబడలేదు" />
            </h1>
          ) : (
            <LoadError message={error.message} />
          )}
          <Link to="/" className="btn btn-primary btn-big">
            <span className="btn-icon" aria-hidden="true">
              🏠
            </span>
            <Bi en="Go to Home" te="హోమ్‌కి వెళ్ళండి" />
          </Link>
        </div>
      </div>
    )
  }

  if (!worker) return null
  const count = worker.review_count || 0

  return (
    <div className="container page worker-details">
      <section className="card details-card">
        <Avatar worker={worker} size="lg" />
        <h1 className="page-title details-name">{worker.name}</h1>

        <ul className="details-info">
          <li>
            <span className="details-icon" aria-hidden="true">
              {worker.category_icon}
            </span>
            <Bi en={worker.category_name_en} te={worker.category_name_te} />
          </li>
          <li>
            <span className="details-icon" aria-hidden="true">
              📍
            </span>
            <span>{worker.village}</span>
          </li>
          <li>
            <span className="details-icon" aria-hidden="true">
              ⏳
            </span>
            <span>
              <span className="muted">Experience / అనుభవం: </span>
              <Experience years={worker.experience_years} />
            </span>
          </li>
          <li>
            <span className="details-icon" aria-hidden="true">
              ⭐
            </span>
            <span className="worker-rating">
              <StarRating value={worker.avg_rating || 0} size="lg" />
              <span className="muted">
                {worker.avg_rating ? `${worker.avg_rating} · ` : ''}({count}{' '}
                {count === 1 ? 'review' : 'reviews'} / రివ్యూలు)
              </span>
            </span>
          </li>
          <li>
            <span className="details-icon" aria-hidden="true">
              📱
            </span>
            <a className="details-phone" href={`tel:+91${worker.phone}`}>
              {formatPhone(worker.phone)}
            </a>
          </li>
        </ul>

        <CallButton phone={worker.phone} big className="btn-huge" />
        <div className="details-more-actions">
          <WhatsAppButton phone={worker.phone} workerName={worker.name} />
          <ShareButton worker={worker} />
        </div>
      </section>

      <section className="details-section">
        <ReviewForm key={worker.id} workerId={worker.id} onSubmitted={handleReviewed} />
      </section>

      <section className="details-section">
        <ReviewList workerId={worker.id} refreshKey={refreshKey} />
      </section>
    </div>
  )
}
