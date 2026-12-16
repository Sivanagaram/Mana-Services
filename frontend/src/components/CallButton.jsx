import { useState } from 'react'
import Bi from './Bi.jsx'
import { formatPhone, tenDigits } from '../phone.js'

// Opens the phone dialer.
export default function CallButton({ phone, big = false, className = '' }) {
  const classes = ['btn', 'btn-call', big ? 'btn-big' : '', className].filter(Boolean).join(' ')
  return (
    <a
      href={`tel:+91${tenDigits(phone)}`}
      className={classes}
      aria-label={`Call Now / కాల్ చేయండి ${formatPhone(phone)}`}
      onClick={(e) => e.stopPropagation()}
    >
      <span className="btn-icon" aria-hidden="true">
        📞
      </span>
      <Bi en="Call Now" te="కాల్ చేయండి" />
    </a>
  )
}

// Opens WhatsApp chat with the worker (free, no account needed in this app).
export function WhatsAppButton({ phone, workerName = '' }) {
  const text = `Hello ${workerName}, I found you on Mana Services. / నమస్కారం, మన సేవలు యాప్‌లో మీ నంబర్ చూశాను.`
  const href = `https://wa.me/91${tenDigits(phone)}?text=${encodeURIComponent(text)}`
  return (
    <a href={href} className="btn btn-whatsapp btn-big" target="_blank" rel="noopener noreferrer">
      <span className="btn-icon" aria-hidden="true">
        💬
      </span>
      <Bi en="WhatsApp" te="వాట్సాప్" />
    </a>
  )
}

// Share this worker with family/friends (phone share sheet, or WhatsApp as a fallback).
export function ShareButton({ worker }) {
  const [copied, setCopied] = useState(false)
  const url = window.location.href
  const text = `${worker.name} – ${worker.category_name_en} / ${worker.category_name_te}, ${worker.village}. 📞 ${formatPhone(worker.phone)}`

  async function share() {
    if (navigator.share) {
      try {
        await navigator.share({ title: 'Mana Services / మన సేవలు', text, url })
        return
      } catch (err) {
        if (err && err.name === 'AbortError') return // user closed the share sheet
      }
    }
    try {
      await navigator.clipboard.writeText(`${text}\n${url}`)
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch {
      window.open(`https://wa.me/?text=${encodeURIComponent(`${text}\n${url}`)}`, '_blank', 'noopener')
    }
  }

  return (
    <button type="button" className="btn btn-outline btn-big" onClick={share}>
      <span className="btn-icon" aria-hidden="true">
        {copied ? '✅' : '📤'}
      </span>
      {copied ? <Bi en="Copied" te="కాపీ అయింది" /> : <Bi en="Share" te="షేర్ చేయండి" />}
    </button>
  )
}
