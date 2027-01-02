# Personal Website

Justin Li's portfolio. The scene is his dorm room, modelled on `reference/photos/dorm-room.HEIC`: a bookshelf on the left, an oak desk right of it, and THE WALL above them. The opening view is zoomed in and filled edge to edge: the row of books is its top-left corner, the violin case its bottom-left, the frisbee its top-right; the lower edges of the posters peek into the top of the frame, and the rest of them shows in close-ups and on narrower screens. Things Justin has done are objects in the room. Each clickable object has a white outline; clicking one moves the camera in and slaps a handwritten sticky note onto the screen with its write-up (BACK peels it off). A count in the top-right corner (for example `3 / 17`) shows the write-ups found so far and starts from 0 on every load. Under it is one word per clickable thing (laptop, books, plaque, goggles, case, pennant, medal, frisbee, bottle), grey until that thing has been opened; clicking a word does what clicking the thing does, and for the laptop and the books the word drops down into their entries (Track Insights, Qwen, Stat 110 and so on). The small blue-outlined `complete all` button above the words counts everything as found; it then turns solid blue and reads `deselect all`, which starts the count again from 0. Once everything is found, an envelope with a hopping exclamation mark takes the words' place; clicking it flies it to the middle of the screen, where it opens into Justin's letter to the visitor. Nothing on the site calls the letter a "self-introduction". The site opens on a START page: the fog held still so that only the laptop (its screen reading Projects) shows, with a START box under it; pressing it plays the opening.

| Spot id | Object | Stands for |
| --- | --- | --- |
| `laptop` | laptop on the desk, faint CLICK above it | projects: stickers on the lid (Track Insights, CREL, BU RISE, mech interp paper, GitHub, IU internship, LinkedIn). The lid folds down and the camera rises to a bird's-eye view; click a sticker for its note. |
| `classes` | the row of books on top of the shelf | Stat 110, Chinese Bx, Multivariable Calculus: the books either side part and those three turn face-out (click one for its note) |
| `pennant` | Harvard 2030 pennant | Harvard |
| `medal` | Cambridge Half Marathon medal | track |
| `bottle` | black water bottle with the HDAG logo | HDAG |
| `frisbee` | white disc on the wall with the Red Line crest | Harvard Red Line (ultimate) |
| `violin` | violin case on the lower shelf (only its scroll end is in the opening view; its close-up shows all of it) | music |
| `plaque` | glass IU Health plaque on the shelf with the vitamins | hospital volunteering |
| `goggles` | swim goggles on a swim cap, right of the violin case | swim |

Everything else (prints, posters, plants, jars, clock, other books, the computer setup from `reference/photos/desk-setup.HEIC` (a switched-off monitor right of the laptop, which the opening view cuts off, a white mechanical keyboard in front of it, a blue mouse and the cables between them), the desk lamp in the desk's back-right corner, the printed draft, pencil holders, sticky notes and tape, the mug, calendar, notebook, a black sports watch lying face up with its straps laid out, whose face shows the current time, and other desk things grouped around the setup, the trailing plants at either end of the shelf top, colognes and other shelf things, teas and coffee, running shoes, the coat stand with a red parka right of the desk) is decoration. Much of it is outside the opening view on purpose: it fills the close-ups. Justin adds and changes things one at a time.

Version 1 (laptop, iPad and bottle on an outdoor table) is the tag `v1-table-scene`.

## How the room is made

The room is modelled, lit and baked in Blender by the Python scripts in `blender/` (see `blender/README.md`), the way poly.app does it: lighting is computed once offline and stored in textures, so the browser only multiplies colour by baked light and adds a glossy reflection on top.

- `blender/parts/*.py` build the objects; `blender/build.py` assembles and lights the room (golden hour: `SUN_WINDOW` is a low sun through a paned window, one narrow area light per pane, over a warm room light and a warm desk lamp); `blender/bake.py` bakes one lightmap per group (`shell`, `furniture`, `objects`) and writes `public/models/room.glb` (Draco-compressed, colour textures inside), `public/models/lm_<group>.webp` and `src/scene/baked.json` (lightmap brightness, and the bounding box of every clickable thing).
- To change the room: edit a part, then run `blender/bake.py` (a few minutes). Preview one part with `blender/preview.py`. Blender 5.3 is installed at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`; run it from the repo root with repo-relative script paths, and give any output path as an absolute Windows path (a relative one lands in `C:\blender`).
- Only the laptop is drawn live (`Laptop.tsx`), because its lid moves. Live lights in `Scene.tsx` light only it (on the baked room they add reflections, never light: see `GLOSS` in `BakedRoom.tsx`); its shadow falls on an invisible shadow-catching plane over the desk. A closed-laptop stand-in in `build.py` bakes its contact shadow.
- Textures drawn by `blender/tools/*.py` need Python with Pillow (not installed on this machine outside Claude's scratch environment).

## Workflow

- Never work on `main`. Create a branch named `justinli/<feature>/<subfeature>` (for example `justinli/landing/ipad-scene`) before the first edit.
- Justin opens pull requests himself. Do not run `gh pr create`.
- Commit or push only when asked.
- `main` is the default branch and what GitHub Pages serves (https://justins-li.github.io/Personal-Website/): `.github/workflows/pages.yml` builds the site and deploys `dist/` on every push to `main`.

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

- `src/App.tsx`: which spot is being inspected (`focus`), whether a transition is playing (`busy`), the entry whose note is open (`selected`), the entries found and the spots visited so far (not stored: both start empty on every load), the loading gate (`ready`), the START page (`started`), the letter (`letter`) and the GSAP timelines (opening, inspect, back).
- `src/data/letter.ts`: Justin's letter, in his own words. `src/data/stickers.ts`: every write-up (title, description, links, documents). Descriptions are Justin's own words from `reference/stickers.pdf`. `src/data/spots.ts`: the clickable spots (`FocusId`, `SPOTS`, in the order the tracker lists them, each with its one-word `label`) and which entries each shows; `shortName()` is an entry's name in the tracker's drop-down; `ENTRIES` is what the tracker counts.
- `src/scene/Scene.tsx`: canvas, camera rig, the laptop's live lights. `src/scene/BakedRoom.tsx`: loads the GLB and lightmaps, swaps every material for a colour x lightmap one with a polish (`GLOSS`: reflections of the environment and the live lights, dimmed where the baked light is dim), and makes the spot objects clickable. `src/scene/spots.ts`: spot boxes from `baked.json` and the mapping from Blender spot names to focus and entry. `src/scene/outline.ts`: the white outline around a clickable thing (an enlarged inside-out copy of its mesh). `src/scene/watchFace.ts`: the watch's display, a small canvas texture redrawn when the minute changes.
- `src/scene/rig.ts`: the mutable `rig` object (lid angle, screen power, camera pose), `LAPTOP_AT` and camera `POSES` (built from the baked boxes by `closeUp()`).
- `src/scene/Laptop.tsx`, `Keys.tsx`, `Screen.tsx`, `Sticker.tsx`, `items.ts`, `geometry.ts`, `ClickCue.tsx`: the live laptop, its keyboard, screen and lid stickers, and the CLICK word. `src/scene/Fog.tsx`: the opening fog, one screen-filling sheet that is clear around the laptop and lifts outward as `rig.fog` goes from 1 to 0; `rig.fogHold` (1 on the START page) draws the clear patch in tight around the laptop, and the fog tells the page where that patch is (`--glow-x`, `--glow-y`) so the START box can sit under it.
- `src/ui/StickyNote.tsx`, `Tracker.tsx` (count, `complete all` / `deselect all`, the words, and the envelope once everything is found), `Envelope.tsx` (the small envelope and its exclamation mark), `Letter.tsx` (the envelope opening into the letter, a GSAP timeline), `StartGate.tsx` (the START box), `Loader.tsx`, `DocumentViewer.tsx`, `Callout.tsx` (name tag on a hovered laptop sticker).
- `public/models/` (baked room), `public/draco/` (Draco decoder, copied from three.js), `public/fonts/` (Patrick Hand, SIL OFL), `public/stickers/`, `public/docs/`, `public/wall/` (public-domain botanical prints; sources in its `CREDITS.md`), `public/textures/`.
- `reference/`: source material, git-ignored and never shipped.

## Conventions

- The opening: the page waits at `POSES.intro` (the whole room, far back, in fog, `rig.fogHold` 1) until START is pressed; then one tween in `App.tsx` brings the camera to `POSES.overview` and `rig.fog` to 0, so the zoom and the fog end together on the opening frame.
- Animation goes through `rig`: GSAP tweens its fields and components read them in `useFrame`. Do not animate with React state.
- Content (write-ups) lives in `src/data/`, not in scene code or Blender scripts.
- A spot that moves when opened (the books) is marked in its part with `kit.opens(obj, dx, dy, turn)`; the bake lights it in that pose and the site moves it with `rig.booksOpen`.
- Outlines are masked with the stencil buffer (`outline.ts`): each baked spot stamps an id and its outline skips those pixels, so the canvas is created with `stencil: true`. A material marked `no_outline` in Blender (the bookends) gets no outline.
- To add a clickable thing: model it in a Blender part with `spot="<id>"`, bake, then add the id and its entries to `src/data/spots.ts` and a pose to `POSES`. Its outline, click handling and camera target need nothing more.
- Baked materials are non-metallic flat colours or images (the bake stores diffuse light only). Glass is the exception: marked `realtime` in Blender and shaded live. A material marked `live` in Blender (`m["live"] = "watch"`) is swapped in `BakedRoom.tsx` for one the site draws itself (the watch's clock face).
- Laptop lid coordinates: the hinge is the local z = 0 line; the lid lies flat over the keyboard when its rig angle is 0, so its back (with stickers) faces up when closed. The camera looks straight down from the front of the desk, so the stickers are turned half a turn in `Laptop.tsx` to read upright from there.
- Keep per-frame work cheap: no per-frame texture uploads, no extra render passes (so no transmission materials, no postprocessing), one small live shadow map.
- A file in `public/` is addressed through `asset()` (`src/asset.ts`), never by a bare path from the domain's root such as `'/models/room.glb'`: the site is served under `/Personal-Website/` on GitHub Pages, and Vite's `base` is relative (`./`) so the same build works there and at a root. URLs inside CSS are rewritten by Vite.
- Assets must be local, the owner's, or public domain / CC0 / OFL. No runtime CDN fetches (so no drei `Text`; the Draco decoder is served from `public/draco/`).
- Do not reproduce third-party characters or logos beyond the sticker images Justin supplied: the bottle has no maker's mark. The exceptions Justin asked for: the Harvard seal on the pennant (drawn by `blender/tools/make_wall_art.py` to match his photo) and the two posters made from images he supplied (an album cover and a Snoopy poster; sources in `reference/wall/`), and the artwork on his phone case, cut from his photo of it by `blender/tools/make_phone.py` (the case maker's wordmark is left off). Colognes, shoes, the watch, the monitor, the keyboard and packaging follow real products' shapes and colours but carry no brand marks.
- The canvas uses three.js's neutral tone mapping (`GL` in `Scene.tsx`). The default (ACES) bleaches the baked sun patches from gold to cream.
- Keep the camera `near` at 1 or more: at 0.1 the laptop screen z-fights with its glass from the overview distance.
- To add a paper or poster: put the PDF and a preview JPG in `public/docs/` and set the entry's `document` field.

## Checking visual changes

URL parameters skip the START page and the animation (no parameters shows the START page): `?phase=open` (overview), `?focus=<spot id>`, `?select=<entry id>`, `?found=all` (everything counted as found), `?letter=<0 to 1>` (the letter, held at that point of its opening animation; headless Chrome does not advance GSAP tweens), and any `rig` field (for example `?phase=open&laptopLid=1&azimuth=2.2`).

With the dev server running (Justin often has his own on port 5173; reuse it and never kill it), headless Chrome can take a screenshot:

```bash
"/mnt/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --use-angle=swiftshader \
  --enable-unsafe-swiftshader --window-size=1440,810 --virtual-time-budget=6000 \
  --screenshot="C:\\Users\\justi\\AppData\\Local\\Temp\\shot.png" "http://localhost:5173/?focus=laptop&select=burise"
```

In these screenshots the canvas stops short of the right and bottom edges. That is a headless artifact, not a layout bug.
