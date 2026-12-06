import { useRef, useState, type ChangeEvent, type DragEvent } from 'react'
import { AlertTriangle, CheckCircle2, FileText, Image as ImageIcon, Trash2, UploadCloud } from 'lucide-react'
import type { StagedEvidenceFile } from '../types/investigation'
import { formatBytes } from '../utils/format'

const ALLOWED_EXTENSIONS = new Set(['pdf', 'txt', 'jpg', 'jpeg', 'png'])
const MAX_FILE_BYTES = 20 * 1024 * 1024

interface EvidenceUploadZoneProps {
  onUploadFiles?: (files: File[]) => Promise<void>
  uploading?: boolean
  disabledReason?: string
}

function validateFile(file: File): StagedEvidenceFile {
  const parts = file.name.split('.')
  const extension = parts.length > 1 ? parts[parts.length - 1].toLowerCase() : ''

  if (!ALLOWED_EXTENSIONS.has(extension)) {
    return {
      id: `${file.name}-${file.size}-${crypto.randomUUID()}`,
      file,
      extension: extension || 'unknown',
      valid: false,
      error: `Unsupported file type ".${extension || 'none'}". Allowed: PDF, TXT, JPG, JPEG, PNG.`,
    }
  }

  if (file.size === 0) {
    return {
      id: `${file.name}-${file.size}-${crypto.randomUUID()}`,
      file,
      extension,
      valid: false,
      error: 'File is empty (0 bytes).',
    }
  }

  if (file.size > MAX_FILE_BYTES) {
    return {
      id: `${file.name}-${file.size}-${crypto.randomUUID()}`,
      file,
      extension,
      valid: false,
      error: `File exceeds the 20 MB limit (${formatBytes(file.size)}).`,
    }
  }

  return {
    id: `${file.name}-${file.size}-${crypto.randomUUID()}`,
    file,
    extension,
    valid: true,
  }
}

export function EvidenceUploadZone({
  onUploadFiles,
  uploading = false,
  disabledReason,
}: EvidenceUploadZoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null)
  const [dragging, setDragging] = useState(false)
  const [staged, setStaged] = useState<StagedEvidenceFile[]>([])
  const [uploadError, setUploadError] = useState<string | null>(null)

  const addFiles = (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return
    setUploadError(null)
    const validated = Array.from(fileList).map(validateFile)
    setStaged((prev) => [...prev, ...validated])
  }

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    setDragging(false)
    addFiles(event.dataTransfer.files)
  }

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    addFiles(event.target.files)
    if (inputRef.current) {
      inputRef.current.value = ''
    }
  }

  const removeStaged = (id: string) => {
    setStaged((prev) => prev.filter((item) => item.id !== id))
  }

  const validFiles = staged.filter((item) => item.valid).map((item) => item.file)

  const handleSubmit = async () => {
    if (!onUploadFiles || validFiles.length === 0) return
    setUploadError(null)
    try {
      await onUploadFiles(validFiles)
      setStaged((prev) => prev.filter((item) => !item.valid))
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Upload failed.')
    }
  }

  return (
    <div className="space-y-4">
      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            inputRef.current?.click()
          }
        }}
        className={`rounded-xl border-2 border-dashed p-8 text-center transition-all cursor-pointer ${
          dragging
            ? 'border-blue-500 bg-blue-50/70'
            : 'border-slate-300 hover:border-blue-400 bg-white hover:bg-slate-50/60'
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.txt,.jpg,.jpeg,.png"
          onChange={handleFileChange}
          className="hidden"
        />
        <div className="mx-auto h-11 w-11 rounded-xl bg-blue-50 border border-blue-200 flex items-center justify-center text-blue-600 mb-3">
          <UploadCloud className="w-5 h-5" />
        </div>
        <p className="text-sm font-medium text-slate-900">
          Drop evidence files here, or <span className="text-blue-600 font-semibold">browse files</span>
        </p>
        <p className="text-xs text-slate-500 mt-1">
          Supported: PDF documents, TXT logs/messages, JPG/JPEG &amp; PNG images · Max 20 MB per file
        </p>
        <p className="text-[11px] text-slate-400 mt-2">
          Files are stored in private server storage and never exposed via public URLs.
        </p>
      </div>

      {disabledReason && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-800 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0 text-amber-600" />
          <span>{disabledReason}</span>
        </div>
      )}

      {uploadError && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700">
          {uploadError}
        </div>
      )}

      {staged.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white divide-y divide-slate-200 shadow-sm">
          <div className="px-4 py-3 flex items-center justify-between bg-slate-50/70 rounded-t-xl">
            <span className="text-xs font-semibold text-slate-700">
              Staged Files ({validFiles.length} valid / {staged.length} total)
            </span>
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setStaged([])}
                className="text-xs font-medium text-slate-500 hover:text-slate-800 cursor-pointer"
              >
                Clear
              </button>
              <button
                type="button"
                disabled={uploading || validFiles.length === 0 || !onUploadFiles}
                onClick={() => void handleSubmit()}
                className="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white disabled:opacity-40 disabled:cursor-not-allowed transition-colors cursor-pointer"
              >
                {uploading ? 'Uploading...' : `Upload ${validFiles.length} File${validFiles.length === 1 ? '' : 's'}`}
              </button>
            </div>
          </div>

          {staged.map((item) => {
            const isImage = ['jpg', 'jpeg', 'png'].includes(item.extension)
            return (
              <div key={item.id} className="px-4 py-2.5 flex items-center justify-between gap-3">
                <div className="flex items-center gap-3 min-w-0">
                  {isImage ? (
                    <ImageIcon className="w-4 h-4 text-violet-600 shrink-0" />
                  ) : (
                    <FileText className="w-4 h-4 text-blue-600 shrink-0" />
                  )}
                  <div className="min-w-0">
                    <p className="text-xs font-medium text-slate-800 truncate">{item.file.name}</p>
                    <p className="text-[11px] text-slate-500">
                      {formatBytes(item.file.size)} · .{item.extension}
                    </p>
                    {item.error && <p className="text-[11px] text-rose-600 mt-0.5">{item.error}</p>}
                  </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  {item.valid ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  ) : (
                    <AlertTriangle className="w-4 h-4 text-rose-600" />
                  )}
                  <button
                    type="button"
                    onClick={() => removeStaged(item.id)}
                    className="p-1 text-slate-400 hover:text-slate-700 cursor-pointer"
                    aria-label={`Remove ${item.file.name}`}
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
