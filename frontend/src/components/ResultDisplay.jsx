const CATEGORY_META = {
  'IP Verification': { color: 'var(--accent-ip)', tag: 'IP' },
  'SoC Verification': { color: 'var(--accent-soc)', tag: 'SOC' },
  'MISC': { color: 'var(--accent-misc)', tag: 'MISC' },
}

function detectCategory(headerLine) {
  if (headerLine.includes('IP Verification')) return 'IP Verification'
  if (headerLine.includes('SoC Verification')) return 'SoC Verification'
  if (headerLine.includes('MISC')) return 'MISC'
  return null
}

export default function ResultDisplay({ result, onExport, exporting, onReset }) {
  if (!result) {
    return (
      <div className="result-panel result-panel--empty">
        <div className="panel-label">
          <span className="dot dot--idle" />
          OUTPUT CHANNEL
        </div>
        <div className="empty-state">
          <div className="empty-glyph">〜</div>
          <p>No trace yet. Upload a résumé and run the analysis to see extracted projects here.</p>
        </div>
      </div>
    )
  }

  const blocks = result.formatted_output.split('\n\n').filter(Boolean)

  return (
    <div className="result-panel">
      <div className="panel-label">
        <span className="dot" />
        OUTPUT CHANNEL
        <span className="panel-label-count">{result.projects.length} project{result.projects.length !== 1 ? 's' : ''}</span>
      </div>

      <div className="terminal">
        {blocks.map((block, i) => {
          const lines = block.split('\n')
          const header = lines[0]
          const category = detectCategory(header)
          const meta = category ? CATEGORY_META[category] : null
          return (
            <div
              key={i}
              className="terminal-block"
              style={{ borderLeftColor: meta ? meta.color : 'var(--hairline)' }}
            >
              <div className="terminal-header" style={{ color: meta ? meta.color : 'var(--text-muted)' }}>
                {header}
              </div>
              {lines.slice(1).filter(Boolean).map((line, j) => (
                <div key={j} className="terminal-line">
                  {line}
                </div>
              ))}
            </div>
          )
        })}
      </div>

      <div className="result-actions">
        <button className="ghost-btn" onClick={() => onExport('txt')} disabled={exporting}>
          ⬇ Export .txt
        </button>
        <button className="ghost-btn" onClick={() => onExport('docx')} disabled={exporting}>
          ⬇ Export .docx
        </button>
        <button className="ghost-btn ghost-btn--muted" onClick={onReset}>
          Start over
        </button>
      </div>
    </div>
  )
}
