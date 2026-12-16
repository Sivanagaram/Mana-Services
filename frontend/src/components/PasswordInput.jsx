import { useState } from 'react'

/**
 * Password box with a big Show / Hide button, so people can check what they typed.
 * Accepts the same props as a normal <input> (id, value, onChange, autoComplete, required…).
 */
export default function PasswordInput(props) {
  const [visible, setVisible] = useState(false)

  return (
    <div className="pw-wrap">
      <input
        {...props}
        className="input pw-input"
        type={visible ? 'text' : 'password'}
        autoCapitalize="none"
        autoCorrect="off"
        spellCheck={false}
      />
      <button
        type="button"
        className="btn btn-outline pw-toggle"
        onClick={() => setVisible((v) => !v)}
        aria-pressed={visible}
        aria-controls={props.id}
        aria-label={visible ? 'Hide password' : 'Show password'}
      >
        <span aria-hidden="true">{visible ? '🙈' : '👁️'}</span>
        <span className="pw-toggle-text">
          <span>{visible ? 'Hide' : 'Show'}</span>
          <span className="pw-toggle-te">{visible ? 'దాచు' : 'చూపించు'}</span>
        </span>
      </button>
    </div>
  )
}
