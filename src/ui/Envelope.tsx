/** A sealed envelope, drawn small: the tracker's button for the letter. */
export function Envelope() {
  return (
    <svg className="envelope" viewBox="0 0 120 82" aria-hidden="true">
      <rect x="2" y="2" width="116" height="78" rx="5" fill="#f7eeda" stroke="#c9b58b" strokeWidth="2" />
      <path d="M3 79 L47 42 M117 79 L73 42" fill="none" stroke="#c9b58b" strokeWidth="2" strokeLinecap="round" />
      <path d="M3 4 L60 50 L117 4" fill="#efe3c8" stroke="#c9b58b" strokeWidth="2" strokeLinejoin="round" />
      <circle cx="60" cy="47" r="9.5" fill="#b3262b" />
      <circle cx="60" cy="47" r="5.5" fill="none" stroke="#d9605f" strokeWidth="1.5" />
    </svg>
  )
}

/** The mark that hops beside the envelope until the letter has been read. */
export function Exclamation() {
  return (
    <svg className="exclamation" viewBox="0 0 30 58" aria-hidden="true">
      <g fill="#e5362c" stroke="#fffaf0" strokeWidth="4" strokeLinejoin="round" paintOrder="stroke">
        <path d="M7 4 H23 L19 36 H11 Z" />
        <circle cx="15" cy="48" r="6" />
      </g>
    </svg>
  )
}
