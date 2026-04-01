import { useEffect, useMemo, useState } from 'react'
import ParseTreeGraph from './components/ParseTreeGraph'
import PhasePanel from './components/PhasePanel'

const PHASES = [
  { id: 'lexical', label: 'Lexical' },
  { id: 'parse', label: 'Parse Tree' },
  { id: 'semantic', label: 'Semantic' },
  { id: 'ir', label: 'IR (TAC)' },
  { id: 'opt', label: 'Optimized IR' },
  { id: 'code', label: 'Codegen + Run' },
]

const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'

const DEFAULT_TEXT = `sthapayati a = 5
sthapayati b = 2.5
sthapayati c = a + b
prakashaya c`

export default function App() {
  const [examples, setExamples] = useState({})
  const [selectedExample, setSelectedExample] = useState('')
  const [source, setSource] = useState(DEFAULT_TEXT)
  const [activePhase, setActivePhase] = useState('lexical')
  const [pipeline, setPipeline] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    async function loadExamples() {
      try {
        const resp = await fetch(`${API_BASE}/api/examples`)
        const data = await resp.json()
        setExamples(data.examples || {})
        const first = Object.keys(data.examples || {})[0]
        if (first) {
          setSelectedExample(first)
          setSource(data.examples[first])
        }
      } catch (err) {
        setError('Could not load examples from backend.')
      }
    }
    loadExamples()
  }, [])

  async function runCompiler() {
    setLoading(true)
    setError('')
    try {
      const resp = await fetch(`${API_BASE}/api/compile`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.ok) {
        throw new Error(data.detail || 'Compilation failed')
      }
      setPipeline(data.pipeline)
    } catch (err) {
      setPipeline(null)
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  function onExampleChange(name) {
    setSelectedExample(name)
    if (examples[name]) setSource(examples[name])
  }

  const mainContent = useMemo(() => {
    if (!pipeline) return null

    if (activePhase === 'lexical') {
      const tokenLines = pipeline.lexical.map((t) => `${t.kind}(${t.value}) @ ${t.line}:${t.col}`)
      const tokenCounts = pipeline.lexical.reduce((acc, token) => {
        acc[token.kind] = (acc[token.kind] || 0) + 1
        return acc
      }, {})
      const tokenCountRows = Object.entries(tokenCounts).sort(([a], [b]) => a.localeCompare(b))

      return (
        <div className="lexical-view">
          <PhasePanel title="Lexical Tokens" lines={tokenLines} />
          <section className="phase-panel token-counts-panel">
            <h3>Token Type Counts</h3>
            <div className="token-table-wrap">
              <table className="token-table">
                <thead>
                  <tr>
                    <th>Token Type</th>
                    <th>Count</th>
                  </tr>
                </thead>
                <tbody>
                  {tokenCountRows.map(([kind, count]) => (
                    <tr key={kind}>
                      <td>{kind}</td>
                      <td>{count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )
    }
    if (activePhase === 'parse') {
      return (
        <div className="graph-container">
          <ParseTreeGraph tree={pipeline.parseTree} />
        </div>
      )
    }
    if (activePhase === 'semantic') {
      return (
        <div className="phase-panels">
          <PhasePanel title="Type Symbols" lines={pipeline.semantic.symbols} language="json" />
          <PhasePanel title="Promotion Logs" lines={pipeline.semantic.conversionLogs} />
        </div>
      )
    }
    if (activePhase === 'ir') {
      return <PhasePanel title="Three Address Code" lines={pipeline.ir} />
    }
    if (activePhase === 'opt') {
      return <PhasePanel title="Optimized TAC" lines={pipeline.optimizedIr} />
    }
    if (activePhase === 'code') {
      return <PhasePanel title="Pseudo Assembly" lines={pipeline.finalCode} />
    }
    return null
  }, [pipeline, activePhase])

  return (
    <main className="app-shell">
      <div className="ambient ambient-a" />
      <div className="ambient ambient-b" />

      <header className="hero">
        <h1>ShudLang Visualizer</h1>
        <p>Interactive compiler lab for lexical analysis, parse trees, semantic promotion, IR, optimization, and codegen.</p>
      </header>

      <section className="controls card">
        <div className="row">
          <label>
            Example Program
            <select value={selectedExample} onChange={(e) => onExampleChange(e.target.value)}>
              {Object.keys(examples).map((key) => (
                <option key={key} value={key}>{key}</option>
              ))}
            </select>
          </label>
          <button className="btn ghost" onClick={() => setSource(DEFAULT_TEXT)}>Reset</button>
          <button className="btn primary" onClick={runCompiler} disabled={loading}>{loading ? 'Compiling...' : 'Compile + Visualize'}</button>
        </div>

        <textarea
          className="editor"
          value={source}
          onChange={(e) => setSource(e.target.value)}
          spellCheck={false}
        />

        <div className="phase-controls">
          {PHASES.map((phase) => (
            <button
              key={phase.id}
              className={`phase-btn ${activePhase === phase.id ? 'active' : ''}`}
              onClick={() => setActivePhase(phase.id)}
            >
              {phase.label}
            </button>
          ))}
        </div>
      </section>

      {error && <section className="error card">{error}</section>}

      <section className="result-layout">
        <div className="result-main card">
          <div className="result-head">
            <h2>Phase: {PHASES.find((p) => p.id === activePhase)?.label}</h2>
            <span>Conversions: {pipeline?.stats?.conversions ?? '-'}</span>
          </div>
          {mainContent || <p className="muted">Run compilation to see phase output.</p>}
        </div>
        <aside className="result-sidebar card">
          <h3>Program Output</h3>
          {pipeline?.output && pipeline.output.length > 0 ? (
            <pre className="code code-txt">{pipeline.output.join('\n')}</pre>
          ) : (
            <p className="muted">No output yet.</p>
          )}
        </aside>
      </section>
    </main>
  )
}