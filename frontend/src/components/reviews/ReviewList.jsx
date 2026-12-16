import { useEffect, useState } from 'react'
import { getReviews } from '../../api.js'
import Bi from '../Bi.jsx'
import StarRating from './StarRating.jsx'
import './reviews.css'

// Server sends "YYYY-MM-DD HH:MM:SS" in UTC -> "14 Dec 2026".
function simpleDate(text) {
  if (!text) return ''
  const d = new Date(String(text).replace(' ', 'T') + 'Z')
  if (Number.isNaN(d.getTime())) return String(text).slice(0, 10)
  return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

/** <ReviewList workerId={id} refreshKey={n} /> */
export default function ReviewList({ workerId, refreshKey = 0 }) {
  // Result of the last finished load, tagged with what it was loaded for.
  // While the tag differs from the current worker/refresh, we are loading.
  const currentKey = `${workerId}:${refreshKey}`
  const [result, setResult] = useState({ key: null, reviews: [], error: '' })
  const loading = result.key !== currentKey
  const reviews = result.reviews
  const error = result.error

  useEffect(() => {
    let cancelled = false
    const key = `${workerId}:${refreshKey}`
    getReviews(workerId)
      .then((list) => {
        if (!cancelled) setResult({ key, reviews: Array.isArray(list) ? list : [], error: '' })
      })
      .catch((err) => {
        if (!cancelled) {
          setResult({
            key,
            reviews: [],
            error: (err && err.message) || 'Could not load reviews / రివ్యూలు లోడ్ కాలేదు',
          })
        }
      })
    return () => {
      cancelled = true
    }
  }, [workerId, refreshKey])

  return (
    <section className="rv-list" aria-label="Reviews">
      <h2 className="rv-title">
        <Bi en="Reviews" te="రివ్యూలు" />
      </h2>

      {loading && (
        <p className="muted">
          <Bi en="Loading…" te="లోడ్ అవుతోంది…" />
        </p>
      )}

      {!loading && error && (
        <div className="error-box" role="alert">
          {error}
        </div>
      )}

      {!loading && !error && reviews.length === 0 && (
        <p className="muted rv-empty">
          <Bi en="No reviews yet" te="ఇంకా రివ్యూలు లేవు" />
        </p>
      )}

      {!loading && !error && reviews.length > 0 && (
        <ul className="rv-items">
          {reviews.map((r) => (
            <li key={r.id} className="card rv-item">
              <div className="rv-item-head">
                <span className="rv-name">
                  👤 {r.customer_name ? r.customer_name : 'Customer / కస్టమర్'}
                </span>
                <span className="muted rv-date">{simpleDate(r.created_at)}</span>
              </div>
              <StarRating value={r.rating} size="md" />
              {r.comment && <p className="rv-comment">{r.comment}</p>}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
