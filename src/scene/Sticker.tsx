import { useEffect, useLayoutEffect, useMemo, useRef, useState, type RefObject } from 'react'
import { useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import { Html, useTexture } from '@react-three/drei'
import * as THREE from 'three'
import type { FlatSticker, WrapSticker } from '../data/stickers'
import { CALLOUT, Callout } from '../ui/Callout'

interface CommonProps {
  /** Stickers only react to the pointer while their object is being inspected. */
  interactive: boolean
  /** Picked in the panel: its name tag stays up. */
  selected: boolean
  /** Another sticker is highlighted, so this one fades back. */
  dimmed: boolean
  onSelect: () => void
}

const DIM_COLOR = new THREE.Color('#6b6b6b')
const FULL_COLOR = new THREE.Color('#ffffff')

/** Hover, fade and name-tag behaviour shared by flat and wrapped stickers. */
function useSticker(mesh: RefObject<THREE.Mesh | null>, { interactive, selected, dimmed, onSelect }: CommonProps) {
  const [hovered, setHovered] = useState(false)
  const [side, setSide] = useState<1 | -1>(1)
  const { camera, size } = useThree()
  const tagged = interactive && (hovered || selected)
  const compact = size.width < 640

  // Put the name tag on whichever side of the sticker has room, clear of the panel.
  useLayoutEffect(() => {
    if (!tagged || !mesh.current) return
    const { lead, box } = compact ? CALLOUT.compact : CALLOUT.regular
    const p = mesh.current.getWorldPosition(new THREE.Vector3()).project(camera)
    const px = (p.x * 0.5 + 0.5) * size.width
    const panel = compact ? 0 : 340
    setSide(px + lead + box + 16 > size.width - panel ? -1 : 1)
  }, [tagged, compact, camera, size.width, mesh])

  useEffect(() => {
    if (!interactive) setHovered(false)
  }, [interactive])

  useFrame((_, dt) => {
    const material = mesh.current?.material as THREE.MeshStandardMaterial | undefined
    if (!material) return
    material.opacity = THREE.MathUtils.damp(material.opacity, dimmed ? 0.4 : 1, 8, dt)
    material.color.lerp(dimmed ? DIM_COLOR : FULL_COLOR, 1 - Math.exp(-8 * dt))
  })

  const handlers = {
    onPointerOver: (e: ThreeEvent<PointerEvent>) => {
      if (!interactive) return
      e.stopPropagation()
      setHovered(true)
      document.body.style.cursor = 'pointer'
    },
    onPointerOut: () => {
      if (!hovered) return
      setHovered(false)
      document.body.style.cursor = ''
    },
    onClick: (e: ThreeEvent<MouseEvent>) => {
      if (!interactive) return
      e.stopPropagation()
      onSelect()
    },
  }
  return { tagged, lifted: interactive && (hovered || (selected && !dimmed)), side, compact, handlers }
}

function Tag(props: { title: string; side: 1 | -1; compact: boolean; position: [number, number, number] }) {
  return (
    <Html position={props.position} zIndexRange={[30, 10]} style={{ pointerEvents: 'none' }}>
      <Callout title={props.title} side={props.side} compact={props.compact} />
    </Html>
  )
}

interface FlatProps extends CommonProps {
  data: FlatSticker
  /** The flat back the sticker is on: its size and the height of its surface. */
  surface: { width: number; depth: number; y: number }
}

/** A sticker on the back of a lid. */
export function Sticker({ data, surface, ...common }: FlatProps) {
  const mesh = useRef<THREE.Mesh>(null)
  const texture = useTexture(data.image)
  texture.anisotropy = 8
  const { tagged, lifted, side, compact, handlers } = useSticker(mesh, common)

  const w = data.width
  const h = data.width * data.aspect

  useFrame((_, dt) => {
    if (!mesh.current) return
    const s = THREE.MathUtils.damp(mesh.current.scale.x, lifted ? 1.07 : 1, 10, dt)
    mesh.current.scale.setScalar(s)
  })

  return (
    <mesh
      ref={mesh}
      // Seen from above with the hinge at the bottom, screen-right is local -x and up is +z.
      position={[(0.5 - data.x) * surface.width, surface.y + 0.0012, data.y * surface.depth]}
      rotation={[-Math.PI / 2, 0, Math.PI + THREE.MathUtils.degToRad(data.rotation ?? 0)]}
      receiveShadow
      {...handlers}
    >
      <planeGeometry args={[w, h]} />
      <meshStandardMaterial map={texture} transparent depthWrite={false} roughness={0.75} />
      {tagged && <Tag title={data.title} side={side} compact={compact} position={[side * w * 0.3, h * 0.26, 0]} />}
    </mesh>
  )
}

interface WrapProps extends CommonProps {
  data: WrapSticker
  /** Radius of the cylinder the sticker is wrapped around. */
  radius: number
}

/** A sticker curved around the bottle. */
export function WrappedSticker({ data, radius, ...common }: WrapProps) {
  const mesh = useRef<THREE.Mesh>(null)
  const texture = useTexture(data.image)
  texture.anisotropy = 8
  const { tagged, side, compact, handlers } = useSticker(mesh, common)

  const r = radius + 0.004
  const h = data.width * data.aspect
  const arc = data.width / r
  const geometry = useMemo(() => new THREE.CylinderGeometry(r, r, h, 24, 1, true, -arc / 2, arc), [r, h, arc])

  return (
    <mesh
      ref={mesh}
      geometry={geometry}
      position={[0, data.height, 0]}
      rotation={[0, THREE.MathUtils.degToRad(data.angle), 0]}
      {...handlers}
    >
      <meshStandardMaterial map={texture} transparent depthWrite={false} roughness={0.7} />
      {tagged && <Tag title={data.title} side={side} compact={compact} position={[0, h * 0.2, r]} />}
    </mesh>
  )
}
