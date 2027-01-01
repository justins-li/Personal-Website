import { useCallback, useEffect, useRef, useState } from 'react'
import gsap from 'gsap'
import { STICKER_SETS, bottleStickers, type StickerDocument } from './data/stickers'
import { Scene } from './scene/Scene'
import { IPAD_OPEN, LAPTOP_OPEN, POSES, rig, type ItemId } from './scene/rig'
import { DocumentViewer } from './ui/DocumentViewer'
import { StickerPanel } from './ui/StickerPanel'

/**
 * Debug shortcuts: ?focus=ipad|laptop|bottle jumps straight to inspecting that
 * object, ?phase=open skips the power-on, ?select=<sticker id> opens that
 * sticker, ?all=0 turns "Display all" off, and any rig value can be pinned,
 * e.g. ?phase=open&ipadLid=1&azimuth=2.2.
 */
const params = new URLSearchParams(window.location.search)
const startFocus = (['ipad', 'laptop', 'bottle'] as const).find((id) => id === params.get('focus')) ?? null
const skipIntro = startFocus !== null || params.get('phase') === 'open'

function applyRigOverrides() {
  for (const key of Object.keys(rig) as (keyof typeof rig)[]) {
    const value = Number(params.get(key) ?? NaN)
    if (!Number.isNaN(value)) rig[key] = value
  }
}

/** Rig values for the overview and for inspecting each object. */
const OVERVIEW = { ipadLid: IPAD_OPEN, laptopLid: LAPTOP_OPEN, ipadPower: 1, laptopPower: 1, bottleLift: 0, sway: 0 }
const INSPECT: Record<ItemId, Partial<typeof rig>> = {
  ipad: { ipadLid: 0, ipadPower: 0, sway: 0.25 },
  laptop: { laptopLid: 0, laptopPower: 0, sway: 0.25 },
  bottle: { bottleLift: 1 },
}

/** Radians of bottle spin per pixel of scroll (or of touch swipe). */
const SCROLL_SPIN = 0.0045
const SWIPE_SPIN = 0.012

/** The spin that turns a bottle sticker to face the camera, nearest to the current spin. */
function spinFacing(id: string): number | null {
  const sticker = bottleStickers.find((s) => s.id === id)
  if (!sticker) return null
  const want = -(sticker.angle * Math.PI) / 180
  const turns = Math.round((rig.bottleSpin - want) / (Math.PI * 2))
  return want + turns * Math.PI * 2
}

export default function App() {
  const [focus, setFocus] = useState<ItemId | null>(null)
  const [busy, setBusy] = useState(true)
  const [selected, setSelected] = useState<string | null>(params.get('select'))
  const [displayAll, setDisplayAll] = useState(params.get('all') !== '0')
  const [openDoc, setOpenDoc] = useState<StickerDocument | null>(null)
  const timeline = useRef<gsap.core.Timeline | null>(null)
  const spinTarget = useRef(rig.bottleSpin)

  const play = useCallback((build: (tl: gsap.core.Timeline) => void) => {
    timeline.current?.kill()
    const tl = gsap.timeline()
    build(tl)
    timeline.current = tl
  }, [])

  const spinTo = useCallback((angle: number, duration: number) => {
    spinTarget.current = angle
    gsap.to(rig, { bottleSpin: angle, duration, ease: 'power2.out', overwrite: 'auto' })
  }, [])

  // Opening scene: the camera drifts in and both screens power on.
  useEffect(() => {
    if (skipIntro) {
      Object.assign(rig, OVERVIEW, POSES.overview)
      if (startFocus) Object.assign(rig, INSPECT[startFocus], POSES[startFocus])
      const facing = selected && startFocus === 'bottle' ? spinFacing(selected) : null
      if (facing !== null) rig.bottleSpin = facing
      applyRigOverrides()
      setFocus(startFocus)
      setBusy(false)
      return
    }
    Object.assign(rig, OVERVIEW, POSES.intro, { ipadPower: 0, laptopPower: 0 })
    play((tl) => {
      tl.to(rig, { ...POSES.overview, duration: 3.4, ease: 'power2.out' }, 0)
        .to(rig, { ipadPower: 1, duration: 2.4, ease: 'power1.inOut' }, 0.9)
        .to(rig, { laptopPower: 1, duration: 2.4, ease: 'power1.inOut' }, 1.3)
        .call(() => setBusy(false), [], 2.6)
    })
    return () => {
      timeline.current?.kill()
    }
    // Runs once: `selected` is only read for the debug shortcut.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [play])

  /** Close or lift the object and move the camera in to its stickers. */
  const inspect = useCallback(
    (id: ItemId) => {
      setFocus(id)
      setSelected(null)
      setBusy(true)
      play((tl) => {
        if (id === 'bottle') {
          tl.to(rig, { bottleLift: 1, duration: 1.5, ease: 'power2.inOut' }, 0).to(
            rig,
            { ...POSES.bottle, duration: 1.9, ease: 'power2.inOut' },
            0,
          )
        } else {
          const lid = id === 'ipad' ? 'ipadLid' : 'laptopLid'
          const power = id === 'ipad' ? 'ipadPower' : 'laptopPower'
          tl.to(rig, { [power]: 0, duration: 0.45, ease: 'power1.out' }, 0)
            .to(rig, { [lid]: 0, duration: 1.5, ease: 'power2.inOut' }, 0.3)
            .to(rig, { ...POSES[id], sway: 0.25, duration: 2.5, ease: 'power2.inOut' }, 0.2)
        }
        tl.call(() => setBusy(false))
      })
    },
    [play],
  )

  /** Put the object back and return to the overview. */
  const back = useCallback(() => {
    if (!focus) return
    setBusy(true)
    setSelected(null)
    play((tl) => {
      if (focus === 'bottle') {
        tl.to(rig, { ...POSES.overview, duration: 1.9, ease: 'power2.inOut' }, 0).to(
          rig,
          { bottleLift: 0, duration: 1.5, ease: 'power2.inOut' },
          0.2,
        )
      } else {
        const lid = focus === 'ipad' ? 'ipadLid' : 'laptopLid'
        const power = focus === 'ipad' ? 'ipadPower' : 'laptopPower'
        tl.to(rig, { ...POSES.overview, sway: 0, duration: 2.3, ease: 'power2.inOut' }, 0)
          .to(rig, { [lid]: OVERVIEW[lid], duration: 1.5, ease: 'power2.inOut' }, 0.5)
          .to(rig, { [power]: 1, duration: 1.6, ease: 'power1.inOut' }, 1.7)
      }
      tl.call(() => {
        setFocus(null)
        setBusy(false)
      })
    })
  }, [focus, play])

  /** Open a sticker's description; on the bottle, turn it to face the camera. */
  const select = useCallback(
    (id: string | null) => {
      setSelected(id)
      const facing = id ? spinFacing(id) : null
      if (facing !== null) spinTo(facing, 0.9)
    },
    [spinTo],
  )

  const settled = focus !== null && !busy

  // While the bottle is up, scrolling (or swiping on touch screens) spins it.
  useEffect(() => {
    if (focus !== 'bottle' || busy || openDoc) return
    spinTarget.current = rig.bottleSpin
    const inPanel = (e: Event) => e.target instanceof Element && e.target.closest('.panel') !== null
    const onWheel = (e: WheelEvent) => {
      if (inPanel(e)) return
      spinTo(spinTarget.current + e.deltaY * SCROLL_SPIN, 0.6)
    }
    let lastX: number | null = null
    const onTouchMove = (e: TouchEvent) => {
      if (inPanel(e)) return
      const x = e.touches[0].clientX
      if (lastX !== null) spinTo(spinTarget.current + (x - lastX) * SWIPE_SPIN, 0.4)
      lastX = x
    }
    const onTouchEnd = () => {
      lastX = null
    }
    window.addEventListener('wheel', onWheel, { passive: true })
    window.addEventListener('touchmove', onTouchMove, { passive: true })
    window.addEventListener('touchend', onTouchEnd)
    return () => {
      window.removeEventListener('wheel', onWheel)
      window.removeEventListener('touchmove', onTouchMove)
      window.removeEventListener('touchend', onTouchEnd)
    }
  }, [focus, busy, openDoc, spinTo])

  return (
    <main className="stage">
      <Scene
        focus={focus}
        busy={busy}
        onFocus={inspect}
        selected={selected}
        dimOthers={!displayAll && selected !== null}
        onSelect={(id) => select(selected === id ? null : id)}
      />
      {settled && (
        <StickerPanel
          label={STICKER_SETS[focus].label}
          stickers={STICKER_SETS[focus].stickers}
          selected={selected}
          displayAll={displayAll}
          onSelect={select}
          onDisplayAll={setDisplayAll}
          onOpenDocument={setOpenDoc}
        />
      )}
      {settled && focus === 'bottle' && <p className="scroll-cue">Scroll</p>}
      <div className="hud">
        {settled && (
          <button type="button" className="hud__button" onClick={back}>
            Back
          </button>
        )}
      </div>
      {openDoc && <DocumentViewer doc={openDoc} onClose={() => setOpenDoc(null)} />}
    </main>
  )
}
