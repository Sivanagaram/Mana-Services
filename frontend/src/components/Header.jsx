import { Link, useLocation, useNavigate } from 'react-router-dom'
import Bi from './Bi.jsx'

export default function Header() {
  const location = useLocation()
  const navigate = useNavigate()
  const isHome = location.pathname === '/'

  function goBack() {
    // If the user opened this page directly there is no history to go back to.
    const idx = window.history.state && window.history.state.idx
    if (typeof idx === 'number' && idx > 0) navigate(-1)
    else navigate('/')
  }

  return (
    <header className="app-header">
      <div className="container app-header-inner">
        <Link to="/" className="app-brand" aria-label="Home / హోమ్ – Mana Services / మన సేవలు">
          <span className="app-brand-icon" aria-hidden="true">
            🏠
          </span>
          <Bi en="Mana Services" te="మన సేవలు" />
        </Link>
        {!isHome && (
          <button type="button" className="btn btn-back" onClick={goBack}>
            <span aria-hidden="true">⬅</span>
            <Bi en="Back" te="వెనుకకు" />
          </button>
        )}
      </div>
    </header>
  )
}
