import { useCallback, useEffect, useLayoutEffect, useRef } from 'react'
import gsap from 'gsap'
import { LETTER } from '../data/letter'

interface Props {
  /** Where the tracker's envelope is on the screen: the big one flies out from there. */
  from: DOMRect | null
  onClose: () => void
  /** Debug (?letter=<0 to 1>): hold the opening at this fraction instead of playing it. */
  holdAt?: number
}

/**
 * The letter. An envelope flies from the tracker to the middle of the screen, its flap
 * opens, the page slides out and unfolds into the letter itself. BACK, Escape or a click
 * outside puts it away.
 */
export function Letter({ from, onClose, holdAt }: Props) {
  const root = useRef<HTMLDivElement>(null)
  const envelope = useRef<HTMLDivElement>(null)
  const closing = useRef(false)

  useLayoutEffect(() => {
    const env = envelope.current
    if (!root.current || !env) return
    const ctx = gsap.context(() => {
      const box = env.getBoundingClientRect()
      // Start on top of the small envelope, at its size.
      const start = from
        ? { x: from.left + from.width / 2 - (box.left + box.width / 2), y: from.top + from.height / 2 - (box.top + box.height / 2), scale: from.width / box.width }
        : { x: 0, y: 40, scale: 0.4 }
      const tl = gsap.timeline()
      tl.fromTo('.letter__shade', { opacity: 0 }, { opacity: 1, duration: 0.5, ease: 'power1.out' }, 0)
        .fromTo(env, { ...start, rotation: -8 }, { x: 0, y: 0, scale: 1, rotation: 0, duration: 0.8, ease: 'power3.inOut' }, 0)
        // The flap swings up and over; past upright it is behind the page.
        .to('.letter__flap', { rotationX: 180, transformPerspective: 1100, duration: 0.55, ease: 'power2.inOut' }, 0.85)
        .set('.letter__flap', { zIndex: 0 }, 1.12)
        // The seal is on the flap's face, which has turned away by then.
        .set('.letter__seal', { opacity: 0 }, 1.12)
        .to('.letter__page', { yPercent: -58, duration: 0.55, ease: 'power2.out' }, 1.3)
        // The envelope drops away as the page grows into the letter.
        .to(env, { y: '32vh', opacity: 0, duration: 0.5, ease: 'power2.in' }, 1.8)
        .fromTo('.letter__sheet', { opacity: 0, scale: 0.55, y: -30 }, { opacity: 1, scale: 1, y: 0, duration: 0.6, ease: 'power3.out' }, 1.9)
      const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
      if (holdAt !== undefined) tl.pause().progress(holdAt)
      else if (still) tl.progress(1)
    }, root)
    return () => ctx.revert()
  }, [from, holdAt])

  const close = useCallback(() => {
    if (closing.current) return
    closing.current = true
    gsap.to(root.current, { opacity: 0, duration: 0.25, ease: 'power1.in', onComplete: onClose })
  }, [onClose])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') close()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [close])

  return (
    <div className="letter" ref={root} role="dialog" aria-modal="true" aria-label="A letter from Justin">
      <div className="letter__shade" onClick={close} />
      <div className="letter__envelope" ref={envelope} aria-hidden="true">
        <div className="letter__inside" />
        <div className="letter__page" />
        <svg className="letter__pocket" viewBox="0 0 150 100" preserveAspectRatio="none">
          <path d="M0 3 L75 56 L150 3 V96 Q150 100 146 100 H4 Q0 100 0 96 Z" fill="#f7eeda" />
          <path d="M1 99 L59 45 M149 99 L91 45 M0 3 L75 56 L150 3" fill="none" stroke="#d3c19a" strokeWidth="0.8" />
        </svg>
        <div className="letter__flap">
          <div className="letter__flap-shape" />
          <span className="letter__seal" />
        </div>
      </div>
      <article className="letter__sheet">
        {LETTER.paragraphs.map((text) => (
          <p key={text}>{text}</p>
        ))}
        <p className="letter__sign">
          {LETTER.closing}
          <br />
          {LETTER.signature}
        </p>
        <button type="button" className="note__back" onClick={close}>
          Back
        </button>
      </article>
    </div>
  )
}
