import { useEffect, useState } from 'react'
import { useProgress } from '@react-three/drei'

/** Shortest time the loading screen stays up, so it never just flashes. */
const MIN_MS = 700
/** If nothing reports loading at all, stop waiting after this long. */
const GIVE_UP_MS = 2500

/**
 * Full-screen loading screen shown until the room's models and textures are
 * in. Calls onReady once, then fades away.
 */
export function Loader({ onReady }: { onReady: () => void }) {
  const { active, progress, total } = useProgress()
  const [minPassed, setMinPassed] = useState(false)
  const [gaveUp, setGaveUp] = useState(false)
  const [gone, setGone] = useState(false)

  useEffect(() => {
    const a = window.setTimeout(() => setMinPassed(true), MIN_MS)
    const b = window.setTimeout(() => setGaveUp(true), GIVE_UP_MS)
    return () => {
      window.clearTimeout(a)
      window.clearTimeout(b)
    }
  }, [])

  const loaded = (total > 0 && !active && progress >= 100) || (total === 0 && gaveUp)
  const ready = loaded && minPassed

  useEffect(() => {
    if (!ready) return
    onReady()
    const t = window.setTimeout(() => setGone(true), 700)
    return () => window.clearTimeout(t)
    // onReady is called once, when loading finishes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready])

  if (gone) return null
  const shown = total > 0 ? Math.round(progress) : 0
  return (
    <div className={`loader ${ready ? 'is-done' : ''}`} role="status" aria-live="polite">
      <p className="loader__title">Justin Li</p>
      <div className="loader__bar">
        <span style={{ transform: `scaleX(${Math.max(0.04, shown / 100)})` }} />
      </div>
      <p className="loader__text">Setting up the room… {shown}%</p>
    </div>
  )
}
