import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import Bi from '../components/Bi.jsx'
import { createWorker, getCategories, getVillages } from '../api.js'
import LoadError from '../components/LoadError.jsx'
import './RegisterPage.css'

const MAX_PHOTO_BYTES = 2 * 1024 * 1024 // same limit as the server
const PHOTO_TYPES = ['image/jpeg', 'image/png', 'image/webp']

// Same friendly messages the server uses (PLAN §5).
const MSG = {
  name: 'Please enter your name (2 to 60 letters) / దయచేసి మీ పేరు రాయండి (2 నుండి 60 అక్షరాలు)',
  phone: 'Please enter a correct 10-digit mobile number / దయచేసి సరైన 10 అంకెల మొబైల్ నంబర్ రాయండి',
  category: 'Please choose your service / దయచేసి మీ సేవను ఎంచుకోండి',
  village:
    'Please enter your village or town name (2 to 60 letters) / దయచేసి మీ గ్రామం లేదా పట్టణం పేరు రాయండి (2 నుండి 60 అక్షరాలు)',
  experience:
    'Experience must be a number of years from 0 to 60 / అనుభవం 0 నుండి 60 సంవత్సరాల మధ్య సంఖ్యగా ఉండాలి',
  photoType: 'Photo must be a JPG, PNG or WEBP picture / ఫోటో JPG, PNG లేదా WEBP చిత్రంగా ఉండాలి',
  photoSize: 'Photo is too big. Please use a photo under 2 MB / ఫోటో చాలా పెద్దది. 2 MB లోపు ఫోటో వాడండి',
}

const EMPTY_FORM = { name: '', phone: '', category_slug: '', village: '', experience_years: '' }

/** Telugu (౦-౯) and Hindi (०-९) keyboard digits → 0-9, then keep only digits. */
function onlyDigits(text) {
  return text
    .replace(/[౦-౯]/g, (d) => String(d.charCodeAt(0) - 0x0c66))
    .replace(/[०-९]/g, (d) => String(d.charCodeAt(0) - 0x0966))
    .replace(/\D/g, '')
}

/** Keep only digits; drop a pasted +91 / 0 prefix; max 10 digits. */
function cleanPhone(text) {
  let digits = onlyDigits(text)
  if (digits.length === 12 && digits.startsWith('91')) digits = digits.slice(2)
  else if (digits.length === 11 && digits.startsWith('0')) digits = digits.slice(1)
  return digits.slice(0, 10)
}

const MAX_PHOTO_SIDE = 1024

/**
 * Shrink a big photo to max 1024px JPEG so it uploads fast on slow phones.
 * force = always convert to JPEG (for HEIC and other phone formats the server can't read).
 * Returns the original file if it is already small or if converting fails.
 */
function shrinkPhoto(file, force = false) {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => {
      URL.revokeObjectURL(url)
      const scale = Math.min(1, MAX_PHOTO_SIDE / Math.max(img.width, img.height))
      if (!force && scale === 1 && file.size <= 1024 * 1024) return resolve(file)
      const canvas = document.createElement('canvas')
      canvas.width = Math.round(img.width * scale)
      canvas.height = Math.round(img.height * scale)
      const ctx = canvas.getContext('2d')
      ctx.fillStyle = '#fff' // JPEG has no transparency; avoid a black background
      ctx.fillRect(0, 0, canvas.width, canvas.height)
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      canvas.toBlob(
        (blob) => {
          if (!blob || (!force && blob.size >= file.size)) return resolve(file)
          const name = file.name.replace(/\.[^.]*$/, '') + '.jpg'
          resolve(new File([blob], name, { type: 'image/jpeg' }))
        },
        'image/jpeg',
        0.85,
      )
    }
    img.onerror = () => {
      URL.revokeObjectURL(url)
      resolve(file)
    }
    img.src = url
  })
}

function checkPhoto(file) {
  if (!file) return null
  if (!PHOTO_TYPES.includes(file.type)) return MSG.photoType
  if (file.size > MAX_PHOTO_BYTES) return MSG.photoSize
  return null
}

function validate(form, photo) {
  const errors = {}
  const name = form.name.trim().replace(/\s+/g, ' ')
  if (name.length < 2 || name.length > 60) errors.name = MSG.name
  if (!/^[6-9]\d{9}$/.test(form.phone)) errors.phone = MSG.phone
  if (!form.category_slug) errors.category_slug = MSG.category
  const village = form.village.trim().replace(/\s+/g, ' ')
  if (village.length < 2 || village.length > 60) errors.village = MSG.village
  const exp = form.experience_years.trim()
  if (exp !== '' && (!/^\d+$/.test(exp) || Number(exp) > 60)) errors.experience_years = MSG.experience
  const photoError = checkPhoto(photo)
  if (photoError) errors.photo = photoError
  return errors
}

function FieldError({ id, message }) {
  if (!message) return null
  return (
    <p id={id} className="reg-field-error" role="alert">
      ⚠️ {message}
    </p>
  )
}

function OptionalTag() {
  return <span className="reg-optional">Optional / ఐచ్ఛికం</span>
}

function SuccessScreen() {
  return (
    <div className="container reg-page">
      <div className="success-box reg-success">
        <div className="reg-success-icon" aria-hidden="true">
          ✅
        </div>
        <h1 className="page-title">
          <Bi en="Thank you!" te="ధన్యవాదాలు!" />
        </h1>
        <p className="reg-success-text">
          <Bi
            en="Your details will be checked and shown to customers soon"
            te="మీ వివరాలు త్వరలో కస్టమర్లకు చూపబడతాయి"
          />
        </p>
        <Link to="/" className="btn btn-primary btn-big reg-home-btn">
          🏠 <Bi en="Go Home" te="హోమ్‌కి వెళ్ళండి" />
        </Link>
      </div>
    </div>
  )
}

export default function RegisterPage() {
  const [categories, setCategories] = useState([])
  const [catLoading, setCatLoading] = useState(true)
  const [catError, setCatError] = useState('')
  const [villages, setVillages] = useState([])

  const [form, setForm] = useState(EMPTY_FORM)
  const [photo, setPhoto] = useState(null)
  const [photoUrl, setPhotoUrl] = useState('')
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [sending, setSending] = useState(false)
  const [done, setDone] = useState(false)
  const [preparingPhoto, setPreparingPhoto] = useState(false)

  useEffect(() => {
    let alive = true
    getCategories()
      .then((list) => alive && setCategories(list))
      .catch((err) => alive && setCatError(err.message))
      .finally(() => alive && setCatLoading(false))
    // Village suggestions are only a help; ignore failures.
    getVillages()
      .then((list) => alive && setVillages(list))
      .catch(() => {})
    return () => {
      alive = false
    }
  }, [])

  // Preview URL of the chosen photo; freed when replaced or when the page closes.
  const photoUrlRef = useRef('')
  useEffect(() => () => URL.revokeObjectURL(photoUrlRef.current), [])

  function choosePhoto(file) {
    if (photoUrlRef.current) URL.revokeObjectURL(photoUrlRef.current)
    photoUrlRef.current = file ? URL.createObjectURL(file) : ''
    setPhoto(file)
    setPhotoUrl(photoUrlRef.current)
  }

  function setField(field, value) {
    setForm((f) => ({ ...f, [field]: value }))
    setErrors((e) => (e[field] ? { ...e, [field]: undefined } : e))
  }

  async function onPhotoChange(event) {
    const input = event.target
    const picked = input.files?.[0] || null
    if (!picked) return
    const isImage = picked.type.startsWith('image/') || /\.(heic|heif)$/i.test(picked.name)
    if (!isImage) {
      setErrors((e) => ({ ...e, photo: MSG.photoType }))
      input.value = ''
      choosePhoto(null)
      return
    }
    setPreparingPhoto(true)
    // iPhone HEIC and other formats: try to turn them into JPEG right here on the phone.
    const file = await shrinkPhoto(picked, !PHOTO_TYPES.includes(picked.type))
    setPreparingPhoto(false)
    const error = checkPhoto(file)
    setErrors((e) => ({ ...e, photo: error || undefined }))
    if (error) {
      input.value = ''
      choosePhoto(null)
    } else {
      choosePhoto(file)
    }
  }

  function removePhoto() {
    choosePhoto(null)
    setErrors((e) => ({ ...e, photo: undefined }))
    const input = document.getElementById('reg-photo')
    if (input) input.value = ''
  }

  async function onSubmit(event) {
    event.preventDefault()
    if (sending || preparingPhoto) return
    setServerError('')

    const found = validate(form, photo)
    setErrors(found)
    const firstBad = Object.keys(found)[0]
    if (firstBad) {
      const el = document.getElementById(firstBad === 'photo' ? 'reg-photo-btn' : `reg-${firstBad}`)
      if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'center' })
        el.focus({ preventScroll: true })
      }
      return
    }

    const data = new FormData()
    data.append('name', form.name.trim())
    data.append('phone', form.phone)
    data.append('category_slug', form.category_slug)
    data.append('village', form.village.trim())
    data.append('experience_years', form.experience_years.trim())
    if (photo) data.append('photo', photo)

    setSending(true)
    try {
      await createWorker(data)
      setDone(true)
      window.scrollTo(0, 0)
    } catch (err) {
      setServerError(err.message)
    } finally {
      setSending(false)
    }
  }

  if (done) return <SuccessScreen />

  const hasErrors = Object.values(errors).some(Boolean)

  return (
    <div className="container reg-page">
      <h1 className="page-title">
        <Bi en="Register as Worker" te="పనివారిగా నమోదు చేసుకోండి" />
      </h1>
      <p className="muted reg-intro">
        <Bi
          en="Fill these few boxes. It is free."
          te="ఈ కొన్ని బాక్సులు నింపండి. ఇది ఉచితం."
        />
      </p>

      <form className="reg-form" onSubmit={onSubmit} noValidate>
        {/* Full name */}
        <div className="form-field reg-field">
          <label htmlFor="reg-name" className="reg-label">
            <span className="reg-icon" aria-hidden="true">👤</span>
            <Bi en="Full Name" te="పూర్తి పేరు" />
          </label>
          <p className="reg-help" id="reg-name-help">
            <Bi en="Write your name" te="మీ పేరు రాయండి" />
          </p>
          <input
            id="reg-name"
            className={`input${errors.name ? ' reg-input-bad' : ''}`}
            type="text"
            autoComplete="name"
            autoCapitalize="words"
            maxLength={60}
            value={form.name}
            onChange={(e) => setField('name', e.target.value)}
            aria-invalid={Boolean(errors.name)}
            aria-describedby="reg-name-help reg-name-error"
          />
          <FieldError id="reg-name-error" message={errors.name} />
        </div>

        {/* Mobile number */}
        <div className="form-field reg-field">
          <label htmlFor="reg-phone" className="reg-label">
            <span className="reg-icon" aria-hidden="true">📱</span>
            <Bi en="Mobile Number" te="మొబైల్ నంబర్" />
          </label>
          <p className="reg-help" id="reg-phone-help">
            <Bi
              en="10 numbers. Customers will call this number."
              te="10 అంకెలు. కస్టమర్లు ఈ నంబర్‌కి కాల్ చేస్తారు."
            />
          </p>
          <input
            id="reg-phone"
            className={`input reg-phone${errors.phone ? ' reg-input-bad' : ''}`}
            type="tel"
            inputMode="numeric"
            autoComplete="tel-national"
            placeholder="98765 43210"
            maxLength={16}
            value={form.phone}
            onChange={(e) => setField('phone', cleanPhone(e.target.value))}
            aria-invalid={Boolean(errors.phone)}
            aria-describedby="reg-phone-help reg-phone-error"
          />
          <p className="reg-count muted" aria-live="polite">
            {form.phone.length} / 10
          </p>
          <FieldError id="reg-phone-error" message={errors.phone} />
        </div>

        {/* Service */}
        <fieldset className="form-field reg-field reg-fieldset">
          <legend className="reg-label">
            <span className="reg-icon" aria-hidden="true">🧰</span>
            <Bi en="Your Service" te="మీ సేవ" />
          </legend>
          <p className="reg-help">
            <Bi en="Tap the work you do" te="మీరు చేసే పనిని నొక్కండి" />
          </p>
          {catLoading && <p className="muted">Loading… / లోడ్ అవుతోంది…</p>}
          {catError && <LoadError message={catError} />}
          <div className="reg-tiles" id="reg-category_slug" tabIndex={-1}>
            {categories.map((cat) => {
              const selected = form.category_slug === cat.slug
              return (
                <button
                  key={cat.slug}
                  type="button"
                  className={`reg-tile${selected ? ' reg-tile-selected' : ''}`}
                  aria-pressed={selected}
                  onClick={() => setField('category_slug', cat.slug)}
                >
                  {selected && (
                    <span className="reg-tile-check" aria-hidden="true">
                      ✔
                    </span>
                  )}
                  <span className="reg-tile-icon" aria-hidden="true">
                    {cat.icon}
                  </span>
                  <Bi en={cat.name_en} te={cat.name_te} />
                </button>
              )
            })}
          </div>
          <FieldError id="reg-category-error" message={errors.category_slug} />
        </fieldset>

        {/* Village */}
        <div className="form-field reg-field">
          <label htmlFor="reg-village" className="reg-label">
            <span className="reg-icon" aria-hidden="true">📍</span>
            <Bi en="Village / Town" te="గ్రామం / పట్టణం" />
          </label>
          <p className="reg-help" id="reg-village-help">
            <Bi en="Where do you work? Type or pick" te="మీరు ఎక్కడ పని చేస్తారు? రాయండి లేదా ఎంచుకోండి" />
          </p>
          <input
            id="reg-village"
            className={`input${errors.village ? ' reg-input-bad' : ''}`}
            type="text"
            list="reg-village-list"
            autoComplete="off"
            maxLength={60}
            value={form.village}
            onChange={(e) => setField('village', e.target.value)}
            aria-invalid={Boolean(errors.village)}
            aria-describedby="reg-village-help reg-village-error"
          />
          <datalist id="reg-village-list">
            {villages.map((v) => (
              <option key={v} value={v} />
            ))}
          </datalist>
          <FieldError id="reg-village-error" message={errors.village} />
        </div>

        {/* Experience (optional) */}
        <div className="form-field reg-field">
          <label htmlFor="reg-experience_years" className="reg-label">
            <span className="reg-icon" aria-hidden="true">⏳</span>
            <Bi en="Experience (years)" te="అనుభవం (సంవత్సరాలు)" />
            <OptionalTag />
          </label>
          <p className="reg-help" id="reg-exp-help">
            <Bi en="How many years have you done this work?" te="ఈ పని ఎన్ని సంవత్సరాలుగా చేస్తున్నారు?" />
          </p>
          <input
            id="reg-experience_years"
            className={`input reg-exp${errors.experience_years ? ' reg-input-bad' : ''}`}
            type="text"
            inputMode="numeric"
            maxLength={2}
            placeholder="5"
            value={form.experience_years}
            onChange={(e) => setField('experience_years', onlyDigits(e.target.value).slice(0, 2))}
            aria-invalid={Boolean(errors.experience_years)}
            aria-describedby="reg-exp-help reg-exp-error"
          />
          <FieldError id="reg-exp-error" message={errors.experience_years} />
        </div>

        {/* Photo (optional) */}
        <div className="form-field reg-field">
          <span className="reg-label">
            <span className="reg-icon" aria-hidden="true">📷</span>
            <Bi en="Profile Photo" te="ప్రొఫైల్ ఫోటో" />
            <OptionalTag />
          </span>
          <p className="reg-help">
            <Bi en="A clear photo of your face helps customers trust you" te="మీ ముఖం స్పష్టంగా ఉన్న ఫోటో కస్టమర్లకు నమ్మకం ఇస్తుంది" />
          </p>
          {preparingPhoto && <p className="muted">Loading… / లోడ్ అవుతోంది…</p>}
          {photoUrl && (
            <div className="reg-preview">
              <img src={photoUrl} alt="Your photo / మీ ఫోటో" />
            </div>
          )}
          <input
            id="reg-photo"
            className="reg-file-input"
            type="file"
            accept="image/*"
            onChange={onPhotoChange}
          />
          <label htmlFor="reg-photo" id="reg-photo-btn" tabIndex={-1} className="btn reg-photo-btn">
            📷{' '}
            {photo ? (
              <Bi en="Change photo" te="ఫోటో మార్చండి" />
            ) : (
              <Bi en="Add photo" te="ఫోటో పెట్టండి" />
            )}
          </label>
          {photo && (
            <button type="button" className="btn reg-remove-btn" onClick={removePhoto}>
              ✖ <Bi en="Remove photo" te="ఫోటో తీసివేయండి" />
            </button>
          )}
          <FieldError id="reg-photo-error" message={errors.photo} />
        </div>

        {hasErrors && (
          <div className="error-box" role="alert">
            Please fix the red boxes above / దయచేసి పైన ఎరుపు బాక్సులను సరిచేయండి
          </div>
        )}
        {serverError && (
          <div className="error-box" role="alert">
            {serverError}
          </div>
        )}

        <button type="submit" className="btn btn-primary btn-big reg-submit" disabled={sending || preparingPhoto}>
          {sending ? (
            <Bi en="Sending… please wait" te="పంపుతోంది… దయచేసి ఆగండి" />
          ) : (
            <>
              ✅ <Bi en="Submit" te="సమర్పించండి" />
            </>
          )}
        </button>
      </form>
    </div>
  )
}
