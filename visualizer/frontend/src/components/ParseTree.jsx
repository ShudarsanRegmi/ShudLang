import { useState } from 'react'

function isNodeObject(value) {
  return value && typeof value === 'object' && value.nodeType
}

function TreeNode({ label, value, depth = 0 }) {
  const [open, setOpen] = useState(depth < 2)

  if (Array.isArray(value)) {
    return (
      <div className="tree-node" style={{ marginLeft: `${depth * 12}px` }}>
        <button className="tree-toggle" onClick={() => setOpen((v) => !v)}>
          {open ? '[-]' : '[+]'} {label} [{value.length}]
        </button>
        {open && value.map((child, idx) => (
          <TreeNode key={`${label}-${idx}`} label={`${idx}`} value={child} depth={depth + 1} />
        ))}
      </div>
    )
  }

  if (isNodeObject(value)) {
    const entries = Object.entries(value).filter(([k]) => k !== 'nodeType')
    return (
      <div className="tree-node" style={{ marginLeft: `${depth * 12}px` }}>
        <button className="tree-toggle" onClick={() => setOpen((v) => !v)}>
          {open ? '[-]' : '[+]'} {label}: {value.nodeType}
        </button>
        {open && entries.map(([k, v]) => (
          <TreeNode key={`${label}-${k}`} label={k} value={v} depth={depth + 1} />
        ))}
      </div>
    )
  }

  if (value && typeof value === 'object') {
    return (
      <div className="tree-node" style={{ marginLeft: `${depth * 12}px` }}>
        <button className="tree-toggle" onClick={() => setOpen((v) => !v)}>
          {open ? '[-]' : '[+]'} {label}
        </button>
        {open && Object.entries(value).map(([k, v]) => (
          <TreeNode key={`${label}-${k}`} label={k} value={v} depth={depth + 1} />
        ))}
      </div>
    )
  }

  return <div className="tree-leaf" style={{ marginLeft: `${depth * 12}px` }}>{label}: {String(value)}</div>
}

export default function ParseTree({ tree }) {
  if (!tree) {
    return <p className="muted">Run compilation to see parse tree visualization.</p>
  }

  return (
    <div className="tree-root">
      <TreeNode label="root" value={tree} depth={0} />
    </div>
  )
}
