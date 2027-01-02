import { useEffect } from 'react'
import type { StickerDocument } from '../data/stickers'

/** Full-screen viewer for a sticker's paper or poster. */
export function DocumentViewer({ doc, onClose }: { doc: StickerDocument; onClose: () => void }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <div className="viewer" role="dialog" aria-modal="true" aria-label={doc.title} onClick={onClose}>
      <div className="viewer__frame" onClick={(e) => e.stopPropagation()}>
        <header className="viewer__bar">
          <h2>{doc.title}</h2>
          <a href={doc.file} target="_blank" rel="noreferrer">
            Open in new tab ↗
          </a>
          <button type="button" onClick={onClose} autoFocus>
            Close
          </button>
        </header>
        {doc.image ? (
          <div className="viewer__scroll">
            <img src={doc.image} alt={doc.title} />
          </div>
        ) : (
          <iframe src={doc.file} title={doc.title} />
        )}
      </div>
    </div>
  )
}
