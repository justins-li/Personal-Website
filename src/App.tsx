import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import gsap from 'gsap'
import { ENTRIES, FOCUS_IDS, SPOTS, entryById, type FocusId } from './data/spots'
import type { StickerDocument } from './data/stickers'
import { Scene } from './scene/Scene'
import { LAPTOP_OPEN, POSES, rig } from './scene/rig'
import { DocumentViewer } from './ui/DocumentViewer'
import { Letter } from './ui/Letter'
import { Loader } from './ui/Loader'
import { StartGate } from './ui/StartGate'
import { StickyNote } from './ui/StickyNote'
import { Tracker } from './ui/Tracker'

/**
 * Debug shortcuts: ?focus=<spot id> (laptop, classes, pennant, medal, bottle,
 * frisbee, violin, plaque, goggles) jumps straight to inspecting it,
 * ?phase=open skips the START page and the opening, ?select=<entry id> opens that
 * entry's note, ?found=all marks everything as found, ?letter=<0 to 1> opens the
 * letter held at that point of its animation, and any rig value can be pinned, e.g.
 * ?phase=open&laptopLid=1&azimuth=0.4.
 */
const params = new URLSearchParams(window.location.search)
const startFocus = FOCUS_IDS.find((id) => id === params.get('focus')) ?? null
const skipIntro = startFocus !== null || params.get('phase') === 'open'
const letterAt = params.has('letter') ? Number(params.get('letter')) : undefined

function applyRigOverrides() {
  for (const key of Object.keys(rig) as (keyof typeof rig)[]) {
    const value = Number(params.get(key) ?? NaN)
    if (!Number.isNaN(value)) rig[key] = value
  }
}

/** Rig values on the overview, and what inspecting the laptop changes. */
const OVERVIEW = { laptopLid: LAPTOP_OPEN, laptopPower: 1, sway: 0, booksOpen: 0, fog: 0, fogHold: 0 }
/** The START page: the room far back in fog, held tight around the laptop, which is already on. */
const START_PAGE = { ...OVERVIEW, ...POSES.intro, fog: 1, fogHold: 1 }
/** How long the opening takes: the camera closes in and the fog lifts over the same seconds. */
const OPENING_S = 4.6
const LAPTOP_SHUT = { laptopLid: 0, laptopPower: 0 }
/** How much the camera follows the pointer while something is inspected. */
const SWAY = { laptop: 0.25, other: 0.12 }

/** A spot with a single entry opens its note straight away. */
const onlyEntry = (id: FocusId) => (SPOTS[id].entries.length === 1 ? SPOTS[id].entries[0].id : null)

/** Every entry's id. The count starts from nothing on each load (nothing is remembered between visits). */
const ALL_FOUND = ENTRIES.map((e) => e.id)

export default function App() {
  const [ready, setReady] = useState(false)
  const [focus, setFocus] = useState<FocusId | null>(null)
  const [busy, setBusy] = useState(true)
  const [selected, setSelected] = useState<string | null>(params.get('select') ?? (startFocus && onlyEntry(startFocus)))
  const [found, setFound] = useState<string[]>(() => (params.get('found') === 'all' ? ALL_FOUND : []))
  const [visited, setVisited] = useState<FocusId[]>(() => (startFocus ? [startFocus] : []))
  /** False while the START page is up. */
  const [started, setStarted] = useState(skipIntro)
  /** The letter, when open, and where on the screen its envelope flew out from. */
  const [letter, setLetter] = useState<{ from: DOMRect | null } | null>(letterAt === undefined ? null : { from: null })
  const [letterRead, setLetterRead] = useState(false)
  const [openDoc, setOpenDoc] = useState<StickerDocument | null>(null)
  const timeline = useRef<gsap.core.Timeline | null>(null)

  const play = useCallback((build: (tl: gsap.core.Timeline) => void) => {
    timeline.current?.kill()
    const tl = gsap.timeline()
    build(tl)
    timeline.current = tl
  }, [])

  // Once the room has loaded it waits on the START page. START plays the opening: from that wide view
  // in fog, the camera closes in on the opening frame while the fog lifts outward from the laptop.
  useEffect(() => {
    if (!ready || !started) {
      Object.assign(rig, START_PAGE)
      return
    }
    if (skipIntro) {
      Object.assign(rig, OVERVIEW, POSES.overview)
      if (startFocus) Object.assign(rig, POSES[startFocus], startFocus === 'laptop' ? LAPTOP_SHUT : null, startFocus === 'classes' ? { booksOpen: 1 } : null)
      applyRigOverrides()
      setFocus(startFocus)
      setBusy(false)
      return
    }
    play((tl) => {
      // One tween moves the camera and lifts the fog, so they keep pace and end together.
      tl.to(rig, { ...POSES.overview, fog: 0, duration: OPENING_S, ease: 'power2.inOut' }, 0)
        // The fog first loosens from its tight hold on the laptop.
        .to(rig, { fogHold: 0, duration: 1.6, ease: 'power1.inOut' }, 0)
        .call(() => setBusy(false), [], OPENING_S - 0.4)
    })
    return () => {
      timeline.current?.kill()
    }
  }, [ready, started, play])

  /**
   * Move in on a thing, from the overview or straight from another thing, and open one of its
   * entries if given. The laptop also folds its lid down to show its stickers.
   */
  const inspect = useCallback(
    (id: FocusId, entry?: string) => {
      if (focus === id) {
        if (entry) setSelected(entry)
        return
      }
      const from = focus
      setFocus(id)
      setSelected(null)
      setBusy(true)
      setVisited((seen) => (seen.includes(id) ? seen : [...seen, id]))
      play((tl) => {
        // Coming from another thing: that one goes back to how it stands on the overview.
        if (from === 'laptop') {
          tl.to(rig, { laptopLid: LAPTOP_OPEN, duration: 1.5, ease: 'power2.inOut' }, 0.3).to(rig, { laptopPower: 1, duration: 1.2, ease: 'power1.inOut' }, 1.3)
        }
        if (from === 'classes') tl.to(rig, { booksOpen: 0, duration: 1.2, ease: 'power2.inOut' }, 0)
        if (id === 'laptop') {
          tl.to(rig, { laptopPower: 0, duration: 0.45, ease: 'power1.out' }, 0)
            .to(rig, { laptopLid: 0, duration: 1.5, ease: 'power2.inOut' }, 0.3)
            .to(rig, { ...POSES.laptop, sway: SWAY.laptop, duration: 2.5, ease: 'power2.inOut' }, 0.2)
        } else {
          tl.to(rig, { ...POSES[id], sway: SWAY.other, duration: 1.7, ease: 'power2.inOut' }, 0)
          // The row of books parts once the camera is most of the way there.
          if (id === 'classes') tl.to(rig, { booksOpen: 1, duration: 1.5, ease: 'power2.inOut' }, 0.9)
        }
        // The note is slapped on as the camera arrives.
        tl.call(() => {
          setBusy(false)
          setSelected(entry ?? onlyEntry(id))
        })
      })
    },
    [focus, play],
  )

  /** Return to the overview. */
  const back = useCallback(() => {
    if (!focus) return
    setBusy(true)
    setSelected(null)
    play((tl) => {
      if (focus === 'laptop') {
        tl.to(rig, { ...POSES.overview, sway: 0, duration: 2.3, ease: 'power2.inOut' }, 0)
          .to(rig, { laptopLid: LAPTOP_OPEN, duration: 1.5, ease: 'power2.inOut' }, 0.5)
          .to(rig, { laptopPower: 1, duration: 1.6, ease: 'power1.inOut' }, 1.7)
      } else {
        tl.to(rig, { ...POSES.overview, sway: 0, duration: 1.7, ease: 'power2.inOut' }, 0)
        if (focus === 'classes') tl.to(rig, { booksOpen: 0, duration: 1.2, ease: 'power2.inOut' }, 0)
      }
      tl.call(() => {
        setFocus(null)
        setBusy(false)
      })
    })
  }, [focus, play])

  const settled = focus !== null && !busy
  const note = settled ? entryById(selected) : null

  // Opening a note counts the entry as found (once per opening, so "deselect all" is not undone by a note that is up).
  const noteId = note?.id
  useEffect(() => {
    if (noteId) setFound((ids) => (ids.includes(noteId) ? ids : [...ids, noteId]))
  }, [noteId])

  /** BACK on a note peels it off. Where the note was the only one, that also leaves the spot. */
  const closeNote = useCallback(() => {
    if (focus && onlyEntry(focus)) back()
    else setSelected(null)
  }, [focus, back])

  // Escape leaves a spot when no note or document is up (those handle Escape themselves).
  useEffect(() => {
    if (!settled || note || openDoc || letter) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') back()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [settled, note, openDoc, letter, back])

  const foundSet = useMemo(() => new Set(found), [found])
  const visitedSet = useMemo(() => new Set(visited), [visited])

  /** The tracker's button: "complete all" counts everything as found; pressed again ("deselect all") the count starts over. */
  const toggleAll = useCallback(() => {
    const all = found.length >= ALL_FOUND.length
    setFound(all ? [] : ALL_FOUND)
    if (all) {
      // Whatever is being looked at right now still counts as opened.
      setVisited(focus ? [focus] : [])
      setLetterRead(false)
    }
  }, [found, focus])

  const openLetter = useCallback((from: DOMRect) => {
    setLetter({ from })
    setLetterRead(true)
  }, [])

  return (
    <main className="stage">
      <Scene
        focus={focus}
        busy={busy}
        onFocus={inspect}
        selected={selected}
        dimOthers={note !== null}
        onSelect={(id) => setSelected(selected === id ? null : id)}
      />
      <div className="vignette" aria-hidden="true" />
      {ready && started && (
        <Tracker
          found={foundSet}
          visited={visitedSet}
          total={ENTRIES.length}
          focus={focus}
          selected={selected}
          enabled={!busy}
          onGo={inspect}
          onToggleAll={toggleAll}
          onLetter={openLetter}
          letterRead={letterRead}
          late={!skipIntro}
        />
      )}
      {note && <StickyNote key={note.id} note={note} onBack={closeNote} onOpenDocument={setOpenDoc} paused={openDoc !== null} />}
      {letter && <Letter from={letter.from} onClose={() => setLetter(null)} holdAt={letterAt} />}
      <div className="hud">
        {/* Where a spot has several entries, this leaves the spot; a note has its own BACK. */}
        {settled && !note && (
          <button type="button" className="hud__button" onClick={back}>
            Back
          </button>
        )}
      </div>
      {openDoc && <DocumentViewer doc={openDoc} onClose={() => setOpenDoc(null)} />}
      {ready && !skipIntro && <StartGate onStart={() => setStarted(true)} />}
      <Loader onReady={() => setReady(true)} />
    </main>
  )
}
