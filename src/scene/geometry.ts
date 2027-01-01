import * as THREE from 'three'

/** Physical sizes, 1 unit = 10 cm. */
export const DIM = {
  width: 2.486,
  depth: 1.795,
  tabletT: 0.07,
  panelT: 0.022,
  keyboardT: 0.045,
  keyH: 0.012,
  /** Depth of the fold-out stand strip at the hinge end of the case back. */
  flapD: 1.795 * 0.28,
  corner: 0.13,
  bezel: 0.09,
} as const

/** Height of the lid's pivot above the table. */
export const HINGE_Y = DIM.keyboardT + DIM.keyH + 0.004

function roundedRectPath(
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  rBottom: number,
  rTop: number,
): THREE.Shape {
  const s = new THREE.Shape()
  const rb = Math.max(rBottom, 0.0005)
  const rt = Math.max(rTop, 0.0005)
  s.moveTo(x0 + rb, y0)
  s.lineTo(x1 - rb, y0)
  s.absarc(x1 - rb, y0 + rb, rb, -Math.PI / 2, 0, false)
  s.lineTo(x1, y1 - rt)
  s.absarc(x1 - rt, y1 - rt, rt, 0, Math.PI / 2, false)
  s.lineTo(x0 + rt, y1)
  s.absarc(x0 + rt, y1 - rt, rt, Math.PI / 2, Math.PI, false)
  s.lineTo(x0, y0 + rb)
  s.absarc(x0 + rb, y0 + rb, rb, Math.PI, Math.PI * 1.5, false)
  return s
}

/**
 * A thin slab with rounded corners in plan view and softly bevelled edges.
 * Spans x in [-w/2, w/2], y in [0, h], z in [0, d].
 * rNear rounds the corners at z = 0, rFar those at z = d.
 */
export function slabGeometry(
  w: number,
  d: number,
  h: number,
  rNear: number,
  rFar: number = rNear,
): THREE.BufferGeometry {
  const b = Math.min(0.008, h * 0.3)
  // Shape y becomes -z after the rotation below, so "top" of the shape is z = 0.
  const shape = roundedRectPath(-w / 2 + b, -(d - b), w / 2 - b, -b, rFar - b, rNear - b)
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: h - 2 * b,
    bevelEnabled: true,
    bevelThickness: b,
    bevelSize: b,
    bevelSegments: 3,
    curveSegments: 16,
  })
  geo.rotateX(-Math.PI / 2)
  geo.translate(0, b, 0)
  return geo
}

/** Flat rounded rectangle centred on the origin in the XY plane. */
export function roundedRectGeometry(w: number, h: number, r: number): THREE.BufferGeometry {
  return new THREE.ShapeGeometry(roundedRectPath(-w / 2, -h / 2, w / 2, h / 2, r, r), 16)
}
