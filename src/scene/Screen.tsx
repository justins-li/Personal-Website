import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'

const CW = 1536
const FONT = `-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, Helvetica, Arial, sans-serif`

const smooth = (x: number, a: number, b: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)))
  return t * t * (3 - 2 * t)
}

function makeTexture(ch: number, draw: (ctx: CanvasRenderingContext2D) => void): THREE.CanvasTexture {
  const canvas = document.createElement('canvas')
  canvas.width = CW
  canvas.height = ch
  draw(canvas.getContext('2d')!)
  const texture = new THREE.CanvasTexture(canvas)
  texture.colorSpace = THREE.SRGBColorSpace
  texture.anisotropy = 8
  return texture
}

interface Props {
  /** Size of the lit area. */
  width: number
  height: number
  /** Centre of the display along the lid, measured from the hinge. */
  z: number
  title: string
  tagline?: string
  /** Reads the current power level (0 = off, 1 = on) from the rig. */
  power: () => number
}

/**
 * A lit display on the underside of a lid. Both layers are drawn once;
 * powering on only fades materials, so no texture is re-uploaded mid-animation.
 */
export function Screen({ width, height, z, title, tagline, power }: Props) {
  const wallpaperMat = useRef<THREE.MeshBasicMaterial>(null)
  const textMat = useRef<THREE.MeshBasicMaterial>(null)
  const textMesh = useRef<THREE.Mesh>(null)

  const ch = Math.round((CW * height) / width)
  const wallpaper = useMemo(
    () =>
      makeTexture(ch, (ctx) => {
        ctx.fillStyle = '#000'
        ctx.fillRect(0, 0, CW, ch)
        ctx.beginPath()
        ctx.roundRect(0, 0, CW, ch, 30)
        ctx.clip()
        const g = ctx.createRadialGradient(CW * 0.5, ch * 0.4, 0, CW * 0.5, ch * 0.5, CW * 0.8)
        g.addColorStop(0, 'rgb(52, 78, 138)')
        g.addColorStop(0.55, 'rgb(20, 30, 58)')
        g.addColorStop(1, 'rgb(7, 10, 20)')
        ctx.fillStyle = g
        ctx.fillRect(0, 0, CW, ch)
      }),
    [ch],
  )
  const text = useMemo(
    () =>
      makeTexture(ch, (ctx) => {
        const mid = tagline ? 0.5 : 0.56
        ctx.textAlign = 'center'
        ctx.textBaseline = 'alphabetic'
        ctx.fillStyle = '#fff'
        ctx.font = `600 ${ch * 0.22}px ${FONT}`
        ctx.fillText(title, CW / 2, ch * mid)
        if (!tagline) return
        ctx.fillStyle = 'rgba(255, 255, 255, 0.5)'
        ctx.fillRect(CW / 2 - 80, ch * 0.585, 160, 4)
        ctx.fillStyle = 'rgba(214, 226, 255, 0.92)'
        ctx.font = `500 ${ch * 0.05}px ${FONT}`
        if ('letterSpacing' in ctx) ctx.letterSpacing = '12px'
        ctx.fillText(tagline, CW / 2, ch * 0.71)
      }),
    [ch, title, tagline],
  )

  useFrame(() => {
    const p = power()
    const ink = smooth(p, 0.4, 1)
    wallpaperMat.current?.color.setScalar(smooth(p, 0, 0.5))
    if (textMat.current) textMat.current.opacity = ink
    // The text settles upwards a little as it fades in.
    if (textMesh.current) textMesh.current.position.z = z - (1 - ink) * 0.035
  })

  return (
    <group>
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, -0.0016, z]}>
        <planeGeometry args={[width, height]} />
        <meshBasicMaterial ref={wallpaperMat} map={wallpaper} color="#000" toneMapped={false} />
      </mesh>
      <mesh ref={textMesh} rotation={[Math.PI / 2, 0, 0]} position={[0, -0.0024, z]}>
        <planeGeometry args={[width, height]} />
        <meshBasicMaterial ref={textMat} map={text} transparent opacity={0} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  )
}
