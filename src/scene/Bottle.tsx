import { Suspense, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { bottleStickers } from '../data/stickers'
import { BOTTLE_LIFT, ITEMS, rig } from './rig'
import { WrappedSticker } from './Sticker'
import { pickHandlers, stickerProps, type ItemProps } from './items'

/** 20 oz insulated bottle: about 7.4 cm across and 22 cm tall (1 unit = 10 cm). */
const R = 0.37
const BODY_H = 1.72

/**
 * Matte black flip-top water bottle with a carry loop. Stickers: hobbies.
 * When inspected it rises to the camera; scrolling spins it about its own axis
 * (App owns the wheel listener and writes rig.bottleSpin).
 */
export function Bottle(props: ItemProps) {
  const { clickable, onFocus } = props
  const group = useRef<THREE.Group>(null)

  const body = useMemo(() => {
    const p = [
      [0, 0],
      [R - 0.05, 0],
      [R - 0.012, 0.012],
      [R, 0.05],
      [R, BODY_H - 0.16],
      [R - 0.015, BODY_H - 0.06],
      [R - 0.04, BODY_H],
      [0, BODY_H],
    ].map(([x, y]) => new THREE.Vector2(x, y))
    return new THREE.LatheGeometry(p, 56)
  }, [])

  const lid = useMemo(() => {
    const p = [
      [0, 0],
      [R + 0.012, 0],
      [R + 0.012, 0.26],
      [R - 0.01, 0.31],
      [R - 0.05, 0.33],
      [0, 0.33],
    ].map(([x, y]) => new THREE.Vector2(x, y))
    return new THREE.LatheGeometry(p, 56)
  }, [])

  useFrame(() => {
    if (!group.current) return
    group.current.position.y = rig.bottleLift * BOTTLE_LIFT
    group.current.rotation.y = rig.bottleSpin
  })

  return (
    <group ref={group} position={[ITEMS.bottle.x, 0, ITEMS.bottle.z]} {...pickHandlers(clickable, onFocus)}>
      <mesh geometry={body} castShadow receiveShadow>
        <meshStandardMaterial color="#151516" roughness={0.58} metalness={0.25} />
      </mesh>
      <Suspense fallback={null}>
        {bottleStickers.map((s) => (
          <WrappedSticker key={s.id} data={s} radius={R} {...stickerProps(props, s.id)} />
        ))}
      </Suspense>
      <group position={[0, BODY_H, 0]}>
        <mesh geometry={lid} castShadow receiveShadow>
          <meshStandardMaterial color="#1b1b1d" roughness={0.42} />
        </mesh>
        {/* Flip cover over the spout, with its release button at the front. */}
        <mesh position={[0, 0.39, -0.03]} castShadow>
          <cylinderGeometry args={[R - 0.09, R - 0.05, 0.12, 48]} />
          <meshStandardMaterial color="#111112" roughness={0.36} />
        </mesh>
        <mesh position={[0, 0.2, R + 0.01]} castShadow>
          <boxGeometry args={[0.17, 0.2, 0.05]} />
          <meshStandardMaterial color="#2a2a2d" roughness={0.5} />
        </mesh>
        {/* Carry loop */}
        <mesh position={[0, 0.4, -0.06]} castShadow>
          <torusGeometry args={[0.2, 0.034, 14, 40, Math.PI]} />
          <meshStandardMaterial color="#1b1b1d" roughness={0.42} />
        </mesh>
      </group>
    </group>
  )
}
