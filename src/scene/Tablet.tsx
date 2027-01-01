import { Suspense, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { ipadStickers } from '../data/stickers'
import { DIM, HINGE_Y, roundedRectGeometry, slabGeometry } from './geometry'
import { IPAD_ROWS, KeyDeck } from './Keys'
import { ITEMS, rig } from './rig'
import { Screen } from './Screen'
import { Sticker } from './Sticker'
import { pickHandlers, stickerProps, type ItemProps } from './items'

const CASE_WHITE = '#f1f1ee'
const IPAD_BLUE = '#a9c3dc'

function Keyboard() {
  const deck = useMemo(() => slabGeometry(DIM.width + 0.03, DIM.depth + 0.03, DIM.keyboardT, DIM.corner), [])
  const trackpad = useMemo(() => roundedRectGeometry(0.98, 0.52, 0.035), [])
  return (
    <group>
      <mesh geometry={deck} position={[0, 0, -0.015]} castShadow receiveShadow>
        <meshStandardMaterial color="#dde2e7" roughness={0.8} />
      </mesh>
      <KeyDeck
        rows={IPAD_ROWS}
        width={DIM.width - 0.2}
        z0={0.13}
        y={DIM.keyboardT}
        keyDepth={0.138}
        keyHeight={DIM.keyH}
        keyColor="#fbfbfa"
        legendColor="#4b5058"
      />
      <mesh geometry={trackpad} rotation={[-Math.PI / 2, 0, 0]} position={[0, DIM.keyboardT + 0.001, 1.42]} receiveShadow>
        <meshStandardMaterial color="#f6f7f8" roughness={0.35} />
      </mesh>
    </group>
  )
}

/** Rear camera, visible through the cut-out in the case's top-right corner. */
function Lens() {
  const plate = useMemo(() => slabGeometry(0.3, 0.2, 0.006, 0.07), [])
  return (
    <group position={[-1.05, DIM.tabletT + DIM.panelT - 0.003, DIM.depth * 0.9]}>
      <mesh geometry={plate} position={[0, 0, -0.03]}>
        <meshStandardMaterial color={IPAD_BLUE} metalness={0.7} roughness={0.35} />
      </mesh>
      <mesh position={[-0.055, 0.008, 0.07]}>
        <cylinderGeometry args={[0.062, 0.062, 0.012, 40]} />
        <meshStandardMaterial color="#cdbf9f" metalness={0.8} roughness={0.3} />
      </mesh>
      <mesh position={[-0.055, 0.0145, 0.07]}>
        <cylinderGeometry args={[0.045, 0.045, 0.002, 40]} />
        <meshStandardMaterial color="#0b0b0d" metalness={0.4} roughness={0.12} />
      </mesh>
    </group>
  )
}

/** The iPad in its white keyboard case. Stickers: school. */
export function Tablet(props: ItemProps) {
  const { clickable, onFocus } = props
  const lid = useRef<THREE.Group>(null)
  const flap = useRef<THREE.Group>(null)
  const glow = useRef<THREE.PointLight>(null)

  const flapLen = DIM.flapD + 0.009
  const flapPivotZ = DIM.flapD - 0.006
  const flapPivotY = DIM.tabletT + DIM.panelT / 2

  const geo = useMemo(
    () => ({
      body: slabGeometry(DIM.width, DIM.depth, DIM.tabletT, DIM.corner),
      glass: roundedRectGeometry(DIM.width - 0.016, DIM.depth - 0.016, DIM.corner - 0.008),
      panel: slabGeometry(DIM.width + 0.03, DIM.depth - DIM.flapD + 0.015, DIM.panelT, 0.012, DIM.corner),
      flap: slabGeometry(DIM.width + 0.03, flapLen, DIM.panelT, DIM.corner, 0.012),
    }),
    [flapLen],
  )

  useFrame(() => {
    if (!lid.current || !flap.current) return
    const theta = -rig.ipadLid
    lid.current.rotation.x = theta

    // Swing the stand out just far enough for its free edge to rest on the table.
    const hingeHeight = HINGE_Y + flapPivotY * Math.cos(theta) - flapPivotZ * Math.sin(theta)
    const fromVertical = Math.acos(THREE.MathUtils.clamp((hingeHeight - DIM.panelT / 2) / flapLen, -1, 1))
    const rest = Math.atan2(-Math.cos(theta), -Math.sin(theta))
    flap.current.rotation.x = Math.max(0, rest + fromVertical)

    if (glow.current) glow.current.intensity = rig.ipadPower * 1.4
  })

  return (
    <group position={[ITEMS.ipad.x, 0, ITEMS.ipad.z]} rotation-y={ITEMS.ipad.rot} {...pickHandlers(clickable, onFocus)}>
     <group position={[0, 0, -DIM.depth / 2]}>
      <Keyboard />

      <group ref={lid} position={[0, HINGE_Y, 0]}>
        <mesh geometry={geo.body} castShadow receiveShadow>
          <meshStandardMaterial color={IPAD_BLUE} metalness={0.7} roughness={0.34} />
        </mesh>
        <mesh geometry={geo.glass} rotation={[Math.PI / 2, 0, 0]} position={[0, -0.0008, DIM.depth / 2]}>
          <meshStandardMaterial color="#020203" roughness={0.3} metalness={0} />
        </mesh>
        <Screen
          width={DIM.width - DIM.bezel * 2}
          height={DIM.depth - DIM.bezel * 2}
          z={DIM.depth / 2}
          title="Justin Li"
          tagline="PORTFOLIO  ·  DATA SCIENTIST"
          power={() => rig.ipadPower}
        />
        <pointLight ref={glow} position={[0, -0.7, DIM.depth * 0.45]} color="#9fb6ff" intensity={0} distance={3.2} decay={1.6} />

        {/* Case back: the fixed part carries the stickers, the strip by the hinge folds out as the stand. */}
        <mesh geometry={geo.panel} position={[0, DIM.tabletT, DIM.flapD]} castShadow receiveShadow>
          <meshStandardMaterial color={CASE_WHITE} roughness={0.72} />
        </mesh>
        <group ref={flap} position={[0, flapPivotY, flapPivotZ]}>
          <mesh geometry={geo.flap} position={[0, -DIM.panelT / 2, -flapLen]} castShadow receiveShadow>
            <meshStandardMaterial color={CASE_WHITE} roughness={0.72} />
          </mesh>
        </group>

        <Lens />
        <Suspense fallback={null}>
          {ipadStickers.map((s) => (
            <Sticker
              key={s.id}
              data={s}
              surface={{ width: DIM.width, depth: DIM.depth, y: DIM.tabletT + DIM.panelT }}
              {...stickerProps(props, s.id)}
            />
          ))}
        </Suspense>
      </group>
     </group>
    </group>
  )
}
