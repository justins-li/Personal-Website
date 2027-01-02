import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { rig } from './rig'

/** The loading screen's colour (.loader in styles.css), so the fog takes over from it unnoticed. */
const COLOUR = '#efe5d0'
/**
 * The clear patch, in half-screen-heights: its radius and the width of its soft edge
 * when the fog is thickest. Both grow as it lifts, until the patch covers the screen.
 */
const HOLE = { radius: 0.3, edge: 0.55, edgeEnd: 1.3 }
/** The same two sizes on the START page (rig.fogHold = 1), where only the laptop is to show. */
const HELD = { radius: 0.14, edge: 0.16 }

const VERTEX = /* glsl */ `
  varying vec2 vScreen;
  void main() {
    vScreen = position.xy;
    gl_Position = vec4( position.xy, 0.0, 1.0 );
  }
`

const FRAGMENT = /* glsl */ `
  uniform vec3 uColour;
  uniform vec2 uCentre;
  uniform float uAspect;
  uniform float uFog;
  uniform float uHold;
  uniform float uReach;
  uniform float uTime;
  varying vec2 vScreen;

  float hash( vec2 p ) {
    return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 );
  }
  float noise( vec2 p ) {
    vec2 i = floor( p );
    vec2 f = fract( p );
    f = f * f * f * ( f * ( f * 6.0 - 15.0 ) + 10.0 );
    return mix( mix( hash( i ), hash( i + vec2( 1.0, 0.0 ) ), f.x ), mix( hash( i + vec2( 0.0, 1.0 ) ), hash( i + vec2( 1.0, 1.0 ) ), f.x ), f.y );
  }

  void main() {
    vec2 away = ( vScreen - uCentre ) * vec2( uAspect, 1.0 );
    float lifted = 1.0 - uFog;
    float radius = mix( mix( ${HOLE.radius.toFixed(2)}, uReach, lifted ), ${HELD.radius.toFixed(2)}, uHold );
    float edge = mix( mix( ${HOLE.edge.toFixed(2)}, ${HOLE.edgeEnd.toFixed(2)}, lifted ), ${HELD.edge.toFixed(2)}, uHold );
    // Two sizes of slow billows make the edge drift like mist instead of a clean ring.
    float billow = noise( away * 1.3 + vec2( uTime * 0.06, 3.7 ) ) * 0.7 + noise( away * 2.9 - vec2( 1.9, uTime * 0.09 ) ) * 0.3;
    float thick = smoothstep( radius, radius + edge, length( away ) + ( billow - 0.5 ) * 0.34 * edge );
    // The last wisps thin out, so the view is exactly clear when the fog reaches 0.
    gl_FragColor = vec4( uColour, thick * smoothstep( 0.0, 0.15, uFog ) );
  }
`

/**
 * The mist the opening view comes out of: one screen-filling sheet, thick everywhere
 * but around `at` (the laptop), that thins from there outward as rig.fog goes from 1
 * to 0. It is not drawn at all once the fog has lifted.
 */
export function Fog({ at }: { at: [number, number, number] }) {
  const mesh = useRef<THREE.Mesh>(null)
  const point = useMemo(() => new THREE.Vector3(), [])
  const shown = useRef({ x: '', y: '' })
  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: VERTEX,
        fragmentShader: FRAGMENT,
        uniforms: {
          // Written to the screen as it is, so in display (sRGB) values.
          uColour: { value: new THREE.Color(COLOUR).convertLinearToSRGB() },
          uCentre: { value: new THREE.Vector2() },
          uAspect: { value: 1 },
          uFog: { value: 1 },
          uHold: { value: 0 },
          uReach: { value: 3 },
          uTime: { value: 0 },
        },
        transparent: true,
        depthTest: false,
        depthWrite: false,
        toneMapped: false,
      }),
    [],
  )

  useFrame(({ camera, size, clock }) => {
    if (!mesh.current) return
    mesh.current.visible = rig.fog > 0.001
    if (!mesh.current.visible) return
    // The camera was moved this frame; bring its matrices up to date before projecting.
    camera.updateMatrixWorld()
    point.set(...at).project(camera)
    const aspect = size.width / size.height
    const u = material.uniforms
    u.uCentre.value.set(point.x, point.y)
    u.uAspect.value = aspect
    u.uFog.value = rig.fog
    u.uHold.value = rig.fogHold
    // The START box (styles.css) sits under the clear patch: tell the page where that is.
    if (rig.fogHold > 0) {
      const x = ((point.x + 1) * 50).toFixed(1)
      const y = ((1 - point.y) * 50).toFixed(1)
      if (x !== shown.current.x || y !== shown.current.y) {
        shown.current = { x, y }
        document.documentElement.style.setProperty('--glow-x', `${x}%`)
        document.documentElement.style.setProperty('--glow-y', `${y}%`)
      }
    }
    // Far enough to uncover the corner furthest from the laptop.
    u.uReach.value = Math.hypot((1 + Math.abs(point.x)) * aspect, 1 + Math.abs(point.y)) + 0.1
    u.uTime.value = clock.elapsedTime
  })

  return (
    <mesh ref={mesh} material={material} frustumCulled={false} renderOrder={1000} raycast={() => null}>
      <planeGeometry args={[2, 2]} />
    </mesh>
  )
}
