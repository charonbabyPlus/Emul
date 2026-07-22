export interface Detected {
  language: string
  label: string
  entrypoint: string
}

const LABELS: Record<string, string> = {
  python: 'Python',
  c: 'C',
  cpp: 'C++',
  rust: 'Rust',
  go: 'Go',
}

export function labelOf(language: string | null | undefined): string {
  if (!language) return ''
  return LABELS[language] ?? language
}

function basename(name: string): string {
  return name.split('/').pop() ?? name
}

function prefer(names: string[], wanted: string, exts: string[]): string {
  if (names.includes(wanted)) return wanted
  const same = names.filter((n) => basename(n) === wanted)
  if (same.length === 1) return same[0]
  const src = names.filter((n) => exts.some((e) => n.endsWith(e)))
  return src[0] ?? wanted
}

function pythonEntry(names: string[]): string | null {
  if (names.includes('main.py')) return 'main.py'
  const mains = names.filter((n) => basename(n) === 'main.py')
  if (mains.length === 1) return mains[0]
  const py = names.filter((n) => n.endsWith('.py'))
  return py.length === 1 ? py[0] : null
}

export function detectLanguage(names: string[]): Detected | null {
  const has = (fn: (n: string) => boolean) => names.some(fn)

  if (names.includes('Cargo.toml')) {
    const entry = names.includes('src/main.rs') ? 'src/main.rs' : 'Cargo.toml'
    return { language: 'rust', label: 'Rust', entrypoint: entry }
  }
  if (names.includes('go.mod')) {
    const entry = names.includes('main.go') ? 'main.go' : 'go.mod'
    return { language: 'go', label: 'Go', entrypoint: entry }
  }
  if (has((n) => n.endsWith('.rs'))) {
    return { language: 'rust', label: 'Rust', entrypoint: prefer(names, 'main.rs', ['.rs']) }
  }
  if (has((n) => n.endsWith('.go'))) {
    return { language: 'go', label: 'Go', entrypoint: prefer(names, 'main.go', ['.go']) }
  }
  if (has((n) => /\.(cpp|cc|cxx)$/.test(n))) {
    return { language: 'cpp', label: 'C++', entrypoint: prefer(names, 'main.cpp', ['.cpp', '.cc', '.cxx']) }
  }
  if (has((n) => n.endsWith('.c'))) {
    return { language: 'c', label: 'C', entrypoint: prefer(names, 'main.c', ['.c']) }
  }
  const py = pythonEntry(names)
  if (py) return { language: 'python', label: 'Python', entrypoint: py }
  return null
}
