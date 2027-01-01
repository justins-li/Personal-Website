/**
 * Mutable animation state. GSAP timelines write to it and the scene reads it
 * every frame, so animating never causes React re-renders.
 */

/** The objects on the table that can be clicked to inspect their stickers. */
export type ItemId = 'ipad' | 'laptop' | 'bottle'

/**
 * Where each object stands on the table (centre of its footprint) and how far
 * it is turned about the vertical axis. Nothing is perfectly lined up.
 */
export const ITEMS: Record<ItemId, { x: number; z: number; rot: number }> = {
  laptop: { x: -2.05, z: -0.4, rot: 0.13 },
  ipad: { x: 1.55, z: 0.4, rot: -0.14 },
  bottle: { x: 3.6, z: -0.75, rot: 0 },
}

export interface CameraPose {
  /** Angle around the vertical axis; 0 = in front of the screens. */
  azimuth: number
  /** Angle down from straight above; 0 = bird's-eye. */
  polar: number
  radius: number
  tx: number
  ty: number
  tz: number
  /** Half-width of what must stay in frame; the camera backs off on narrow screens. */
  fit: number
}

const deg = (d: number) => (d * Math.PI) / 180

/** Angle between keyboard and screen when standing open. */
export const IPAD_OPEN = deg(118)
export const LAPTOP_OPEN = deg(108)
/** How far the bottle rises when it is picked up. */
export const BOTTLE_LIFT = 2.2

const OVERVIEW = { azimuth: 0, polar: 1.4, tx: 0, ty: 1.5, tz: 0, fit: 5.4 }

export const POSES: Record<'intro' | 'overview' | ItemId, CameraPose> = {
  // Head-on and low enough to see the horizon behind the table.
  intro: { ...OVERVIEW, radius: 21 },
  overview: { ...OVERVIEW, radius: 17 },
  // Flat objects are seen from behind the hinge, looking almost straight down,
  // so the stickers on their backs read the right way up.
  ipad: { azimuth: -Math.PI + ITEMS.ipad.rot, polar: 0.1, radius: 4.7, tx: ITEMS.ipad.x, ty: 0.1, tz: ITEMS.ipad.z, fit: 1.75 },
  laptop: { azimuth: -Math.PI + ITEMS.laptop.rot, polar: 0.1, radius: 6.3, tx: ITEMS.laptop.x, ty: 0.1, tz: ITEMS.laptop.z, fit: 2.4 },
  // The bottle is lifted to eye level instead.
  bottle: { azimuth: 0, polar: 1.4, radius: 6.2, tx: ITEMS.bottle.x, ty: BOTTLE_LIFT + 1.0, tz: ITEMS.bottle.z, fit: 1.3 },
}

export const rig = {
  /** 0 = closed flat, *_OPEN = standing open. */
  ipadLid: IPAD_OPEN,
  laptopLid: LAPTOP_OPEN,
  /** Screen power, 0 = off, 1 = fully on. */
  ipadPower: 0,
  laptopPower: 0,
  /** 0 = on the table, 1 = raised to the camera. */
  bottleLift: 0,
  /** Rotation about the bottle's own axis; scrolling changes this. */
  bottleSpin: 0.35,
  /** How much the camera follows the pointer; 0 on the overview. */
  sway: 0,
  ...POSES.intro,
}
