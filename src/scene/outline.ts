/**
 * The white outline around a clickable thing. It is a copy of the thing's own
 * mesh, slightly enlarged and drawn inside-out in flat white, so only a rim
 * shows around the silhouette. No extra render pass.
 *
 * A thing whose materials carry `maskMaterial(id)` also stamps its pixels in
 * the stencil buffer, and its outline skips them. That keeps the copy off the
 * thing itself where the inside-out trick alone fails: thin shells seen at an
 * angle (a book cover), or a thing that has turned.
 */
import * as THREE from 'three'

/** Makes a material stamp stencil `id` (1 to 255) wherever it is drawn. */
export function maskMaterial(material: THREE.Material, id: number) {
  material.stencilWrite = true
  material.stencilRef = id
  material.stencilFunc = THREE.AlwaysStencilFunc
  material.stencilZPass = THREE.ReplaceStencilOp
}

/**
 * `lying` is for things lying flat on a surface: their rim must win against the surface they rest on.
 * `mask` is the stencil id of the thing outlined, if its materials stamp one.
 */
export function outlineMaterial(lying = false, mask = 0) {
  return new THREE.MeshBasicMaterial({
    // Only where the thing itself was not drawn.
    stencilWrite: mask > 0,
    stencilRef: mask,
    stencilFunc: THREE.NotEqualStencilFunc,
    color: '#ffffff',
    side: THREE.BackSide,
    transparent: true,
    opacity: 0,
    toneMapped: false,
    polygonOffset: lying,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  })
}

/**
 * How to scale and shift a copy of a mesh so it is `width` bigger on every
 * side, except along `keep`. The copy must not grow toward the viewer: its
 * hidden and inner faces would come out in front of the thing itself and
 * paint it white. So `keep` is the axis the thing is looked at along: depth
 * for something standing up, height for something lying flat.
 */
export function outlineTransform(box: THREE.Box3, width: number, keep: 'x' | 'y' | 'z') {
  const size = box.getSize(new THREE.Vector3())
  const centre = box.getCenter(new THREE.Vector3())
  const grow = (axis: 'x' | 'y' | 'z') => (axis === keep || size[axis] === 0 ? 1 : (size[axis] + width * 2) / size[axis])
  const scale = new THREE.Vector3(grow('x'), grow('y'), grow('z'))
  // Scaling happens about the origin; this keeps the copy centred on the mesh.
  const position = new THREE.Vector3(centre.x * (1 - scale.x), centre.y * (1 - scale.y), centre.z * (1 - scale.z))
  return { scale, position }
}

/** Outline opacity: steady while the thing can be clicked, full under the pointer. */
export function outlineOpacity(visible: boolean, strong: boolean) {
  return !visible ? 0 : strong ? 1 : 0.8
}
