import { useLayoutEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'

/** One key: its legend and its width relative to a letter key. */
type Key = [label: string, width?: number]

export interface KeyRow {
  keys: Key[]
  depth: number
}

const letters = (s: string): Key[] => s.split('').map((c) => [c])

const MIDDLE_ROWS = (del: string, ret: string): KeyRow[] => [
  { keys: [...letters('`1234567890-='), [del, 1.5]], depth: 1 },
  { keys: [['tab', 1.5], ...letters('QWERTYUIOP[]\\')], depth: 1 },
  { keys: [['caps', 1.8], ...letters("ASDFGHJKL;'"), [ret, 1.8]], depth: 1 },
  { keys: [['shift', 2.3], ...letters('ZXCVBNM,./'), ['shift', 2.3]], depth: 1 },
]

/** Row depths are relative to a letter key; KeyDeck scales them. */
export const IPAD_ROWS: KeyRow[] = [
  { keys: [['esc'], ...letters('☼☀▤⌕◉☾«▶»◁◂▸'), ['lock']], depth: 0.62 },
  ...MIDDLE_ROWS('delete', 'return'),
  { keys: [['fn'], ['ctrl'], ['opt'], ['cmd', 1.3], ['', 5.2], ['cmd', 1.3], ['opt'], ['◀'], ['▲▼'], ['▶']], depth: 1 },
]

export const LAPTOP_ROWS: KeyRow[] = [
  { keys: [['esc'], ...Array.from({ length: 12 }, (_, i): Key => [`F${i + 1}`]), ['del']], depth: 0.62 },
  ...MIDDLE_ROWS('backspace', 'enter'),
  { keys: [['ctrl'], ['fn'], ['win'], ['alt'], ['', 5], ['alt'], ['ctrl'], ['◀'], ['▲▼'], ['▶']], depth: 1 },
]

interface Props {
  rows: KeyRow[]
  /** Total width of the key block, centred on x = 0. */
  width: number
  /** z of the edge nearest the hinge. */
  z0: number
  /** Height of the surface the keys sit on. */
  y: number
  /** Depth of a letter key. */
  keyDepth: number
  keyHeight: number
  gap?: number
  keyColor: string
  legendColor: string
}

const LEGEND_FONT = `"Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif`

/**
 * A full keyboard: all keys in one instanced mesh, all legends on one
 * transparent texture laid over the key tops. Two draw calls in total.
 */
export function KeyDeck({ rows, width, z0, y, keyDepth, keyHeight, gap = 0.022, keyColor, legendColor }: Props) {
  const { keys, depth } = useMemo(() => {
    const keys: { x: number; z: number; w: number; d: number; label: string }[] = []
    let z = 0
    for (const row of rows) {
      const d = row.depth * keyDepth
      const sum = row.keys.reduce((a, k) => a + (k[1] ?? 1), 0)
      const unit = (width - gap * (row.keys.length - 1)) / sum
      let x = -width / 2
      for (const [label, rel = 1] of row.keys) {
        const w = rel * unit
        keys.push({ x: x + w / 2, z: z + d / 2, w, d, label })
        x += w + gap
      }
      z += d + gap
    }
    return { keys, depth: z - gap }
  }, [rows, width, keyDepth, gap])

  const mesh = useRef<THREE.InstancedMesh>(null)
  useLayoutEffect(() => {
    if (!mesh.current) return
    const m = new THREE.Matrix4()
    keys.forEach((k, i) => {
      m.makeScale(k.w, keyHeight, k.d).setPosition(k.x, y + keyHeight / 2, z0 + k.z)
      mesh.current!.setMatrixAt(i, m)
    })
    mesh.current.instanceMatrix.needsUpdate = true
    mesh.current.computeBoundingSphere()
  }, [keys, keyHeight, y, z0])

  const legends = useMemo(() => {
    const ppu = Math.min(900, 2048 / width)
    const canvas = document.createElement('canvas')
    canvas.width = Math.round(width * ppu)
    canvas.height = Math.round(depth * ppu)
    const ctx = canvas.getContext('2d')!
    ctx.fillStyle = legendColor
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    for (const k of keys) {
      if (!k.label) continue
      const single = k.label.length === 1
      const size = (single ? 0.42 : 0.22) * Math.min(k.d, keyDepth) * ppu
      ctx.font = `${single ? 500 : 600} ${size}px ${LEGEND_FONT}`
      ctx.fillText(k.label, (k.x + width / 2) * ppu, k.z * ppu + size * 0.06)
    }
    const texture = new THREE.CanvasTexture(canvas)
    texture.colorSpace = THREE.SRGBColorSpace
    texture.anisotropy = 8
    return texture
  }, [keys, width, depth, keyDepth, legendColor])

  return (
    <group>
      <instancedMesh ref={mesh} args={[undefined, undefined, keys.length]} castShadow receiveShadow>
        <boxGeometry />
        <meshStandardMaterial color={keyColor} roughness={0.6} />
      </instancedMesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, y + keyHeight + 0.0008, z0 + depth / 2]}>
        <planeGeometry args={[width, depth]} />
        <meshBasicMaterial map={legends} transparent depthWrite={false} />
      </mesh>
    </group>
  )
}
