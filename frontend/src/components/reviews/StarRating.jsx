import Bi from '../Bi.jsx'
import './reviews.css'

// Simple word for each star value (shown under the input stars).
const WORDS = {
  1: { en: 'Bad', te: 'బాగాలేదు' },
  2: { en: 'Not good', te: 'అంత బాగాలేదు' },
  3: { en: 'Okay', te: 'పరవాలేదు' },
  4: { en: 'Good', te: 'బాగుంది' },
  5: { en: 'Excellent', te: 'చాలా బాగుంది' },
}

function starKind(value, position) {
  if (value >= position - 0.25) return 'full'
  if (value >= position - 0.75) return 'half'
  return 'empty'
}

/**
 * Read-only: <StarRating value={4.3} size="md|lg" />
 * Input:     <StarRating value={n} onChange={fn} size="lg" />
 */
export default function StarRating({ value = 0, onChange, size = 'md' }) {
  const num = Number(value) || 0

  if (typeof onChange === 'function') {
    const chosen = WORDS[Math.round(num)]
    return (
      <div className={`rv-stars-input rv-size-${size}`}>
        <div className="rv-star-buttons" role="group" aria-label="Choose stars / నక్షత్రాలు ఎంచుకోండి">
          {[1, 2, 3, 4, 5].map((n) => (
            <button
              key={n}
              type="button"
              className={`rv-star-btn ${n <= num ? 'rv-on' : ''}`}
              aria-label={n === 1 ? '1 star' : `${n} stars`}
              aria-pressed={n === Math.round(num)}
              onClick={() => onChange(n)}
            >
              ★
            </button>
          ))}
        </div>
        <div className="rv-star-word" aria-live="polite">
          {chosen ? <Bi en={chosen.en} te={chosen.te} /> : <Bi en="Tap a star" te="నక్షత్రం నొక్కండి" />}
        </div>
      </div>
    )
  }

  const label = `${num.toFixed(1)} out of 5 stars`
  return (
    <span className={`rv-stars rv-size-${size}`} role="img" aria-label={label}>
      {[1, 2, 3, 4, 5].map((n) => (
        <span key={n} className={`rv-star rv-${starKind(num, n)}`} aria-hidden="true">
          ★
        </span>
      ))}
      {num > 0 && <span className="rv-number" aria-hidden="true">{num.toFixed(1)}</span>}
    </span>
  )
}
