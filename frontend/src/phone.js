// Phone number helpers shared by the call buttons, details page and admin page.

/** Last 10 digits of an Indian mobile number ("+91 90000 00001" -> "9000000001"). */
export function tenDigits(phone) {
  let digits = String(phone ?? '').replace(/[^0-9]/g, '')
  if (digits.length > 10 && digits.startsWith('91')) digits = digits.slice(-10)
  if (digits.length === 11 && digits.startsWith('0')) digits = digits.slice(1)
  return digits
}

/** Easy-to-read number: "98765 43210". */
export function formatPhone(phone) {
  const d = tenDigits(phone)
  return d.length === 10 ? `${d.slice(0, 5)} ${d.slice(5)}` : String(phone ?? '')
}
