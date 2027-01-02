import { Suspense, useLayoutEffect, useRef, type ComponentProps } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Environment, Lightformer } from '@react-three/drei'
import * as THREE from 'three'
import type { FocusId } from '../data/spots'
import { BakedRoom } from './BakedRoom'
import { ClickCue } from './ClickCue'
import { Fog } from './Fog'
import { Laptop } from './Laptop'
import { LAPTOP_AT, rig } from './rig'

const BACKGROUND = '#e9dcc3'
const FOV = 32

/** Drives the camera from the rig. Pointer sway is off on the overview (rig.sway = 0). */
function CameraRig() {
  const sway = useRef({ x: 0, y: 0 })
  const target = useRef(new THREE.Vector3())
  const { size } = useThree()

  useFrame(({ camera, pointer }, dt) => {
    sway.current.x = THREE.MathUtils.damp(sway.current.x, pointer.x * rig.sway, 3, dt)
    sway.current.y = THREE.MathUtils.damp(sway.current.y, pointer.y * rig.sway, 3, dt)

    const azimuth = rig.azimuth + sway.current.x * 0.09
    const polar = Math.max(0.02, rig.polar - sway.current.y * 0.05)
    // Pull back on narrow screens so the subject stays in frame.
    const aspect = size.width / size.height
    const minRadius = rig.fit / (Math.tan(THREE.MathUtils.degToRad(FOV / 2)) * aspect)
    const radius = Math.max(rig.radius, minRadius)

    // On portrait screens the view slides over to the subject instead.
    const tx = rig.tx + rig.shift * THREE.MathUtils.clamp((1.3 - aspect) / 0.6, 0, 1)
    target.current.set(tx, rig.ty, rig.tz)
    camera.position.set(
      tx + radius * Math.sin(polar) * Math.sin(azimuth),
      rig.ty + radius * Math.cos(polar),
      rig.tz + radius * Math.sin(polar) * Math.cos(azimuth),
    )
    camera.lookAt(target.current)
  })
  return null
}

/** A directional light aimed at a point (three.js aims it at a separate target object). */
function Sun({ aim, ...props }: ComponentProps<'directionalLight'> & { aim: [number, number, number] }) {
  const light = useRef<THREE.DirectionalLight>(null)
  useLayoutEffect(() => {
    if (!light.current) return
    light.current.target.position.set(...aim)
    light.current.target.updateMatrixWorld()
  }, [aim])
  return <directionalLight ref={light} {...props} />
}

const LAPTOP_AIM: [number, number, number] = [LAPTOP_AT.x, 0.6, LAPTOP_AT.z - 0.6]

/**
 * Live lights. The room itself is baked and ignores them; they light only the
 * laptop, which moves, and are set to match the baked room (see the lights in
 * blender/build.py). The laptop is also the only thing that casts a live shadow.
 */
function LaptopLights() {
  return (
    <>
      <hemisphereLight args={['#ffe6c4', '#80727a', 0.9]} />
      <Sun
        aim={LAPTOP_AIM}
        position={[LAPTOP_AT.x - 9, 12, LAPTOP_AT.z + 13]}
        color="#ffc98f"
        intensity={1.7}
        castShadow
        shadow-mapSize={[1024, 1024]}
        shadow-bias={-0.0006}
        shadow-normalBias={0.02}
        shadow-radius={9}
      >
        <orthographicCamera attach="shadow-camera" args={[-5, 5, 5, -5, 1, 50]} />
      </Sun>
      {/* The desk lamp's warm light, from the right. */}
      <pointLight position={[LAPTOP_AT.x + 7, 3.3, LAPTOP_AT.z - 2.2]} color="#ffd9a8" intensity={14} distance={10} decay={1.6} />

      {/* Reflections for metal and glass: a warm room at golden hour. */}
      <Environment resolution={128} environmentIntensity={0.45}>
        <color attach="background" args={['#6f6455']} />
        <Lightformer form="rect" color="#fff1dc" intensity={1.3} position={[0, 7, 2]} rotation-x={Math.PI / 2} scale={[10, 6, 1]} />
        <Lightformer form="rect" color="#ff9a3c" intensity={1.6} position={[-8, 1, 3]} rotation-y={Math.PI / 2} scale={[6, 5, 1]} />
        <Lightformer form="rect" color="#ffdcae" intensity={1.8} position={[5, 5, -2]} rotation-y={-Math.PI / 4} scale={[3, 2, 1]} />
        <Lightformer form="rect" color="#ffe2bd" intensity={0.9} position={[0, 3, 9]} rotation-y={Math.PI} scale={[12, 6, 1]} />
      </Environment>

      {/* Invisible surfaces that show only the laptop's shadow: the desk top and the wall behind it. */}
      <mesh position={[LAPTOP_AT.x + 1, 0.006, LAPTOP_AT.z - 0.4]} rotation-x={-Math.PI / 2} receiveShadow raycast={() => null}>
        <planeGeometry args={[9, 5.2]} />
        <shadowMaterial opacity={0.26} />
      </mesh>
    </>
  )
}

/** Where CLICK floats: just above the top edge of the open laptop lid. */
const CUE_BACK = 1.95 // how far behind the laptop's middle the top of its open lid is
const CUE: [number, number, number] = [
  LAPTOP_AT.x - CUE_BACK * Math.sin(LAPTOP_AT.rot),
  3.15,
  LAPTOP_AT.z - CUE_BACK * Math.cos(LAPTOP_AT.rot),
]

/** The opening fog clears from the middle of the laptop's screen. */
const FOG_AT: [number, number, number] = [LAPTOP_AT.x - 1.2 * Math.sin(LAPTOP_AT.rot), 1.2, LAPTOP_AT.z - 1.2 * Math.cos(LAPTOP_AT.rot)]

interface Props {
  /** The thing being inspected, or null on the overview. */
  focus: FocusId | null
  /** True while a transition is playing; nothing is interactive meanwhile. */
  busy: boolean
  onFocus: (id: FocusId) => void
  /** Entry picked in the panel. */
  selected: string | null
  /** Fade the laptop stickers that are not selected. */
  dimOthers: boolean
  onSelect: (id: string) => void
}

/**
 * Stencil: the outlines are masked with it (outline.ts). Neutral tone mapping keeps the
 * colour of bright warm light; the default (ACES) bleaches the sun patches to cream.
 */
const GL = { stencil: true, toneMapping: THREE.NeutralToneMapping }

export function Scene({ focus, busy, onFocus, selected, dimOthers, onSelect }: Props) {
  const clickable = focus === null && !busy
  return (
    <Canvas shadows dpr={[1, 1.5]} gl={GL} camera={{ fov: FOV, near: 1, far: 200 }}>
      <color attach="background" args={[BACKGROUND]} />
      <LaptopLights />
      <Suspense fallback={null}>
        <BakedRoom focus={focus} busy={busy} onFocus={onFocus} selected={selected} onSelect={onSelect} />
      </Suspense>
      <Laptop
        interactive={focus === 'laptop' && !busy}
        clickable={clickable}
        onFocus={() => onFocus('laptop')}
        selected={selected}
        dimOthers={dimOthers}
        onSelect={onSelect}
      />
      <ClickCue position={CUE} turn={LAPTOP_AT.rot} visible={clickable} />
      <CameraRig />
      <Fog at={FOG_AT} />
    </Canvas>
  )
}
