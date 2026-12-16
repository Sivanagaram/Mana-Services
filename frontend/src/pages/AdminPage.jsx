import { useCallback, useEffect, useState } from 'react'
import {
  adminChangePassword,
  adminCheck,
  adminDeleteReview,
  adminDeleteWorker,
  adminGetReviews,
  adminGetWorkers,
  adminUpdateWorker,
  fileUrl,
  getCategories,
} from '../api.js'
import Bi from '../components/Bi.jsx'
import { formatPhone } from '../phone.js'
import PasswordInput from '../components/PasswordInput.jsx'

const CREDS_KEY = 'mana_admin_creds'
const LOADING = 'Loading… / లోడ్ అవుతోంది…'

function readCreds() {
  try {
    const c = JSON.parse(sessionStorage.getItem(CREDS_KEY) || 'null')
    return c && c.username ? c : null
  } catch {
    return null
  }
}

function saveCreds(creds) {
  try {
    if (creds) sessionStorage.setItem(CREDS_KEY, JSON.stringify(creds))
    else sessionStorage.removeItem(CREDS_KEY)
  } catch {
    // storage blocked: login lasts until page reload
  }
}

// Server time is "YYYY-MM-DD HH:MM:SS" in UTC -> "14 Dec 2026, 3:05 pm" (phone's own time).
function niceDate(text) {
  if (!text) return ''
  const d = new Date(String(text).replace(' ', 'T') + 'Z')
  if (Number.isNaN(d.getTime())) return String(text)
  return d.toLocaleString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit' })
}

function matches(w, text) {
  if (!text) return true
  const t = text.toLowerCase()
  const digits = text.replace(/\D/g, '')
  return (
    w.name.toLowerCase().includes(t) ||
    w.village.toLowerCase().includes(t) ||
    (w.category_name_en || '').toLowerCase().includes(t) ||
    (w.category_name_te || '').includes(text) ||
    (digits.length >= 3 && w.phone.includes(digits)) ||
    String(w.id) === text.replace('#', '')
  )
}

const STATUS_LABEL = {
  pending: '⏳ Waiting / వేచి ఉంది',
  approved: '✅ Approved / ఆమోదించబడింది',
  rejected: '❌ Rejected / తిరస్కరించబడింది',
}

// ---------- Login ----------

function LoginForm({ onLogin, notice }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(e) {
    e.preventDefault()
    const creds = { username: username.trim(), password }
    setBusy(true)
    setError('')
    try {
      await adminCheck(creds)
      onLogin(creds)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <form className="card admin-login" onSubmit={submit}>
      {notice && !error && <div className="error-box">{notice}</div>}
      <div className="form-field">
        <label htmlFor="admin-user">
          <Bi en="Username" te="యూజర్ పేరు" />
        </label>
        <input
          id="admin-user"
          className="input"
          autoComplete="username"
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
        />
      </div>
      <div className="form-field">
        <label htmlFor="admin-pass">
          <Bi en="Password" te="పాస్‌వర్డ్" />
        </label>
        <PasswordInput
          id="admin-pass"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
      </div>
      {error && <div className="error-box">{error}</div>}
      <button type="submit" className="btn btn-primary btn-big" disabled={busy || !username || !password}>
        {busy ? 'Checking… / తనిఖీ చేస్తోంది…' : <Bi en="Login" te="లాగిన్" />}
      </button>
    </form>
  )
}

// ---------- Worker edit form ----------

function EditWorkerForm({ worker, categories, onSave, onCancel, busy }) {
  const [form, setForm] = useState({
    name: worker.name || '',
    phone: worker.phone || '',
    category_slug: worker.category_slug || '',
    village: worker.village || '',
    experience_years: worker.experience_years ?? '',
  })
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }))
  const idp = `edit-${worker.id}`

  function submit(e) {
    e.preventDefault()
    const exp = String(form.experience_years).trim()
    onSave({
      name: form.name,
      phone: form.phone,
      category_slug: form.category_slug,
      village: form.village,
      experience_years: exp === '' ? null : Number(exp),
    })
  }

  return (
    <form className="admin-edit" onSubmit={submit}>
      <div className="form-field">
        <label htmlFor={`${idp}-name`}>Name / పేరు</label>
        <input id={`${idp}-name`} className="input" value={form.name} onChange={set('name')} required />
      </div>
      <div className="form-field">
        <label htmlFor={`${idp}-phone`}>Mobile / మొబైల్</label>
        <input
          id={`${idp}-phone`}
          className="input"
          type="tel"
          inputMode="tel"
          value={form.phone}
          onChange={set('phone')}
          required
        />
      </div>
      <div className="form-field">
        <label htmlFor={`${idp}-cat`}>Service / సేవ</label>
        <select id={`${idp}-cat`} className="input select" value={form.category_slug} onChange={set('category_slug')}>
          {categories.length === 0 && <option value={form.category_slug}>{worker.category_name_en}</option>}
          {categories.map((c) => (
            <option key={c.slug} value={c.slug}>
              {c.icon} {c.name_en} / {c.name_te}
            </option>
          ))}
        </select>
      </div>
      <div className="form-field">
        <label htmlFor={`${idp}-village`}>Village / గ్రామం</label>
        <input id={`${idp}-village`} className="input" value={form.village} onChange={set('village')} required />
      </div>
      <div className="form-field">
        <label htmlFor={`${idp}-exp`}>Experience (years) / అనుభవం (సంవత్సరాలు)</label>
        <input
          id={`${idp}-exp`}
          className="input"
          type="text"
          inputMode="numeric"
          maxLength={2}
          value={form.experience_years}
          onChange={(e) => setForm((f) => ({ ...f, experience_years: e.target.value.replace(/\D/g, '').slice(0, 2) }))}
        />
      </div>
      <div className="admin-actions">
        <button type="submit" className="btn btn-primary" disabled={busy}>
          💾 Save / సేవ్
        </button>
        <button type="button" className="btn btn-outline" onClick={onCancel} disabled={busy}>
          Cancel / రద్దు
        </button>
      </div>
    </form>
  )
}

// ---------- One worker row ----------

function WorkerItem({ worker: w, mode, categories, busy, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false)
  const [error, setError] = useState('')

  async function run(fields) {
    setError('')
    const message = await onUpdate(w, fields)
    if (message) setError(message)
    return !message
  }

  async function save(fields) {
    if (await run(fields)) setEditing(false)
  }

  async function remove() {
    setError('')
    const message = await onDelete(w)
    if (message) setError(message)
  }

  return (
    <li className={`card admin-item admin-status-${w.approval_status}`}>
      <div className="admin-item-head">
        {w.photo_url && (
          <a href={fileUrl(w.photo_url)} target="_blank" rel="noopener noreferrer">
            <img className="admin-photo" src={fileUrl(w.photo_url)} alt={`Photo of ${w.name}`} loading="lazy" />
          </a>
        )}
        <div className="admin-item-main">
          <strong>
            #{w.id} {w.name}
          </strong>
          <span>
            {w.category_icon} {w.category_name_en} / {w.category_name_te}
          </span>
          <span>
            📍 {w.village} · ⏳ {w.experience_years ?? '—'} yrs
          </span>
          <span>
            📱 <a href={`tel:+91${w.phone}`}>{formatPhone(w.phone)}</a>
          </span>
          <span className="muted">
            ⭐ {w.review_count ? `${w.avg_rating} (${w.review_count})` : 'No reviews'} · 🕒 {niceDate(w.created_at)}
          </span>
          <span className={`admin-badge admin-badge-${w.approval_status}`}>
            {STATUS_LABEL[w.approval_status] || w.approval_status}
          </span>
        </div>
      </div>
      {error && (
        <div className="error-box" role="alert">
          {error}
        </div>
      )}

      {editing ? (
        <EditWorkerForm
          worker={w}
          categories={categories}
          busy={busy}
          onSave={save}
          onCancel={() => {
            setEditing(false)
            setError('')
          }}
        />
      ) : mode === 'pending' ? (
        <div className="admin-actions admin-actions-big">
          <button
            type="button"
            className="btn btn-call btn-big"
            disabled={busy}
            onClick={() => run({ approval_status: 'approved' })}
          >
            ✅ <Bi en="Approve" te="ఆమోదించు" />
          </button>
          <button
            type="button"
            className="btn btn-danger btn-big"
            disabled={busy}
            onClick={() => run({ approval_status: 'rejected' })}
          >
            ❌ <Bi en="Reject" te="తిరస్కరించు" />
          </button>
        </div>
      ) : (
        <div className="admin-actions">
          <button type="button" className="btn btn-outline" disabled={busy} onClick={() => setEditing(true)}>
            ✏️ Edit / మార్చు
          </button>
          {w.approval_status === 'approved' ? (
            <button
              type="button"
              className="btn btn-outline"
              disabled={busy}
              onClick={() => run({ approval_status: 'rejected' })}
            >
              ❌ Reject / తిరస్కరించు
            </button>
          ) : (
            <button
              type="button"
              className="btn btn-call"
              disabled={busy}
              onClick={() => run({ approval_status: 'approved' })}
            >
              ✅ Approve / ఆమోదించు
            </button>
          )}
          <button type="button" className="btn btn-danger" disabled={busy} onClick={remove}>
            🗑️ Delete / తొలగించు
          </button>
        </div>
      )}
    </li>
  )
}

// ---------- Reviews tab ----------

function ReviewsTab({ creds, fail }) {
  const [list, setList] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  useEffect(() => {
    let alive = true
    adminGetReviews(creds)
      .then((l) => alive && setList(l || []))
      .catch((err) => alive && fail(err, setError))
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
  }, [creds, fail])

  async function remove(r) {
    if (!window.confirm('Delete this review? / ఈ రివ్యూను తొలగించాలా?')) return
    setBusyId(r.id)
    setError('')
    try {
      await adminDeleteReview(creds, r.id)
      setList((l) => l.filter((x) => x.id !== r.id))
    } catch (err) {
      fail(err, setError)
    } finally {
      setBusyId(null)
    }
  }

  if (loading) return <p className="loading">{LOADING}</p>

  return (
    <>
      {error && <div className="error-box">{error}</div>}
      {list.length === 0 && <p className="muted">No reviews / రివ్యూలు లేవు</p>}
      <ul className="admin-list">
        {list.map((r) => (
          <li key={r.id} className="card admin-item">
            <div className="admin-item-main">
              <strong>
                {'⭐'.repeat(r.rating)} → {r.worker_name} (#{r.worker_id})
              </strong>
              {r.comment && <span>“{r.comment}”</span>}
              <span className="muted">
                {r.customer_name || 'No name / పేరు లేదు'} · 🕒 {niceDate(r.created_at)}
              </span>
            </div>
            <div className="admin-actions">
              <button type="button" className="btn btn-danger" disabled={busyId === r.id} onClick={() => remove(r)}>
                🗑️ Delete / తొలగించు
              </button>
            </div>
          </li>
        ))}
      </ul>
    </>
  )
}

// ---------- Change password tab ----------

function PasswordTab({ creds, onChanged, fail }) {
  const [next, setNext] = useState('')
  const [again, setAgain] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setError('')
    setDone(false)
    if (next.length < 8) return setError('New password must be at least 8 characters / కనీసం 8 అక్షరాలు ఉండాలి')
    if (next.length > 100) return setError('New password is too long (max 100) / చాలా పొడవుగా ఉంది')
    if (next !== next.trim()) return setError('No spaces at the start or end / మొదట లేదా చివర ఖాళీ వద్దు')
    if (next !== again) return setError('Both new passwords must be the same / రెండు పాస్‌వర్డ్‌లు ఒకేలా ఉండాలి')
    if (next === creds.password) return setError('This is your current password / ఇది మీ ప్రస్తుత పాస్‌వర్డ్')
    setBusy(true)
    try {
      await adminChangePassword(creds, next)
      onChanged({ ...creds, password: next })
      setNext('')
      setAgain('')
      setDone(true)
    } catch (err) {
      fail(err, setError)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="card admin-login admin-password" onSubmit={submit}>
      <h2 className="section-title">🔑 Change password / పాస్‌వర్డ్ మార్చండి</h2>
      <p className="muted">👤 {creds.username}</p>
      <div className="form-field">
        <label htmlFor="admin-new-pass">New password / కొత్త పాస్‌వర్డ్ (8+)</label>
        <PasswordInput
          id="admin-new-pass"
          autoComplete="new-password"
          value={next}
          onChange={(e) => setNext(e.target.value)}
        />
      </div>
      <div className="form-field">
        <label htmlFor="admin-new-pass2">Type it again / మళ్ళీ రాయండి</label>
        <PasswordInput
          id="admin-new-pass2"
          autoComplete="new-password"
          value={again}
          onChange={(e) => setAgain(e.target.value)}
        />
      </div>
      {error && (
        <div className="error-box" role="alert">
          {error}
        </div>
      )}
      {done && (
        <div className="success-box" role="status">
          ✅ Password changed. Use the new one next time / పాస్‌వర్డ్ మారింది
        </div>
      )}
      <button type="submit" className="btn btn-primary btn-big" disabled={busy || !next || !again}>
        {busy ? 'Saving… / సేవ్ అవుతోంది…' : '💾 Save new password / సేవ్'}
      </button>
    </form>
  )
}

// ---------- Page ----------

export default function AdminPage() {
  const [creds, setCreds] = useState(readCreds)
  const [notice, setNotice] = useState('')
  const [tab, setTab] = useState('pending')
  const [workers, setWorkers] = useState([])
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(() => Boolean(readCreds()))
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)
  const [flash, setFlash] = useState('')
  const [search, setSearch] = useState('')

  const logout = useCallback((message = '') => {
    saveCreds(null)
    setCreds(null)
    setWorkers([])
    setNotice(message)
  }, [])

  // 401 = logged out; anything else is shown in the given error setter.
  const fail = useCallback(
    (err, show) => {
      if (err.status === 401) logout(err.message)
      else show(err.message)
    },
    [logout],
  )

  useEffect(() => {
    if (!creds) return
    let alive = true
    adminGetWorkers(creds)
      .then((l) => alive && setWorkers(l || []))
      .catch((err) => alive && fail(err, setError))
      .finally(() => alive && setLoading(false))
    getCategories()
      .then((l) => alive && setCategories(l || []))
      .catch(() => {})
    return () => {
      alive = false
    }
  }, [creds, fail])

  function login(c) {
    saveCreds(c)
    setNotice('')
    setError('')
    setLoading(true)
    setCreds(c)
  }

  async function updateWorker(w, fields) {
    setBusyId(w.id)
    setError('')
    setFlash('')
    try {
      const updated = await adminUpdateWorker(creds, w.id, fields)
      setWorkers((l) => l.map((x) => (x.id === w.id ? updated : x)))
      if (fields.approval_status === 'approved' && w.approval_status !== 'approved') {
        setFlash(`✅ ${updated.name} approved — customers can see them now / ఇప్పుడు కస్టమర్లకు కనిపిస్తారు`)
      } else if (fields.approval_status === 'rejected' && w.approval_status !== 'rejected') {
        setFlash(`❌ ${updated.name} rejected — hidden from customers / కస్టమర్లకు కనిపించరు`)
      } else {
        setFlash(`💾 ${updated.name} saved / సేవ్ అయింది`)
      }
      return ''
    } catch (err) {
      if (err.status === 401) logout(err.message)
      return err.message
    } finally {
      setBusyId(null)
    }
  }

  async function deleteWorker(w) {
    if (!window.confirm(`Delete ${w.name}? This cannot be undone.\n${w.name} ను తొలగించాలా?`)) return ''
    setBusyId(w.id)
    setFlash('')
    try {
      await adminDeleteWorker(creds, w.id)
      setWorkers((l) => l.filter((x) => x.id !== w.id))
      setFlash(`🗑️ ${w.name} deleted / తొలగించబడింది`)
      return ''
    } catch (err) {
      if (err.status === 404) {
        setWorkers((l) => l.filter((x) => x.id !== w.id)) // already deleted (another tab or admin)
        return ''
      }
      if (err.status === 401) logout(err.message)
      return err.message
    } finally {
      setBusyId(null)
    }
  }

  if (!creds) {
    return (
      <div className="container page">
        <h1 className="page-title">
          <Bi en="Admin Login" te="అడ్మిన్ లాగిన్" />
        </h1>
        <LoginForm onLogin={login} notice={notice} />
      </div>
    )
  }

  // Each tab shows (and counts) only one group, so approving moves a worker
  // from "Waiting" (count goes down) to "Approved" (count goes up).
  const byStatus = (s) => workers.filter((w) => w.approval_status === s)
  const groups = { pending: byStatus('pending'), approved: byStatus('approved'), rejected: byStatus('rejected') }
  const shown = (groups[tab] || []).filter((w) => matches(w, search.trim()))
  const tabs = [
    { id: 'pending', label: `⏳ Waiting / వేచి ఉన్నవి (${groups.pending.length})` },
    { id: 'approved', label: `✅ Approved / ఆమోదించినవి (${groups.approved.length})` },
    { id: 'rejected', label: `❌ Rejected / తిరస్కరించినవి (${groups.rejected.length})` },
    { id: 'reviews', label: '⭐ Reviews / రివ్యూలు' },
    { id: 'password', label: '🔑 Password / పాస్‌వర్డ్' },
  ]
  const EMPTY_TEXT = {
    pending: 'Nobody waiting 🎉 / ఎవరూ వేచి లేరు',
    approved: 'No approved workers yet / ఇంకా ఆమోదించిన పనివారు లేరు',
    rejected: 'No rejected workers / తిరస్కరించిన పనివారు లేరు',
  }

  return (
    <div className="container page">
      <div className="admin-top">
        <h1 className="page-title">
          <Bi en="Admin" te="అడ్మిన్" />
        </h1>
        <button type="button" className="btn btn-outline" onClick={() => logout()}>
          🔒 Logout / బయటకు
        </button>
      </div>
      <p className="muted">
        👤 {creds.username} · 👷 Total workers / మొత్తం పనివారు: {workers.length} · 👀 Customers can see /
        కస్టమర్లకు కనిపించేవారు: {groups.approved.length}
      </p>
      {flash && (
        <div className="success-box" role="status">
          {flash}
        </div>
      )}

      <div className="admin-tabs" role="tablist">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            className={`btn ${tab === t.id ? 'btn-primary' : 'btn-outline'}`}
            onClick={() => {
              setTab(t.id)
              setFlash('')
              setSearch('')
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'reviews' ? (
        <ReviewsTab creds={creds} fail={fail} />
      ) : tab === 'password' ? (
        <PasswordTab
          creds={creds}
          fail={fail}
          onChanged={(c) => {
            saveCreds(c)
            setCreds(c)
          }}
        />
      ) : loading ? (
        <p className="loading">{LOADING}</p>
      ) : (
        <>
          {error && <div className="error-box">{error}</div>}
          {groups[tab].length > 0 && (
            <div className="form-field admin-search">
              <label htmlFor="admin-search" className="sr-only">
                Search / వెతకండి
              </label>
              <input
                id="admin-search"
                type="search"
                className="input"
                placeholder="🔍 Name, phone, village / పేరు, ఫోన్, గ్రామం"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                autoComplete="off"
              />
            </div>
          )}
          {groups[tab].length === 0 && <p className="muted">{EMPTY_TEXT[tab]}</p>}
          {groups[tab].length > 0 && shown.length === 0 && (
            <p className="muted">No match for "{search.trim()}" / సరిపోలేదు</p>
          )}
          <ul className="admin-list">
            {shown.map((w) => (
              <WorkerItem
                key={w.id}
                worker={w}
                mode={tab}
                categories={categories}
                busy={busyId === w.id}
                onUpdate={updateWorker}
                onDelete={deleteWorker}
              />
            ))}
          </ul>
        </>
      )}
    </div>
  )
}
