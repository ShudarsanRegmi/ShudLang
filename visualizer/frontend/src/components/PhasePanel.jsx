export default function PhasePanel({ title, lines, language = 'txt' }) {
  const renderBody = () => {
    if (!lines) return <p className="muted">No data yet.</p>
    if (Array.isArray(lines)) {
      if (lines.length === 0) return <p className="muted">No lines available.</p>
      return (
        <pre className={`code code-${language}`}>
          {lines.join('\n')}
        </pre>
      )
    }
    if (typeof lines === 'object') {
      return <pre className={`code code-${language}`}>{JSON.stringify(lines, null, 2)}</pre>
    }
    return <pre className={`code code-${language}`}>{String(lines)}</pre>
  }

  return (
    <section className="phase-panel">
      <h3>{title}</h3>
      {renderBody()}
    </section>
  )
}
