/**
 * Where the clickable things are. The positions come from the Blender bake
 * (baked.json, written by blender/bake.py), so moving something in Blender
 * moves its outline and its camera pose here too.
 */
import type { FocusId } from '../data/spots'
import baked from './baked.json'

type Vec3 = [number, number, number]

/** A clickable thing's bounding box: its centre and its size, in site units (1 = 10 cm). */
export interface SpotBox {
  centre: Vec3
  size: Vec3
}

/** Boxes by the spot name used in Blender. */
export const SPOT_BOXES = baked.spots as unknown as Record<string, SpotBox>

/**
 * Blender spot names that are not a focus of their own. The row of books is
 * the `classes` focus: the books either side part, and each course book
 * between them opens one entry.
 */
export const NODE_SPOTS: Record<string, { focus: FocusId; entry?: string }> = {
  book_stat110: { focus: 'classes', entry: 'stat110' },
  book_chinesebx: { focus: 'classes', entry: 'chinesebx' },
  book_multivar: { focus: 'classes', entry: 'multivar' },
  books_left: { focus: 'classes' },
  books_right: { focus: 'classes' },
}

/** The box around several spots together. */
function union(names: string[]): SpotBox {
  const boxes = names.map((n) => SPOT_BOXES[n]).filter(Boolean)
  if (boxes.length === 0) return { centre: [0, 0, 0], size: [1, 1, 1] }
  const lo = [0, 1, 2].map((i) => Math.min(...boxes.map((b) => b.centre[i] - b.size[i] / 2)))
  const hi = [0, 1, 2].map((i) => Math.max(...boxes.map((b) => b.centre[i] + b.size[i] / 2)))
  return {
    centre: lo.map((l, i) => (l + hi[i]) / 2) as Vec3,
    size: lo.map((l, i) => hi[i] - l) as Vec3,
  }
}

/** The box the camera frames for each focus that lives in the baked room. */
export function focusBox(id: Exclude<FocusId, 'laptop'>): SpotBox {
  const own = Object.keys(SPOT_BOXES).filter((name) => (NODE_SPOTS[name]?.focus ?? name) === id)
  return union(own)
}
