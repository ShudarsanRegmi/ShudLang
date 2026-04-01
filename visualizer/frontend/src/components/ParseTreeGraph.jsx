import { useCallback, useMemo } from 'react'
import ReactFlow, { useNodesState, useEdgesState, useReactFlow, MiniMap, Controls } from 'reactflow'
import 'reactflow/dist/style.css'

function CustomNode({ data }) {
  const bgColor = data.type === 'string' ? '#e8f5e9' : data.type === 'binary' ? '#fff3e0' : '#f3e5f5'
  const borderColor = data.type === 'string' ? '#4caf50' : data.type === 'binary' ? '#ff9800' : '#9c27b0'
  return (
    <div
      style={{
        padding: '8px 12px',
        borderRadius: '8px',
        border: `2px solid ${borderColor}`,
        background: bgColor,
        fontWeight: 600,
        fontSize: '12px',
        maxWidth: '120px',
        textAlign: 'center',
        wordBreak: 'break-word',
      }}
    >
      {data.label}
    </div>
  )
}

const nodeTypes = { custom: CustomNode }

export default function ParseTreeGraph({ tree }) {
  const [nodes, setNodes, onNodesChange] = useNodesState([])
  const [edges, setEdges, onEdgesChange] = useEdgesState([])

  useMemo(() => {
    if (!tree) return

    const nodesList = []
    const edgesList = []
    let nodeId = 0

    function traverse(node, parentId = null, xOffset = 0, yOffset = 0) {
      if (!node) return nodeId

      const currentId = `node-${nodeId++}`
      let label = ''
      let type = 'default'

      if (node.nodeType) {
        if (node.nodeType === 'Literal') {
          label = `${node.literal_type}\n${node.value}`
          type = 'string'
        } else if (node.nodeType === 'Identifier') {
          label = node.name
        } else if (node.nodeType === 'BinOp') {
          label = node.op
          type = 'binary'
        } else if (node.nodeType === 'UnaryOp') {
          label = node.op
        } else if (node.nodeType === 'Cast') {
          label = `Cast\n${node.target_type}`
        } else {
          label = node.nodeType
        }
      }

      if (node.inferred_type) {
        label += `\n: ${node.inferred_type}`
      }

      nodesList.push({
        id: currentId,
        data: { label, type },
        position: { x: xOffset * 120, y: yOffset * 80 },
        nodeType: 'custom',
      })

      if (parentId) {
        edgesList.push({
          id: `edge-${parentId}-${currentId}`,
          source: parentId,
          target: currentId,
        })
      }

      // Traverse based on node type
      if (node.nodeType === 'Program' && Array.isArray(node.statements)) {
        node.statements.forEach((stmt, idx) => {
          traverse(stmt, currentId, xOffset + idx - node.statements.length / 2, yOffset + 1)
        })
      } else if (node.nodeType === 'Assign' && node.expr) {
        traverse(node.expr, currentId, xOffset, yOffset + 1)
      } else if (node.nodeType === 'Print' && node.expr) {
        traverse(node.expr, currentId, xOffset, yOffset + 1)
      } else if (node.nodeType === 'BinOp') {
        if (node.left) traverse(node.left, currentId, xOffset - 0.6, yOffset + 1)
        if (node.right) traverse(node.right, currentId, xOffset + 0.6, yOffset + 1)
      } else if (node.nodeType === 'UnaryOp' && node.operand) {
        traverse(node.operand, currentId, xOffset, yOffset + 1)
      } else if (node.nodeType === 'Cast' && node.expr) {
        traverse(node.expr, currentId, xOffset, yOffset + 1)
      } else if (node.nodeType === 'If') {
        if (node.condition) traverse(node.condition, currentId, xOffset - 1, yOffset + 1)
        if (Array.isArray(node.then_body)) {
          node.then_body.forEach((stmt, idx) => {
            traverse(stmt, currentId, xOffset + idx - 0.3, yOffset + 1.5)
          })
        }
        if (Array.isArray(node.else_body) && node.else_body.length > 0) {
          node.else_body.forEach((stmt, idx) => {
            traverse(stmt, currentId, xOffset + idx + 0.3, yOffset + 2)
          })
        }
      }

      return currentId
    }

    traverse(tree)
    setNodes(nodesList)
    setEdges(edgesList)
  }, [tree, setNodes, setEdges])

  if (!tree) {
    return <p style={{ padding: '1rem', color: '#999' }}>Run compilation to see parse tree.</p>
  }

  return (
    <div style={{ width: '100%', height: '100%', background: '#fafafa' }}>
      <ReactFlow nodes={nodes} edges={edges} onNodesChange={onNodesChange} onEdgesChange={onEdgesChange}>
        <MiniMap />
        <Controls />
      </ReactFlow>
    </div>
  )
}
