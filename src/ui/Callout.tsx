/** Leader-line sizes in pixels. */
export const CALLOUT = {
  regular: { lead: 96, elbow: 46, box: 220 },
  /** Narrow screens. */
  compact: { lead: 50, elbow: 34, box: 150 },
}

interface Props {
  title: string
  /** Which side of the sticker the label sits on. */
  side: 1 | -1
  compact?: boolean
}

/**
 * Name tag with a leader line. Rendered at the sticker's projected screen
 * position: the wrapper's origin is the point the line starts from. The full
 * description lives in the sticker panel.
 */
export function Callout({ title, side, compact = false }: Props) {
  const { lead, elbow, box } = compact ? CALLOUT.compact : CALLOUT.regular
  return (
    <div
      className={`callout ${side < 0 ? 'callout--left' : ''}`}
      style={{ '--lead': `${lead}px`, '--box': `${box}px` } as React.CSSProperties}
    >
      <svg className="callout__line" width={lead} height="72" viewBox={`0 0 ${lead} 72`} aria-hidden="true">
        <polyline points={`0,72 ${elbow},8 ${lead},8`} pathLength={1} />
        <circle cx="0" cy="72" r="3.5" />
      </svg>
      <div className="callout__box">{title}</div>
    </div>
  )
}
