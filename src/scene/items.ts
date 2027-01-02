import type { ThreeEvent } from '@react-three/fiber'

/** Props every inspectable object on the table takes. */
export interface ItemProps {
  /** This object is the one being inspected and its stickers respond to the pointer. */
  interactive: boolean
  /** On the overview, clicking the object starts inspecting it. */
  clickable: boolean
  onFocus: () => void
  /** Id of the sticker picked in the panel, if any. */
  selected: string | null
  /** Fade every sticker except the selected one ("Display all" is off). */
  dimOthers: boolean
  onSelect: (id: string) => void
}

/** The sticker-related props an object passes on to each of its stickers. */
export function stickerProps(item: ItemProps, id: string) {
  return {
    interactive: item.interactive,
    selected: item.interactive && item.selected === id,
    dimmed: item.interactive && item.dimOthers && item.selected !== id,
    onSelect: () => item.onSelect(id),
  }
}

/** Group handlers that make an object clickable on the overview. */
export function pickHandlers(clickable: boolean, onFocus: () => void) {
  return {
    onClick: (e: ThreeEvent<MouseEvent>) => {
      if (!clickable) return
      e.stopPropagation()
      document.body.style.cursor = ''
      onFocus()
    },
    onPointerOver: (e: ThreeEvent<PointerEvent>) => {
      if (!clickable) return
      e.stopPropagation()
      document.body.style.cursor = 'pointer'
    },
    onPointerOut: () => {
      if (clickable) document.body.style.cursor = ''
    },
  }
}
