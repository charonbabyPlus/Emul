import './FileTree.css'

interface TreeNode {
  name: string
  path: string
  isFile: boolean
  children: TreeNode[]
}

function buildTree(paths: string[]): TreeNode {
  const root: TreeNode = { name: '', path: '', isFile: false, children: [] }
  for (const p of paths) {
    const parts = p.split('/')
    let node = root
    parts.forEach((part, i) => {
      const isFile = i === parts.length - 1
      let child = node.children.find((c) => c.name === part && c.isFile === isFile)
      if (!child) {
        child = { name: part, path: parts.slice(0, i + 1).join('/'), isFile, children: [] }
        node.children.push(child)
      }
      node = child
    })
  }
  return root
}

function sortNodes(nodes: TreeNode[]): TreeNode[] {
  return [...nodes].sort((a, b) => {
    if (a.isFile !== b.isFile) return a.isFile ? 1 : -1
    return a.name.localeCompare(b.name)
  })
}

function Node({ node, entrypoint }: { node: TreeNode; entrypoint: string | null }) {
  const isEntry = node.isFile && node.path === entrypoint
  return (
    <li>
      <span className={`node ${node.isFile ? 'file' : 'dir'} ${isEntry ? 'entry' : ''}`}>
        <span className="icon">{node.isFile ? '📄' : '📁'}</span>
        <span className="name">{node.name}</span>
        {isEntry && <span className="tag">точка входа</span>}
        {node.name === 'requirements.txt' && <span className="tag deps">зависимости</span>}
      </span>
      {node.children.length > 0 && (
        <ul>
          {sortNodes(node.children).map((c) => (
            <Node key={c.path} node={c} entrypoint={entrypoint} />
          ))}
        </ul>
      )}
    </li>
  )
}

export default function FileTree({
  paths,
  entrypoint,
}: {
  paths: string[]
  entrypoint: string | null
}) {
  const root = buildTree(paths)
  return (
    <ul className="filetree">
      {sortNodes(root.children).map((c) => (
        <Node key={c.path} node={c} entrypoint={entrypoint} />
      ))}
    </ul>
  )
}
