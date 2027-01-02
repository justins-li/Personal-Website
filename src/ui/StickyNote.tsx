import { useCallback, useEffect, useState } from 'react'
import type { StickerDocument } from '../data/stickers'

/** What a note can show. Entries from stickers.ts fit this shape. */
export interface NoteContent {
  id: string
  title: string
  description?: string | string[]
  links?: { label: string; url: string }[]
  document?: StickerDocument
}

interface Props {
  note: NoteContent
  /** Called once the note has been peeled off. */
  onBack: () => void
  onOpenDocument: (doc: StickerDocument) => void
  /** While a document is open it owns the Escape key. */
  paused?: boolean
}

/** How long the peel-off animation runs, in ms (matches .note.is-leaving in styles.css). */
const PEEL_MS = 240

/**
 * A sticky note slapped onto the thing being inspected, in handwriting. BACK
 * peels it off.
 */
export function StickyNote({ note, onBack, onOpenDocument, paused }: Props) {
  const [leaving, setLeaving] = useState(false)

  const peel = useCallback(() => {
    if (leaving) return
    setLeaving(true)
    window.setTimeout(onBack, PEEL_MS)
  }, [leaving, onBack])

  useEffect(() => {
    if (paused) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') peel()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [peel, paused])

  const { description, links, document: doc } = note
  return (
    <aside className={`note ${leaving ? 'is-leaving' : ''}`} aria-label={note.title}>
      <div className="note__paper">
        <h2>{note.title}</h2>
        {/* A paper or poster is shown as the real thing rather than described. */}
        {doc && (
          <button type="button" className="note__doc" onClick={() => onOpenDocument(doc)}>
            <img src={doc.preview} alt="" />
            <span>{doc.action} ⤢</span>
          </button>
        )}
        {Array.isArray(description) ? (
          <ul>
            {description.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        ) : (
          description && <p>{description}</p>
        )}
        {links?.map((link) => (
          <a key={link.url} href={link.url} target="_blank" rel="noreferrer">
            {link.label} ↗
          </a>
        ))}
        <button type="button" className="note__back" onClick={peel}>
          Back
        </button>
      </div>
    </aside>
  )
}
