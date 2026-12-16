import { useEffect, useState } from 'react'
import { getVillages } from '../api.js'
import Bi from './Bi.jsx'

// Big select of villages. value "" = all villages.
export default function VillagePicker({ value = '', onChange, id = 'village-picker' }) {
  const [villages, setVillages] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    getVillages()
      .then((list) => alive && setVillages(Array.isArray(list) ? list : []))
      .catch((err) => alive && setError(err.message))
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
  }, [])

  // Keep a remembered village visible even if it isn't in the list (yet).
  const options =
    value && !villages.some((v) => v.toLowerCase() === value.toLowerCase())
      ? [value, ...villages]
      : villages

  return (
    <div className="form-field village-picker">
      <label htmlFor={id}>
        <span aria-hidden="true">📍 </span>
        <Bi en="Choose your village" te="మీ గ్రామం ఎంచుకోండి" />
      </label>
      <select
        id={id}
        className="input select"
        value={value}
        onChange={(e) => onChange && onChange(e.target.value)}
        disabled={loading && !value}
      >
        <option value="">
          {loading ? 'Loading… / లోడ్ అవుతోంది…' : 'All villages / అన్ని గ్రామాలు'}
        </option>
        {options.map((v) => (
          <option key={v} value={v}>
            {v}
          </option>
        ))}
      </select>
      {error && <div className="error-box">{error}</div>}
    </div>
  )
}
