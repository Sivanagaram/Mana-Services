import { Link } from 'react-router-dom'

export default function Footer() {
  return (
    <footer className="app-footer">
      <div className="container">
        <p className="footer-name">Mana Services / మన సేవలు</p>
        <nav className="footer-links" aria-label="Footer / ఫుటర్">
          <Link to="/">Home / హోమ్</Link>
          <span aria-hidden="true">·</span>
          <Link to="/services">All Services / అన్ని సేవలు</Link>
          <span aria-hidden="true">·</span>
          <Link to="/register">Register / నమోదు</Link>
          <span aria-hidden="true">·</span>
          <Link to="/admin">Admin / అడ్మిన్</Link>
        </nav>
        <p className="footer-note">
          Call workers directly. No payment in app. / పనివారికి నేరుగా కాల్ చేయండి. యాప్‌లో చెల్లింపు లేదు.
        </p>
      </div>
    </footer>
  )
}
