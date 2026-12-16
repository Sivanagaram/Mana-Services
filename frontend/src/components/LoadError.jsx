/**
 * Shown when a page could not load its data (server off, no internet…).
 * Gives one big, obvious "Try again" button that reloads the page.
 */
export default function LoadError({ message }) {
  return (
    <div className="error-box load-error" role="alert">
      <p className="load-error-msg">
        {message || 'Something went wrong. Please try again / ఏదో పొరపాటు జరిగింది. మళ్ళీ ప్రయత్నించండి'}
      </p>
      <p className="load-error-hint">
        Check your internet and try again / ఇంటర్నెట్ చూసి మళ్ళీ ప్రయత్నించండి
      </p>
      <button type="button" className="btn btn-primary load-error-btn" onClick={() => window.location.reload()}>
        <span aria-hidden="true">🔄</span>
        <span className="bi">
          <span className="bi-en">Try again</span>
          <span className="bi-te">మళ్ళీ ప్రయత్నించండి</span>
        </span>
      </button>
    </div>
  )
}
