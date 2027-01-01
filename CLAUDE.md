# Personal Website

Justin Li's portfolio. The opening scene is a small oak table outdoors (a temporary nature backdrop) holding three objects, each covered in stickers that stand for things Justin has done: a laptop (projects), an iPad (school) and a water bottle (hobbies). The screens power on; clicking the laptop or iPad closes its lid and moves the camera to a bird's-eye view of the stickers on its back; clicking the bottle lifts it to the camera, where scrolling spins it. While an object is inspected, a panel in the top-right corner lists its stickers; picking one opens its description (or its actual paper or poster). More objects and scenes will be added over time.

## Workflow

- Never work on `main`. Create a branch named `justinli/<feature>/<subfeature>` (for example `justinli/landing/ipad-scene`) before the first edit.
- Justin opens pull requests himself. Do not run `gh pr create`.
- Commit or push only when asked.

## Commands

Node is installed on Windows only, not in WSL. From a WSL shell, run npm through `cmd.exe`:

```bash
cmd.exe /c "npm install"
cmd.exe /c "npm run dev"        # dev server on http://localhost:5173
cmd.exe /c "npm run build"      # type-check, then production build to dist/
cmd.exe /c "npm run typecheck"
```

The repo lives inside OneDrive, which also syncs `node_modules`. If installs are slow or hit file-lock errors, that is the likely cause.

## Stack

Vite + React 19 + TypeScript. three.js through React Three Fiber v9 and drei v10 (stable WebGL line; do not move to the R3F v10 / WebGPU alphas). GSAP for sequenced animation.

## Layout

- `src/App.tsx`: which object is being inspected (`focus`), whether a transition is playing (`busy`), the picked sticker (`selected`), the "Display all" toggle, the GSAP timelines (intro, inspect, back) and the scroll-to-spin listener.
- `src/scene/rig.ts`: the mutable `rig` object (lid angles, screen power, bottle lift and spin, camera pose), object positions and turns (`ITEMS`) and camera `POSES`.
- `src/scene/Scene.tsx`: canvas, light, backdrop (`BACKDROP` switches between the temporary `nature` panorama and the original foggy white `room`), table, halos, camera rig.
- `src/scene/Tablet.tsx`, `Laptop.tsx`, `Bottle.tsx`: the three objects, all built from code. They share `ItemProps` from `items.ts`.
- `src/scene/Keys.tsx`: keyboards (one instanced mesh for keys, one texture for legends) and the key layouts.
- `src/scene/Screen.tsx`: a lit display, two canvas textures drawn once and faded by material.
- `src/scene/Sticker.tsx`: flat and bottle-wrapped stickers; hovering or selecting one shows a name tag with a leader line (`src/ui/Callout.tsx`).
- `src/ui/StickerPanel.tsx`: the top-right sticker list with "Display all". `src/ui/DocumentViewer.tsx`: full-screen viewer for a paper or poster.
- `src/data/stickers.ts`: sticker lists per object, with titles, descriptions, links and documents. Descriptions are Justin's own words from `reference/stickers.pdf`; a description may be a string (paragraph) or an array (bullets).
- `public/stickers/`, `public/docs/` (paper, poster and their previews), `public/hdri/`, `public/textures/`: shipped assets.
- `src/scene/geometry.ts`: iPad dimensions (`DIM`, 1 unit = 10 cm) and rounded-slab helpers.
- `reference/`: source material, never shipped. `photos/` (the real iPad), `stickers.pdf` (sticker list and descriptions), `projects/` (original paper PDF and poster PPTX).

## Conventions

- Animation goes through `rig`: GSAP tweens its fields and components read them in `useFrame`. Do not animate with React state.
- Each physical object is its own component under `src/scene/`. Content (stickers, text) lives in data, not in scene code.
- Lid coordinates (iPad and laptop): the hinge is the local z = 0 line; the lid lies flat over the keyboard when its rig angle is 0, so the back (with stickers) faces up when closed. The closed camera looks down from behind the hinge so stickers read upright.
- Keep per-frame work cheap: no per-frame texture uploads or extra render passes (drei `ContactShadows` was removed for this reason), and instance repeated meshes such as the keys.
- Assets must be local or CC0. The wood texture is Poly Haven `oak_veneer_01` and the backdrop is Poly Haven `lilienstein` (both CC0). No runtime CDN fetches.
- drei `Html` rendered nothing when placed directly in the bottle group, so fixed screen-space labels (the SCROLL cue) are plain DOM in `App.tsx` instead.
- To add a paper or poster: put the PDF and a preview JPG in `public/docs/` and set the sticker's `document` field. The poster PDF was exported from the PPTX with PowerPoint.

## Checking visual changes

URL parameters skip the animation: `?phase=open` (overview), `?focus=ipad|laptop|bottle`, `?select=<sticker id>`, `?all=0` (Display all off), and any `rig` field (for example `?phase=open&ipadLid=1&azimuth=2.2`).

With the dev server running (Justin often has his own on port 5173; reuse it and never kill it), headless Chrome can take a screenshot:

```bash
"/mnt/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --use-angle=swiftshader \
  --enable-unsafe-swiftshader --window-size=1440,810 --virtual-time-budget=6000 \
  --screenshot="C:\\Users\\justi\\AppData\\Local\\Temp\\shot.png" "http://localhost:5173/?focus=ipad&select=stat110"
```

In these screenshots the canvas stops short of the right and bottom edges. That is a headless artifact, not a layout bug.
