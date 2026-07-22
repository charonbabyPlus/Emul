export interface PickedFile {
  file: File
  path: string
}

export function fromInput(list: FileList | null): PickedFile[] {
  if (!list) return []
  return Array.from(list).map((f) => ({
    file: f,
    path: (f as File & { webkitRelativePath?: string }).webkitRelativePath || f.name,
  }))
}

export async function fromDataTransfer(dt: DataTransfer): Promise<PickedFile[]> {
  const entries = Array.from(dt.items)
    .map((i) => i.webkitGetAsEntry?.() ?? null)
    .filter((e): e is FileSystemEntry => e !== null)

  if (entries.length === 0) {
    return Array.from(dt.files).map((f) => ({ file: f, path: f.name }))
  }

  const out: PickedFile[] = []
  for (const entry of entries) await walk(entry, '', out)
  return out
}

async function walk(entry: FileSystemEntry, prefix: string, out: PickedFile[]): Promise<void> {
  if (entry.isFile) {
    const fileEntry = entry as FileSystemFileEntry
    const file = await new Promise<File>((resolve, reject) => fileEntry.file(resolve, reject))
    out.push({ file, path: prefix + entry.name })
    return
  }
  if (entry.isDirectory) {
    const reader = (entry as FileSystemDirectoryEntry).createReader()
    const readBatch = () =>
      new Promise<FileSystemEntry[]>((resolve, reject) => reader.readEntries(resolve, reject))
    let batch = await readBatch()
    while (batch.length) {
      for (const child of batch) await walk(child, prefix + entry.name + '/', out)
      batch = await readBatch()
    }
  }
}

export function stripCommonRoot(files: PickedFile[]): PickedFile[] {
  if (files.length === 0) return files
  const firstSegs = files.map((f) => f.path.split('/')[0])
  const allNested = files.every((f) => f.path.includes('/'))
  const common = firstSegs[0]
  if (allNested && firstSegs.every((s) => s === common)) {
    return files.map((f) => ({ file: f.file, path: f.path.slice(common.length + 1) }))
  }
  return files
}
