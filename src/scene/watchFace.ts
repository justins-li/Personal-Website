import * as THREE from 'three'

/** Side of the square the face is painted on, in pixels. The round display fills it. */
const SIZE = 256
const DAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT']
const INK = '#f4f6f8'

/** Paints the face for a moment in time: the day and date, the time, and a ring that fills through the hour. */
function paint(ctx: CanvasRenderingContext2D, now: Date) {
  const mid = SIZE / 2
  ctx.fillStyle = '#04060a'
  ctx.fillRect(0, 0, SIZE, SIZE)
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'

  // Round the rim: a faint track, and over it an arc as long as the hour is old.
  ctx.lineWidth = 9
  ctx.lineCap = 'round'
  ctx.strokeStyle = '#1b2330'
  ctx.beginPath()
  ctx.arc(mid, mid, mid - 12, 0, Math.PI * 2)
  ctx.stroke()
  ctx.strokeStyle = '#ff7a3c'
  ctx.beginPath()
  ctx.arc(mid, mid, mid - 12, -Math.PI / 2, -Math.PI / 2 + (now.getMinutes() / 60) * Math.PI * 2 + 0.001)
  ctx.stroke()

  ctx.fillStyle = '#9fb0c4'
  ctx.font = '600 25px system-ui, "Segoe UI", Arial, sans-serif'
  ctx.fillText(`${DAYS[now.getDay()]} ${now.getDate()}`, mid, 74)

  const time = `${now.getHours() % 12 || 12}:${String(now.getMinutes()).padStart(2, '0')}`
  ctx.fillStyle = INK
  ctx.font = '700 84px system-ui, "Segoe UI", Arial, sans-serif'
  ctx.fillText(time, mid, mid + 8)

  // A row of dots under the time, as a step count would sit there.
  ctx.fillStyle = '#3fd08a'
  for (let i = -2; i <= 2; i++) {
    ctx.globalAlpha = i <= 0 ? 1 : 0.3
    ctx.beginPath()
    ctx.arc(mid + i * 17, 192, 4.5, 0, Math.PI * 2)
    ctx.fill()
  }
  ctx.globalAlpha = 1
}

let material: THREE.MeshBasicMaterial | null = null

/**
 * The material for the sports watch's display (the part of the baked room whose Blender
 * material is marked live = "watch"): the visitor's current time, painted on a small
 * canvas that is redrawn, and uploaded again, only when the minute changes.
 */
export function watchFace(): THREE.Material {
  if (material) return material
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = SIZE
  const ctx = canvas.getContext('2d')
  const texture = new THREE.CanvasTexture(canvas)
  texture.flipY = false // glTF UVs start at the top-left
  texture.colorSpace = THREE.SRGBColorSpace
  texture.anisotropy = 4
  let shown = -1
  const tick = () => {
    const now = new Date()
    const minute = now.getHours() * 60 + now.getMinutes()
    if (!ctx || minute === shown) return
    shown = minute
    paint(ctx, now)
    texture.needsUpdate = true
  }
  tick()
  window.setInterval(tick, 1000)
  material = new THREE.MeshBasicMaterial({ map: texture, toneMapped: false })
  return material
}
