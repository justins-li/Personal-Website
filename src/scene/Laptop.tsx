import { Suspense, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { laptopStickers } from '../data/stickers'
import { roundedRectGeometry, slabGeometry } from './geometry'
import { KeyDeck, LAPTOP_ROWS } from './Keys'
import { ITEMS, rig } from './rig'
import { Screen } from './Screen'
import { Sticker } from './Sticker'
import { pickHandlers, stickerProps, type ItemProps } from './items'

/** HP OmniBook 7, 16-inch: about 35.7 x 24.7 cm (1 unit = 10 cm). */
const L = {
  width: 3.57,
  depth: 2.47,
  baseT: 0.085,
  lidT: 0.05,
  keyH: 0.01,
  corner: 0.11,
} as const

const SILVER = '#cfd1d4'
const HINGE_Y = L.baseT + L.keyH + 0.004

/** The silver laptop. Stickers: projects. */
export function Laptop(props: ItemProps) {
  const { clickable, onFocus } = props
  const lid = useRef<THREE.Group>(null)
  const glow = useRef<THREE.PointLight>(null)

  const geo = useMemo(
    () => ({
      base: slabGeometry(L.width, L.depth, L.baseT, L.corner),
      lid: slabGeometry(L.width, L.depth, L.lidT, L.corner),
      glass: roundedRectGeometry(L.width - 0.03, L.depth - 0.03, L.corner - 0.015),
      trackpad: roundedRectGeometry(1.38, 0.86, 0.04),
    }),
    [],
  )

  useFrame(() => {
    if (lid.current) lid.current.rotation.x = -rig.laptopLid
    if (glow.current) glow.current.intensity = rig.laptopPower * 1.6
  })

  return (
    <group position={[ITEMS.laptop.x, 0, ITEMS.laptop.z]} rotation-y={ITEMS.laptop.rot} {...pickHandlers(clickable, onFocus)}>
     <group position={[0, 0, -L.depth / 2]}>
      <mesh geometry={geo.base} castShadow receiveShadow>
        <meshStandardMaterial color={SILVER} metalness={0.75} roughness={0.4} />
      </mesh>
      <KeyDeck
        rows={LAPTOP_ROWS}
        width={L.width - 0.46}
        z0={0.3}
        y={L.baseT}
        keyDepth={0.165}
        keyHeight={L.keyH}
        keyColor="#474d57"
        legendColor="#eef1f5"
      />
      <mesh geometry={geo.trackpad} rotation={[-Math.PI / 2, 0, 0]} position={[0, L.baseT + 0.001, 1.9]} receiveShadow>
        <meshStandardMaterial color="#c4c6ca" metalness={0.6} roughness={0.3} />
      </mesh>

      <group ref={lid} position={[0, HINGE_Y, 0]}>
        <mesh geometry={geo.lid} castShadow receiveShadow>
          <meshStandardMaterial color={SILVER} metalness={0.75} roughness={0.4} />
        </mesh>
        <mesh geometry={geo.glass} rotation={[Math.PI / 2, 0, 0]} position={[0, -0.0008, L.depth / 2]}>
          <meshStandardMaterial color="#020203" roughness={0.3} />
        </mesh>
        <Screen
          width={L.width - 0.14}
          height={L.depth - 0.24}
          z={L.depth / 2 + 0.03}
          title="Projects"
          power={() => rig.laptopPower}
        />
        <pointLight ref={glow} position={[0, -0.9, L.depth * 0.45]} color="#9fb6ff" intensity={0} distance={3.6} decay={1.6} />

        <Suspense fallback={null}>
          {laptopStickers.map((s) => (
            <Sticker
              key={s.id}
              data={s}
              surface={{ width: L.width, depth: L.depth, y: L.lidT }}
              {...stickerProps(props, s.id)}
            />
          ))}
        </Suspense>
      </group>
     </group>
    </group>
  )
}
