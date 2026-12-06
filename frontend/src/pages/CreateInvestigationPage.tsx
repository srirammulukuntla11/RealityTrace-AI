import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowLeft, FolderPlus, Loader2 } from 'lucide-react'
import { useToast } from '../components/ToastProvider'
import { createInvestigation } from '../services/api'

export function CreateInvestigationPage() {
  const navigate = useNavigate()
  const { notify } = useToast()
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    document.title = 'New Investigation · RealityTrace AI'
  }, [])

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const trimmedTitle = title.trim()
    if (trimmedTitle.length < 3) {
      setError('Please enter an investigation title (at least 3 characters).')
      return
    }

    setSubmitting(true)
    setError(null)
    try {
      const created = await createInvestigation({
        title: trimmedTitle,
        description: description.trim(),
      })
      notify(`Created investigation "${created.title}".`, 'success')
      navigate(`/investigations/${created.id}`)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to create investigation.',
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <Link
          to="/investigations"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-800 mb-3"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Investigations
        </Link>
        <h1 className="text-2xl font-bold text-slate-900">
          Create New Investigation
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Set up an isolated workspace to upload evidence files and reconstruct an incident timeline.
        </p>
      </div>

      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="rounded-xl border border-slate-200 bg-white p-6 space-y-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)]"
      >
        <div className="space-y-1.5">
          <label htmlFor="title" className="block text-xs font-semibold text-slate-700">
            Investigation Title <span className="text-rose-600">*</span>
          </label>
          <input
            id="title"
            type="text"
            required
            maxLength={140}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. Server Room Unauthorized Access — Dec 2026"
            className="w-full px-3.5 py-2.5 rounded-lg bg-white border border-slate-200 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/15"
          />
        </div>

        <div className="space-y-1.5">
          <label htmlFor="description" className="block text-xs font-semibold text-slate-700">
            Case Description &amp; Scope
          </label>
          <textarea
            id="description"
            rows={4}
            maxLength={2000}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Summarize the incident context, key systems, or questions to investigate..."
            className="w-full px-3.5 py-2.5 rounded-lg bg-white border border-slate-200 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/15 resize-y"
          />
        </div>

        {error && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700">
            {error}
          </div>
        )}

        <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
          <Link
            to="/investigations"
            className="px-4 py-2 rounded-lg text-xs font-medium text-slate-600 hover:text-slate-900 hover:bg-slate-100 transition-colors"
          >
            Cancel
          </Link>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold bg-blue-600 hover:bg-blue-700 text-white shadow-sm disabled:opacity-50 transition-colors cursor-pointer"
          >
            {submitting ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <FolderPlus className="w-3.5 h-3.5" />
            )}
            {submitting ? 'Creating...' : 'Create Investigation'}
          </button>
        </div>
      </form>
    </div>
  )
}
