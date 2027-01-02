import { bottleStickers, ipadStickers, laptopStickers, type StickerData } from './stickers'

/**
 * Everything in the room that can be clicked. Each spot has one or more
 * entries (the write-ups in stickers.ts); an entry is shown on a sticky note.
 */
export type FocusId = 'laptop' | 'classes' | 'pennant' | 'medal' | 'bottle' | 'frisbee' | 'violin' | 'plaque' | 'goggles'

const all: StickerData[] = [...ipadStickers, ...laptopStickers, ...bottleStickers]
const pick = (...ids: string[]) => ids.map((id) => all.find((s) => s.id === id)!)

/** The spots in the order the tracker lists them, each with the one word it is listed under. */
export const SPOTS: Record<FocusId, { label: string; entries: StickerData[] }> = {
  laptop: { label: 'laptop', entries: laptopStickers },
  classes: { label: 'books', entries: pick('stat110', 'chinesebx', 'multivar') },
  plaque: { label: 'plaque', entries: pick('iuhealth') },
  goggles: { label: 'goggles', entries: pick('swim') },
  violin: { label: 'case', entries: pick('music') },
  pennant: { label: 'pennant', entries: pick('harvard') },
  medal: { label: 'medal', entries: pick('track') },
  frisbee: { label: 'frisbee', entries: pick('ultimate') },
  bottle: { label: 'bottle', entries: pick('hdag') },
}

/** What the tracker calls the entries of a spot that has several: shorter than their titles. */
const SHORT: Record<string, string> = {
  trackinsights: 'Track Insights',
  crel: 'CREL',
  mechinterp: 'Qwen',
  burise: 'BU RISE',
  github: 'GitHub',
  linkedin: 'LinkedIn',
  iu: 'IU Biostatistics',
  stat110: 'Stat 110',
  chinesebx: 'Chinese Bx',
  multivar: 'Multivariable',
}
export const shortName = (entry: StickerData) => SHORT[entry.id] ?? entry.title

export const FOCUS_IDS = Object.keys(SPOTS) as FocusId[]

/** Every entry a visitor can find; the tracker counts how many they have opened. */
export const ENTRIES: StickerData[] = FOCUS_IDS.flatMap((id) => SPOTS[id].entries)

export const entryById = (id: string | null) => ENTRIES.find((e) => e.id === id) ?? null
