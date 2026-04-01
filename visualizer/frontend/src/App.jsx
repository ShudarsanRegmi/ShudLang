import { useEffect, useMemo, useState } from 'react'
import ParseTreeGraph from './components/ParseTreeGraph'
import PhasePanel from './components/PhasePanel'

const PHASES = [
  { id: 'lexical', label: 'Lexical' },
  { id: 'parse', label: 'Parse Tree' },
  { id: 'symbols', label: 'Symbols' },
  { id: 'conversions', label: 'Conversions' },
  { id: 'ir', label: 'IR (TAC)' },
  { id: 'opt', label: 'Optimized IR' },
  { id: 'asm', label: 'Assembly' },
  { id: 'c', label: 'C Code' },
  { id: 'c_pre', label: 'C Preprocessed' },
  { id: 'x86', label: 'x86-64 (-O0)' },
  { id: 'x86_o2', label: 'x86-64 (-O2)' },
  { id: 'x86_o3', label: 'x86-64 (-O3)' },
  { id: 'obj', label: 'Object (Hex)' },
  { id: 'symbols_obj', label: 'Symbols' },
  { id: 'output', label: 'Output' },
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
      return <PhasePanel title="Lexical Tokens" lines={pipeline.lexical.map((t) => `${t.kind}(${t.value}) @ ${t.line}:${t.col}`)} />
    }
    if (activePhase === 'parse') {
      return (
        <div className="graph-container">
          <ParseTreeGraph tree={pipeline.parseTree} />
        </div>
      )
    }
    if (activePhase === 'symbols') {
      const symbols = Object.entries(pipeline.semantic.symbols || {}).map(([name, type]) => `${name}: ${type}`)
      return <PhasePanel title="Type Symbol Table" lines={symbols} />
    }
    if (activePhase === 'conversions') {
      const conversionData = [
        `Total Conversions: ${pipeline.semantic.conversions}`,
        '',
        ...pipeline.semantic.conversionLogs
      ]
      return <PhasePanel title="Type Promotions" lines={conversionData} />
    }
    if (activePhase === 'ir') {
      return <PhasePanel title="Three Address Code (TAC)" lines={pipeline.ir} />
    }
    if (activePhase === 'opt') {
      return <PhasePanel title="Optimized TAC" lines={pipeline.optimizedIr} />
    }
    if (activePhase === 'asm') {
      return <PhasePanel title="Pseudo-Assembly (Legacy)" lines={pipeline.finalCode} />
    }
    if (activePhase === 'c') {
      return <PhasePanel title="Generated C Code" lines={pipeline.c} language="c" />
    }
    if (activePhase === 'c_pre') {
      // Filter out line markers from preprocessed output
      const filtered = pipeline.c_preprocessed.filter(line => !line.startsWith('#')).slice(0, 100)
      return <PhasePanel title="Preprocessed C (macro-expanded)" lines={filtered} language="c" />
    }
    if (activePhase === 'x86') {
      return <PhasePanel title="x86-64 Assembly (-O0 no optimization)" lines={pipeline.gcc_asm} language="asm" />
    }
    if (activePhase === 'x86_o2') {
      return <PhasePanel title="x86-64 Assembly (-O2 optimize)" lines={pipeline.gcc_asm_o2} language="asm" />
    }
    if (activePhase === 'x86_o3') {
      return <PhasePanel title="x86-64 Assembly (-O3 aggressive)" lines={pipeline.gcc_asm_o3} language="asm" />
    }
    if (activePhase === 'obj') {
      return <PhasePanel title="Object Code (Hex Dump)" lines={pipeline.obj_hexdump} language="plaintext" />
    }
    if (activePhase === 'symbols_obj') {
      return <PhasePanel title="Symbol Table" lines={pipeline.symbol_table} language="plaintext" />
    }
    if (activePhase === 'output') {
      const outputWithStats = [
        ...pipeline.output,
        '',
        `Conversions: ${pipeline.stats.conversions}`
      ]
      return <PhasePanel title="Execution Output" lines={outputWithStats} />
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