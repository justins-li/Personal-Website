import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'

interface Props {
  position: [number, number, number]
  /** Turn about the vertical axis, to face the way its object faces. */
  turn?: number
  /** Shown on the overview, faded out while something is inspected. */
  visible: boolean
}

/** The faint word CLICK that floats above an object. Drawn once to a texture. */
export function ClickCue({ position, turn = 0, visible }: Props) {
  const material = useRef<THREE.MeshBasicMaterial>(null)
  const shown = useRef(0)

  const texture = useMemo(() => {
    const canvas = document.createElement('canvas')
    canvas.width = 512
    canvas.height = 128
    const ctx = canvas.getContext('2d')!
    ctx.fillStyle = '#ffffff'
    ctx.font = '600 58px "Helvetica Neue", Helvetica, Arial, sans-serif'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    // Widely spaced letters, placed one at a time.
    const letters = 'CLICK'
    const step = 86
    for (let i = 0; i < letters.length; i++) {
      ctx.fillText(letters[i], 256 + (i - (letters.length - 1) / 2) * step, 66)
    }
    const t = new THREE.CanvasTexture(canvas)
    t.colorSpace = THREE.SRGBColorSpace
    t.anisotropy = 4
    return t
  }, [])

  useFrame(({ clock }, dt) => {
    if (!material.current) return
    shown.current = THREE.MathUtils.damp(shown.current, visible ? 1 : 0, 5, dt)
    // A slow breath so the word draws the eye without shouting.
    const breath = 0.42 + 0.12 * Math.sin(clock.elapsedTime * 1.6)
    material.current.opacity = shown.current * breath
  })

  return (
    <mesh position={position} rotation-y={turn} raycast={() => null}>
      <planeGeometry args={[2.6, 0.65]} />
      <meshBasicMaterial ref={material} map={texture} color="#3a2f26" transparent opacity={0} depthWrite={false} toneMapped={false} />
    </mesh>
  )
}
