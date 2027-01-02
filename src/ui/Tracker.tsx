import { FOCUS_IDS, SPOTS, shortName, type FocusId } from '../data/spots'
import { Envelope, Exclamation } from './Envelope'

interface Props {
  /** Ids of the entries whose notes have been opened. */
  found: ReadonlySet<string>
  /** Spots that have been opened, by their word here or by the thing itself. */
  visited: ReadonlySet<FocusId>
  total: number
  /** The spot being inspected: its entries are listed under its word. */
  focus: FocusId | null
  /** Entry whose note is open. */
  selected: string | null
  /** False while the camera is moving. */
  enabled: boolean
  /** Go to a spot, and to one of its entries if given: the same as clicking the thing. */
  onGo: (id: FocusId, entry?: string) => void
  /** Count everything as found, or, when everything is, start the count again from nothing. */
  onToggleAll: () => void
  /** Open the letter; it flies out from where the envelope is on the screen. */
  onLetter: (from: DOMRect) => void
  /** The letter has been opened, so the envelope no longer asks for attention. */
  letterRead: boolean
  /** Fade in late, as the opening's fog thins (not when the opening was skipped). */
  late: boolean
}

/**
 * Top right: how many write-ups have been opened, a button that counts them all (or none),
 * and under it one word per clickable thing, grey until it has been opened. A word does
 * what clicking its thing does; where a thing holds several write-ups, they drop down under
 * its word. Once everything is found, an envelope takes the words' place.
 */
export function Tracker({ found, visited, total, focus, selected, enabled, onGo, onToggleAll, onLetter, letterRead, late }: Props) {
  const done = found.size >= total
  return (
    <div className={`tracker ${late ? 'tracker--late' : ''}`}>
      {/* key restarts the little pop each time the number changes */}
      <span key={found.size} className="tracker__count" aria-label={`${found.size} of ${total} found`}>
        {found.size} / {total}
      </span>
      <button type="button" className={`tracker__all ${done ? 'is-on' : ''}`} aria-pressed={done} onClick={onToggleAll}>
        {done ? 'deselect all' : 'complete all'}
      </button>
      {done ? (
        <button type="button" className="tracker__mail" aria-label="Open the letter" onClick={(e) => onLetter(e.currentTarget.getBoundingClientRect())}>
          <Envelope />
          {!letterRead && <Exclamation />}
        </button>
      ) : (
        <ul className="tracker__list">
          {FOCUS_IDS.map((id) => {
            const { label, entries } = SPOTS[id]
            const several = entries.length > 1
            const lit = visited.has(id) || entries.every((e) => found.has(e.id))
            return (
              <li key={id}>
                <button
                  type="button"
                  className={`tracker__word ${lit ? 'is-lit' : ''} ${focus === id ? 'is-here' : ''}`}
                  disabled={!enabled}
                  aria-expanded={several ? focus === id : undefined}
                  onClick={() => onGo(id)}
                >
                  {label}
                </button>
                {several && focus === id && (
                  <ul className="tracker__sub">
                    {entries.map((entry) => (
                      <li key={entry.id}>
                        <button
                          type="button"
                          className={`tracker__word ${found.has(entry.id) ? 'is-lit' : ''} ${selected === entry.id ? 'is-here' : ''}`}
                          disabled={!enabled}
                          onClick={() => onGo(id, entry.id)}
                        >
                          {shortName(entry)}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}
