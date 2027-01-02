import { useEffect, useRef, useState } from 'react'

/** How long the box takes to fade once pressed, in ms (matches .start.is-leaving in styles.css). */
const FADE_MS = 320

/**
 * The first thing a visitor sees once the room has loaded: the fog held still around the
 * laptop, and a START box under it. Pressing the box starts the opening and removes it.
 */
export function StartGate({ onStart }: { onStart: () => void }) {
  const [state, setState] = useState<'waiting' | 'leaving' | 'gone'>('waiting')
  const start = useRef(() => {})
  start.current = () => {
    if (state !== 'waiting') return
    setState('leaving')
    onStart()
    window.setTimeout(() => setState('gone'), FADE_MS)
  }

  // Enter starts too.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Enter') start.current()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  if (state === 'gone') return null
  return (
    <div className={`start ${state === 'leaving' ? 'is-leaving' : ''}`}>
      <button type="button" className="start__box" onClick={() => start.current()}>
        Start
      </button>
    </div>
  )
}
