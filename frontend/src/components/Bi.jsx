// Bilingual label: English on top, Telugu on a smaller second line.
export default function Bi({ en, te, className = '' }) {
  return (
    <span className={`bi ${className}`.trim()}>
      <span className="bi-en">{en}</span>
      {te ? (
        <span className="bi-te" lang="te">
          {te}
        </span>
      ) : null}
    </span>
  )
}
