import { useEffect, useMemo, useState } from 'react'
import { useFrame, type ThreeEvent } from '@react-three/fiber'
import { useGLTF, useTexture } from '@react-three/drei'
import * as THREE from 'three'
import type { FocusId } from '../data/spots'
import baked from './baked.json'
import { maskMaterial, outlineMaterial, outlineOpacity, outlineTransform } from './outline'
import { NODE_SPOTS } from './spots'
import { rig } from './rig'
import { asset } from '../asset'
import { watchFace } from './watchFace'

/**
 * The room as built and baked in Blender (see blender/README.md): one GLB
 * whose objects keep their own colours and images, plus one lightmap per
 * group holding the light that falls on them. Everything is drawn as colour
 * x lightmap, with live reflections on top for the polish.
 */
const MODEL = asset('/models/room.glb')
/** The Draco decoder is served from our own site, not a CDN. */
const DRACO = asset('/draco/')
const LIGHTMAPS = baked.groups.map((group) => asset(`/models/lm_${group}.webp`))

useGLTF.preload(MODEL, DRACO)

/** Blender works in metres; the site works in decimetres. */
const SCALE = 10

/**
 * three.js divides a lightmap by pi on unlit materials, and the bake stores
 * light / lightRange, so this factor restores the baked brightness.
 */
/** Overall brightness of the baked room; a little under 1 keeps the room warm and leaves the glows room to show. */
const EXPOSURE = 0.92
const LIGHT = baked.lightRange * Math.PI * EXPOSURE

/**
 * The polish on the room. `roughness` maps a Blender roughness r to a + r * b; `room` and
 * `lights` scale the reflections of the surroundings and of the live lights (off: the lamp's
 * point light showed as a bright dot on the wall); a surface shines fully once its baked
 * light reaches `fullAt`.
 */
const GLOSS = { roughness: [0.1, 0.36], room: 1.6, lights: 0, fullAt: 0.55 }

/** Carpet stays matt and painted walls get only a sheen; everything else is given a polish. */
function polish(roughness: number) {
  if (roughness >= 0.98) return 1
  if (roughness >= 0.9) return 0.7
  return GLOSS.roughness[0] + roughness * GLOSS.roughness[1]
}

function bakedMaterial(source: THREE.MeshStandardMaterial, lightMap: THREE.Texture, glass: boolean): THREE.Material {
  const extras = source.userData as { emit?: number; live?: string }
  // The watch's display shows the time, drawn live.
  if (extras.live === 'watch') return watchFace()
  if (extras.emit) {
    // The desk lamp's lit strip.
    return new THREE.MeshBasicMaterial({ color: '#ffe9c4', toneMapped: false })
  }
  if (glass) {
    // Glass is not baked: a thin, shiny, mostly transparent shell lit by the scene.
    return new THREE.MeshStandardMaterial({
      color: '#eaf6f7',
      roughness: 0.05,
      metalness: 0,
      transparent: true,
      opacity: 0.3,
      envMapIntensity: 2.2,
      // Writes depth so the outline behind it shows only around its edge.
      depthWrite: true,
      side: THREE.DoubleSide,
    })
  }
  const material = new THREE.MeshStandardMaterial({
    map: source.map,
    color: source.color,
    lightMap,
    lightMapIntensity: LIGHT,
    metalness: 0,
    roughness: polish(source.roughness),
    transparent: source.transparent,
    alphaTest: source.alphaTest,
    // Logos and stickers sit a hair above their surface.
    depthWrite: !source.transparent,
    polygonOffset: source.transparent,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
    side: source.side,
  })
  // The light is baked, so the live lights and the environment must not light the room a
  // second time: only the lightmap counts as diffuse light. What they do add is the shine,
  // their reflections, dimmed where the baked light is dim so shadows do not gleam.
  material.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <lights_fragment_end>',
      /* glsl */ `#include <lights_fragment_end>
      reflectedLight.directDiffuse = vec3( 0.0 );
      reflectedLight.indirectDiffuse = lightMapIrradiance * BRDF_Lambert( material.diffuseContribution );
      float lit = smoothstep( 0.0, ${GLOSS.fullAt.toFixed(2)}, dot( lightMapIrradiance, vec3( 0.3333 ) ) );
      reflectedLight.directSpecular *= lit * ${GLOSS.lights.toFixed(2)};
      reflectedLight.indirectSpecular *= lit * ${GLOSS.room.toFixed(2)};`,
    )
  }
  material.customProgramCacheKey = () => 'baked-gloss'
  return material
}

interface SpotProps {
  /** The Blender objects that make up the thing. */
  nodes: THREE.Object3D[]
  clickable: boolean
  /** Raised a little: its entry's note is open. */
  lifted: boolean
  onPick: () => void
}

/** Outline width, and the height below which a thing counts as lying flat, in metres. */
const OUTLINE = { width: 0.007, flat: 0.03 }

type RimPose = ReturnType<typeof outlineTransform>

/**
 * Adds an inside-out white copy to every solid mesh of the nodes. Returns the
 * material they share, and the copies on things that turn to face the viewer
 * when opened: those need a second shape for that pose.
 */
function addOutlines(nodes: THREE.Object3D[]) {
  const rims: { mesh: THREE.Mesh; rim: THREE.Mesh }[] = []
  const turners: { rim: THREE.Mesh; shut: RimPose; open: RimPose }[] = []
  let lying = true
  for (const node of nodes) {
    const meshes: THREE.Mesh[] = []
    node.traverse((child) => {
      const mesh = child as THREE.Mesh
      // Stickers and logos are see-through quads; outlining them would draw a box.
      // Thin sheet metal seen edge-on (a bookend) would get a slab, not a line.
      if (!mesh.isMesh || mesh.userData.rim || mesh.userData.noOutline) return
      if (!(mesh.material as THREE.Material).transparent || mesh.userData.glass) meshes.push(mesh)
    })
    // Is the whole thing lying flat on a surface (seen from above) or standing (seen from the front)?
    const whole = new THREE.Box3()
    for (const mesh of meshes) {
      mesh.geometry.computeBoundingBox()
      whole.union(mesh.geometry.boundingBox!)
    }
    const flat = whole.max.y - whole.min.y < OUTLINE.flat
    lying &&= flat
    const turns = Boolean((node.userData as OpenPose).open_turn)
    for (const mesh of meshes) {
      // Each piece grows about its own middle, so a thin piece (a ribbon) gets as wide a
      // rim as a broad one. The stencil mask keeps the copies off the thing itself.
      const box = mesh.geometry.boundingBox!
      const shut = outlineTransform(box, OUTLINE.width, flat ? 'y' : 'z')
      const rim = new THREE.Mesh(mesh.geometry)
      rims.push({ mesh, rim })
      // After a quarter turn the thing's own x is what points at the viewer.
      if (turns) turners.push({ rim, shut, open: outlineTransform(box, OUTLINE.width, 'x') })
      rim.scale.copy(shut.scale)
      rim.position.copy(shut.position)
      rim.renderOrder = 3 // after the glass
      rim.raycast = () => {}
      rim.userData.rim = true
    }
  }
  const material = outlineMaterial(lying, (nodes[0]?.userData.mask as number | undefined) ?? 0)
  for (const { mesh, rim } of rims) {
    rim.material = material
    mesh.add(rim)
  }
  return { material, turners }
}

/** The open pose a Blender part gave a thing with kit.opens(): metres and radians. */
interface OpenPose {
  open_dx?: number
  open_dy?: number
  open_turn?: number
}

/** A clickable thing: outlined in white on the overview, it swells under the pointer and can lift. */
function Spot({ nodes, clickable, lifted, onPick }: SpotProps) {
  const { material: rim, turners } = useMemo(() => addOutlines(nodes), [nodes])
  const [hovered, setHovered] = useState(false)
  const rest = useMemo(() => nodes.map((n) => n.position.clone()), [nodes])
  const over = clickable && hovered

  useEffect(() => {
    if (!clickable) setHovered(false)
  }, [clickable])

  useFrame((_, dt) => {
    nodes.forEach((node, i) => {
      node.scale.setScalar(THREE.MathUtils.damp(node.scale.x, over ? 1.045 : 1, 10, dt))
      // Node positions are in metres (the parent group scales them up).
      node.position.y = THREE.MathUtils.damp(node.position.y, rest[i].y + (lifted ? 0.03 : 0), 8, dt)
      const open = node.userData as OpenPose
      if (open.open_dx === undefined) return
      // The books either side slide away first; the course books then step out and turn.
      const turning = Boolean(open.open_turn)
      const t = THREE.MathUtils.smootherstep(rig.booksOpen, turning ? 0.3 : 0, turning ? 1 : 0.7)
      node.position.x = rest[i].x + open.open_dx * t
      node.position.z = rest[i].z - (open.open_dy ?? 0) * t // Blender's y runs away from the viewer
      node.rotation.y = (open.open_turn ?? 0) * t
    })
    for (const { rim: copy, shut, open } of turners) {
      const t = THREE.MathUtils.smootherstep(rig.booksOpen, 0.3, 1)
      copy.scale.lerpVectors(shut.scale, open.scale, t)
      copy.position.lerpVectors(shut.position, open.position, t)
    }
    rim.opacity = THREE.MathUtils.damp(rim.opacity, outlineOpacity(clickable, over), 7, dt)
    rim.visible = rim.opacity > 0.01
  })

  const handlers = {
    onClick: (e: ThreeEvent<MouseEvent>) => {
      if (!clickable) return
      e.stopPropagation()
      document.body.style.cursor = ''
      setHovered(false)
      onPick()
    },
    onPointerOver: (e: ThreeEvent<PointerEvent>) => {
      if (!clickable) return
      e.stopPropagation()
      setHovered(true)
      document.body.style.cursor = 'pointer'
    },
    onPointerOut: () => {
      if (!hovered) return
      setHovered(false)
      document.body.style.cursor = ''
    },
  }

  return (
    <group scale={SCALE}>
      {nodes.map((node) => (
        <primitive key={node.uuid} object={node} {...handlers} />
      ))}
    </group>
  )
}

interface Props {
  /** The thing being inspected, or null on the overview. */
  focus: FocusId | null
  busy: boolean
  onFocus: (id: FocusId) => void
  /** Entry whose note is open. */
  selected: string | null
  onSelect: (id: string) => void
}

/** Needs a Suspense boundary (it loads the model and the lightmaps). */
export function BakedRoom({ focus, busy, onFocus, selected, onSelect }: Props) {
  const { scene } = useGLTF(MODEL, DRACO)
  const lightmaps = useTexture(LIGHTMAPS)

  const { statics, spots } = useMemo(() => {
    lightmaps.forEach((map) => {
      map.flipY = false // glTF UVs start at the top-left
      map.channel = 1 // the second UV layer
      map.colorSpace = THREE.SRGBColorSpace
      map.needsUpdate = true
    })
    const statics: THREE.Object3D[] = []
    const spots: Record<string, THREE.Object3D[]> = {}
    // Each clickable thing stamps its own stencil id, which its outline avoids.
    const masks = new Map<string, number>()
    for (const node of [...scene.children]) {
      const { group, spot, realtime } = node.userData as { group?: string; spot?: string; realtime?: number }
      const lightMap = lightmaps[Math.max(0, baked.groups.indexOf(group ?? ''))]
      if (spot && !masks.has(spot)) masks.set(spot, masks.size + 1)
      const mask = spot ? masks.get(spot)! : 0
      node.userData.mask = mask
      node.traverse((child) => {
        const mesh = child as THREE.Mesh
        if (!mesh.isMesh || mesh.userData.rim) return
        if ((mesh.material as THREE.Material).userData.no_outline) mesh.userData.noOutline = true
        mesh.material = bakedMaterial(mesh.material as THREE.MeshStandardMaterial, lightMap, Boolean(realtime))
        if (mask) maskMaterial(mesh.material, mask)
        // Glass is drawn after what is behind it.
        if (realtime) {
          mesh.renderOrder = 2
          mesh.userData.glass = true
        }
      })
      if (spot) (spots[spot] ??= []).push(node)
      else statics.push(node)
    }
    return { statics, spots }
    // useTexture hands back a new array on every render; the textures in it stay the same.
  }, [scene, ...lightmaps])

  return (
    <>
      <group scale={SCALE}>
        {statics.map((node) => (
          <primitive key={node.uuid} object={node} />
        ))}
      </group>
      {Object.entries(spots).map(([name, nodes]) => {
        const { focus: owner, entry } = NODE_SPOTS[name] ?? { focus: name as FocusId }
        // On the overview every spot can be clicked. Inside a spot with several
        // entries (the class books), each of its things picks its own entry.
        const inside = focus === owner && entry !== undefined
        return (
          <Spot
            key={name}
            nodes={nodes}
            clickable={!busy && (focus === null || inside)}
            lifted={inside && selected === entry}
            onPick={() => (inside && entry ? onSelect(entry) : onFocus(owner))}
          />
        )
      })}
    </>
  )
}
