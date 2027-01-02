/**
 * Mutable animation state. GSAP timelines write to it and the scene reads it
 * every frame, so animating never causes React re-renders.
 */
import type { FocusId } from '../data/spots'
import { focusBox, type SpotBox } from './spots'

/**
 * Where the laptop stands on the desk (centre of its footprint; the desk top
 * is y = 0) and how far it is turned about the vertical axis. It matches the
 * stand-in slab in blender/build.py, which bakes its contact shadow.
 */
export const LAPTOP_AT = { x: 0.3, z: 0.3, rot: (5 * Math.PI) / 180 }

export interface CameraPose {
  /** Angle around the vertical axis; 0 = in front of the wall. */
  azimuth: number
  /** Angle down from straight above; 0 = bird's-eye. */
  polar: number
  radius: number
  tx: number
  ty: number
  tz: number
  /** Half-width of what must stay in frame; the camera backs off on narrow screens. */
  fit: number
  /** How far the target slides right on portrait screens, to keep the subject in frame without backing off. */
  shift: number
}

const deg = (d: number) => (d * Math.PI) / 180

/** Angle between keyboard and screen when standing open. */
export const LAPTOP_OPEN = deg(108)

/**
 * Head-on and close: the frame runs from the books (top left) and the violin
 * case (bottom left) to the frisbee (top right), with the desk's left half
 * below it. `fit` holds that width on screens narrower than 2:1, where the
 * camera backs off and shows more wall above.
 */
const OVERVIEW = { azimuth: 0, polar: 1.5, tx: -2.3, ty: 1.76, tz: 0, fit: 10.15, shift: 2.2 }

/**
 * A close look at something, head-on unless `polar` says otherwise. The subject sits a little left of
 * centre so the panel in the top-right corner does not cover it.
 */
function closeUp(box: SpotBox, radius: number, polar = 1.52): CameraPose {
  const [x, y, z] = box.centre
  const halfWidth = box.size[0] / 2 + 0.4
  return {
    azimuth: 0,
    polar,
    radius,
    tx: x + radius * 0.1,
    ty: y,
    tz: z,
    fit: halfWidth + radius * 0.1,
    shift: -radius * 0.1,
  }
}

export const POSES: Record<'intro' | 'overview' | FocusId, CameraPose> = {
  // Where the opening starts: the whole room, from more than twice as far back.
  intro: { ...OVERVIEW, radius: 38, fit: 21.8 },
  overview: { ...OVERVIEW, radius: 17.7 },
  // The laptop is seen from the front: the lid folds down and the camera rises
  // straight to a bird's-eye view without circling the desk. Its stickers are
  // turned to read the right way up from here (see Laptop.tsx).
  laptop: { azimuth: LAPTOP_AT.rot, polar: 0.1, radius: 6.3, tx: LAPTOP_AT.x + 0.5, ty: 0.1, tz: LAPTOP_AT.z, fit: 2.9, shift: -0.5 },
  // Room for the row to part and the three course books to turn face-out, left of the note.
  classes: { ...closeUp(focusBox('classes'), 13), tx: focusBox('classes').centre[0] + 2.6 },
  // The whole case, which the opening view cuts off, clear of the note.
  violin: { ...closeUp(focusBox('violin'), 15), tx: focusBox('violin').centre[0] + 3.6 },
  plaque: closeUp(focusBox('plaque'), 6.5),
  pennant: closeUp(focusBox('pennant'), 12.5),
  medal: closeUp(focusBox('medal'), 9.5),
  frisbee: closeUp(focusBox('frisbee'), 9),
  bottle: closeUp(focusBox('bottle'), 7),
  goggles: closeUp(focusBox('goggles'), 6),
}

export const rig = {
  /** 0 = closed flat, LAPTOP_OPEN = standing open. */
  laptopLid: LAPTOP_OPEN,
  /** Screen power, 0 = off, 1 = fully on. */
  laptopPower: 0,
  /** 0 = the books stand in their row, 1 = parted, with the course books turned face-out. */
  booksOpen: 0,
  /** How much the camera follows the pointer; 0 on the overview. */
  sway: 0,
  /** The opening fog (Fog.tsx): 1 = everything but the laptop is hidden, 0 = lifted. */
  fog: 1,
  /** 1 on the START page: the clear patch in the fog is drawn in tight, so only the laptop shows. 0 otherwise. */
  fogHold: 1,
  ...POSES.intro,
}
