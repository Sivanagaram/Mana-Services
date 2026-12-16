import { useState } from 'react'
import { createReview } from '../../api.js'
import Bi from '../Bi.jsx'
import StarRating from './StarRating.jsx'
import './reviews.css'

const MAX_COMMENT = 300
const MAX_NAME = 40

const ratedKey = (workerId) => `mana_rated_${workerId}`

function readRated(workerId) {
  try {
    return localStorage.getItem(ratedKey(workerId)) === '1'
  } catch {
    return false
  }
}

function markRated(workerId) {
  try {
    localStorage.setItem(ratedKey(workerId), '1')
  } catch {
    // storage blocked: the server still stops duplicates
  }
}

/** <ReviewForm workerId={id} onSubmitted={() => …} /> */
export default function ReviewForm({ workerId, onSubmitted }) {
  const [rating, setRating] = useState(0)
  const [name, setName] = useState('')
  const [comment, setComment] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)
  const [alreadyRated, setAlreadyRated] = useState(() => readRated(workerId))

  if (done) {
    return (
      <div className="card rv-form">
        <div className="success-box" role="status">
          ✅ <Bi en="Thank you! Your rating is saved." te="ధన్యవాదాలు! మీ రేటింగ్ సేవ్ అయింది." />
        </div>
      </div>
    )
  }

  if (alreadyRated) {
    return (
      <div className="card rv-form">
        <div className="success-box" role="status">
          👍 <Bi en="You already rated this worker" te="మీరు ఇప్పటికే రేటింగ్ ఇచ్చారు" />
        </div>
      </div>
    )
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (sending) return
    if (rating < 1) {
      setError('Please tap the stars to rate / దయచేసి నక్షత్రాలు నొక్కి రేటింగ్ ఇవ్వండి')
      return
    }
    setSending(true)
    setError('')
    try {
      await createReview(workerId, {
        rating,
        comment: comment.trim(),
        customer_name: name.trim(),
      })
      markRated(workerId)
      setDone(true)
      if (onSubmitted) onSubmitted()
    } catch (err) {
      if (err && err.status === 409) {
        markRated(workerId)
        setAlreadyRated(true)
      } else {
        setError((err && err.message) || 'Something went wrong. Please try again / ఏదో తప్పు జరిగింది. మళ్ళీ ప్రయత్నించండి')
      }
    } finally {
      setSending(false)
    }
  }

  const nameId = `rv-name-${workerId}`
  const commentId = `rv-comment-${workerId}`

  return (
    <form className="card rv-form" onSubmit={handleSubmit} noValidate>
      <h2 className="rv-title">
        <Bi en="Rate this worker" te="ఈ పనివారికి రేటింగ్ ఇవ్వండి" />
      </h2>

      <StarRating
        value={rating}
        onChange={(n) => {
          setRating(n)
          setError('')
        }}
        size="lg"
      />

      <div className="form-field">
        <label htmlFor={nameId}>
          <Bi en="Your name (optional)" te="మీ పేరు (ఇష్టమైతే)" />
        </label>
        <input
          id={nameId}
          className="input"
          type="text"
          value={name}
          maxLength={MAX_NAME}
          autoComplete="name"
          autoCapitalize="words"
          onChange={(e) => setName(e.target.value)}
        />
      </div>

      <div className="form-field">
        <label htmlFor={commentId}>
          <Bi en="Short comment (optional)" te="చిన్న అభిప్రాయం (ఇష్టమైతే)" />
        </label>
        <textarea
          id={commentId}
          className="input rv-textarea"
          rows={3}
          value={comment}
          maxLength={MAX_COMMENT}
          autoCapitalize="sentences"
          onChange={(e) => setComment(e.target.value)}
        />
        <div className="muted rv-counter" aria-live="polite">
          {comment.length} / {MAX_COMMENT}
        </div>
      </div>

      {error && (
        <div className="error-box" role="alert">
          {error}
        </div>
      )}

      <button type="submit" className="btn btn-primary btn-big" disabled={sending}>
        {sending ? (
          <Bi en="Sending…" te="పంపుతోంది…" />
        ) : (
          <Bi en="Submit" te="పంపండి" />
        )}
      </button>
    </form>
  )
}
