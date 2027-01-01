import type { StickerData, StickerDocument } from '../data/stickers'

interface Props {
  label: string
  stickers: StickerData[]
  /** Id of the sticker whose description is open. */
  selected: string | null
  /** When on, picking a sticker does not fade the others. */
  displayAll: boolean
  onSelect: (id: string | null) => void
  onDisplayAll: (on: boolean) => void
  onOpenDocument: (doc: StickerDocument) => void
}

function Body({ sticker, onOpenDocument }: { sticker: StickerData; onOpenDocument: Props['onOpenDocument'] }) {
  const { description, links, document: doc } = sticker
  return (
    <div className="panel__body">
      {/* A sticker with a paper or poster shows the real thing instead of a description. */}
      {doc && (
        <button type="button" className="panel__doc" onClick={() => onOpenDocument(doc)}>
          <img src={doc.preview} alt="" />
          <span>{doc.action} ⤢</span>
        </button>
      )}
      {Array.isArray(description)
        ? description.length > 0 && (
            <ul>
              {description.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          )
        : description && <p>{description}</p>}
      {links?.map((link) => (
        <a key={link.url} href={link.url} target="_blank" rel="noreferrer">
          {link.label} ↗
        </a>
      ))}
    </div>
  )
}

/** Top-right list of the inspected object's stickers. */
export function StickerPanel({ label, stickers, selected, displayAll, onSelect, onDisplayAll, onOpenDocument }: Props) {
  return (
    <aside className="panel" aria-label={label}>
      <p className="panel__label">{label}</p>
      <button
        type="button"
        className="panel__all"
        role="checkbox"
        aria-checked={displayAll}
        onClick={() => onDisplayAll(!displayAll)}
      >
        <span className="panel__check" aria-hidden="true" />
        Display all
      </button>
      <ul className="panel__list">
        {stickers.map((s) => {
          const open = selected === s.id
          return (
            <li key={s.id}>
              <button
                type="button"
                className={`panel__item ${open ? 'is-selected' : ''}`}
                aria-expanded={open}
                onClick={() => onSelect(open ? null : s.id)}
              >
                {s.title}
              </button>
              {open && <Body sticker={s} onOpenDocument={onOpenDocument} />}
            </li>
          )
        })}
      </ul>
    </aside>
  )
}
