import { Link } from 'react-router-dom'
import { fileUrl } from '../api.js'
import Bi from './Bi.jsx'
import CallButton from './CallButton.jsx'
import StarRating from './reviews/StarRating.jsx'

function experienceText(years) {
  if (years === null || years === undefined || years === '') return '—'
  const n = Number(years)
  if (n === 1) return '1 year / 1 సంవత్సరం'
  return `${n} years / ${n} సంవత్సరాలు`
}

export function Avatar({ worker, size = 'md' }) {
  if (worker.photo_url) {
    return (
      <img
        className={`avatar avatar-${size}`}
        src={fileUrl(worker.photo_url)}
        alt={`Photo of ${worker.name} / ${worker.name} ఫోటో`}
        loading="lazy"
      />
    )
  }
  const letter = (worker.name || '?').trim().charAt(0).toUpperCase()
  return (
    <div className={`avatar avatar-${size} avatar-letter`} aria-hidden="true">
      {letter || worker.category_icon || '👤'}
    </div>
  )
}

export default function WorkerCard({ worker }) {
  const count = worker.review_count || 0
  return (
    <article className="card worker-card">
      <Link to={`/worker/${worker.id}`} className="worker-card-body">
        <Avatar worker={worker} />
        <div className="worker-card-info">
          <h3 className="worker-name">{worker.name}</h3>
          <div className="worker-line">
            <span aria-hidden="true">{worker.category_icon} </span>
            <Bi en={worker.category_name_en} te={worker.category_name_te} />
          </div>
          <div className="worker-line">
            <span aria-hidden="true">📍 </span>
            {worker.village}
          </div>
          <div className="worker-line">
            <span aria-hidden="true">⏳ </span>
            <Experience years={worker.experience_years} />
          </div>
          <div className="worker-line worker-rating">
            {count > 0 ? (
              <>
                <StarRating value={worker.avg_rating || 0} size="md" />
                <span className="muted">
                  ({count} {count === 1 ? 'review' : 'reviews'} / రివ్యూలు)
                </span>
              </>
            ) : (
              <span className="badge-new">🆕 New / కొత్త</span>
            )}
          </div>
        </div>
        <span className="worker-card-arrow" aria-hidden="true">
          ›
        </span>
      </Link>
      <CallButton phone={worker.phone} big />
    </article>
  )
}

export function Experience({ years }) {
  return <>{experienceText(years)}</>
}
