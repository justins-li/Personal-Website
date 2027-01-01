import { Suspense, useMemo, useRef } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Environment, Lightformer, useEnvironment, useTexture } from '@react-three/drei'
import * as THREE from 'three'
import { GroundedSkybox } from 'three/examples/jsm/objects/GroundedSkybox.js'
import { Bottle } from './Bottle'
import { slabGeometry } from './geometry'
import { Laptop } from './Laptop'
import { ITEMS, rig, type ItemId } from './rig'
import { Tablet } from './Tablet'

/**
 * What surrounds the table. 'nature' is a temporary photographic backdrop
 * (Poly Haven "Lilienstein", CC0); 'room' is the original foggy white room.
 */
const BACKDROP: 'nature' | 'room' = 'nature'

const ROOM = '#f3f3f1'
const FOV = 32

/** 1 unit = 10 cm: a small, low 92 x 46 cm table. */
const TABLE = { w: 9.2, d: 4.6, t: 0.28, h: 4.4 }
const FLOOR_Y = -TABLE.t - TABLE.h

/** Drives the camera from the rig. Pointer sway is off on the overview (rig.sway = 0). */
function CameraRig() {
  const sway = useRef({ x: 0, y: 0 })
  const target = useRef(new THREE.Vector3())
  const { size } = useThree()

  useFrame(({ camera, pointer, scene }, dt) => {
    sway.current.x = THREE.MathUtils.damp(sway.current.x, pointer.x * rig.sway, 3, dt)
    sway.current.y = THREE.MathUtils.damp(sway.current.y, pointer.y * rig.sway, 3, dt)

    const azimuth = rig.azimuth + sway.current.x * 0.09
    const polar = Math.max(0.02, rig.polar - sway.current.y * 0.05)
    // Pull back on narrow screens so the subject stays in frame.
    const aspect = size.width / size.height
    const minRadius = rig.fit / (Math.tan(THREE.MathUtils.degToRad(FOV / 2)) * aspect)
    const radius = Math.max(rig.radius, minRadius)

    // Fog (white room only) starts just behind the subject however far back the camera sits.
    if (scene.fog instanceof THREE.Fog) {
      scene.fog.near = radius + 1.2
      scene.fog.far = radius + 9
    }

    target.current.set(rig.tx, rig.ty, rig.tz)
    camera.position.set(
      rig.tx + radius * Math.sin(polar) * Math.sin(azimuth),
      rig.ty + radius * Math.cos(polar),
      rig.tz + radius * Math.sin(polar) * Math.cos(azimuth),
    )
    camera.lookAt(target.current)
  })
  return null
}

/** Photographic surroundings, projected so the table stands on the ground. */
function NatureBackdrop() {
  const map = useEnvironment({ files: '/hdri/lilienstein_2k.hdr' })
  const sky = useMemo(() => {
    // The panorama was shot about 1.5 m above the ground.
    const height = 15
    const mesh = new GroundedSkybox(map, height, 160)
    mesh.position.y = height + FLOOR_Y
    mesh.rotation.y = -1.3
    // Lift the exposure a little: the panorama was shot near dusk.
    mesh.material.color.setScalar(1.7)
    return mesh
  }, [map])
  return (
    <>
      <Environment map={map} environmentIntensity={0.65} />
      <primitive object={sky} />
    </>
  )
}

/** The original setting: an empty, foggy white room with soft studio reflections. */
function RoomBackdrop() {
  return (
    <>
      <color attach="background" args={[ROOM]} />
      <fog attach="fog" args={[ROOM, 18, 27]} />
      <hemisphereLight args={['#ffffff', '#d8cfc4', 0.4]} />
      <Environment resolution={256} environmentIntensity={0.45}>
        <color attach="background" args={['#d9d9d6']} />
        <Lightformer form="rect" intensity={1.6} position={[0, 6, -3]} rotation-x={Math.PI / 2} scale={[8, 5, 1]} />
        <Lightformer form="rect" intensity={1.4} position={[-7, 2, 2]} rotation-y={Math.PI / 2} scale={[8, 5, 1]} />
        <Lightformer form="rect" intensity={1} position={[7, 3, -2]} rotation-y={-Math.PI / 2} scale={[8, 5, 1]} />
      </Environment>
    </>
  )
}

function Table() {
  const map = useTexture('/textures/wood_diff.jpg')
  map.wrapS = map.wrapT = THREE.RepeatWrapping
  // The slab's UVs are in scene units, so this is one texture tile per 5 units.
  map.repeat.set(0.2, 0.2)
  map.anisotropy = 8
  const top = useMemo(() => slabGeometry(TABLE.w, TABLE.d, TABLE.t, 0.18), [])
  const legX = TABLE.w / 2 - 0.42
  const legZ = TABLE.d / 2 - 0.42
  return (
    <group>
      <mesh geometry={top} position={[0, -TABLE.t, -TABLE.d / 2]} castShadow receiveShadow>
        <meshStandardMaterial map={map} roughness={0.62} />
      </mesh>
      {[-1, 1].flatMap((sx) =>
        [-1, 1].map((sz) => (
          <mesh key={`${sx}${sz}`} position={[sx * legX, -TABLE.t - TABLE.h / 2, sz * legZ]} castShadow>
            <boxGeometry args={[0.34, TABLE.h, 0.34]} />
            <meshStandardMaterial color="#c6a06c" roughness={0.7} />
          </mesh>
        )),
      )}
      {/* Invisible floor that only shows the table's shadow. */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, FLOOR_Y + 0.02, 0]} receiveShadow>
        <planeGeometry args={[60, 60]} />
        <shadowMaterial opacity={BACKDROP === 'nature' ? 0.32 : 0.13} />
      </mesh>
    </group>
  )
}

/** Footprint of each object's halo on the table. */
const HALOS: Record<ItemId, [number, number]> = {
  laptop: [5.4, 4.2],
  ipad: [4.1, 3.5],
  bottle: [2.2, 2.2],
}

/** A faint pool of light on the table around each object. */
function Halos() {
  const texture = useMemo(() => {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = 128
    const ctx = canvas.getContext('2d')!
    const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
    g.addColorStop(0, 'rgba(255, 255, 255, 1)')
    g.addColorStop(0.6, 'rgba(255, 255, 255, 0.7)')
    g.addColorStop(1, 'rgba(255, 255, 255, 0)')
    ctx.fillStyle = g
    ctx.fillRect(0, 0, 128, 128)
    return new THREE.CanvasTexture(canvas)
  }, [])
  return (
    <group>
      {(Object.keys(HALOS) as ItemId[]).map((id) => (
        <mesh
          key={id}
          rotation={[-Math.PI / 2, 0, ITEMS[id].rot]}
          position={[ITEMS[id].x, 0.003, ITEMS[id].z]}
          scale={[...HALOS[id], 1]}
        >
          <planeGeometry />
          <meshBasicMaterial
            map={texture}
            color="#fff3d6"
            transparent
            opacity={0.42}
            depthWrite={false}
            blending={THREE.AdditiveBlending}
            toneMapped={false}
          />
        </mesh>
      ))}
    </group>
  )
}

interface Props {
  /** The object being inspected, or null on the overview. */
  focus: ItemId | null
  /** True while a transition is playing; nothing is interactive meanwhile. */
  busy: boolean
  onFocus: (id: ItemId) => void
  /** Sticker picked in the panel. */
  selected: string | null
  /** Fade the stickers that are not selected. */
  dimOthers: boolean
  onSelect: (id: string) => void
}

export function Scene({ focus, busy, onFocus, selected, dimOthers, onSelect }: Props) {
  const item = (id: ItemId) => ({
    interactive: focus === id && !busy,
    clickable: focus === null && !busy,
    onFocus: () => onFocus(id),
    selected,
    dimOthers,
    onSelect,
  })
  return (
    <Canvas shadows dpr={[1, 1.5]} camera={{ fov: FOV, near: 0.1, far: 500 }}>
      <color attach="background" args={[ROOM]} />
      {BACKDROP === 'nature' ? (
        <Suspense fallback={null}>
          <NatureBackdrop />
        </Suspense>
      ) : (
        <RoomBackdrop />
      )}

      <directionalLight
        position={[-5, 11, 4.5]}
        intensity={BACKDROP === 'nature' ? 2.4 : 3}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-bias={-0.0004}
        shadow-radius={6}
      >
        <orthographicCamera attach="shadow-camera" args={[-8, 8, 8, -8, 0.5, 34]} />
      </directionalLight>

      <Suspense fallback={null}>
        <Table />
      </Suspense>
      <Halos />
      <Laptop {...item('laptop')} />
      <Tablet {...item('ipad')} />
      <Bottle {...item('bottle')} />
      <CameraRig />
    </Canvas>
  )
}
