import { useState, useEffect } from 'react'
import { uploadDocument, listDocuments, deleteDocument } from '../api'
import { Upload, FileText, Trash2, CheckCircle, XCircle, Loader2, AlertCircle } from 'lucide-react'

const DOC_TYPES = [
  { value: 'policy', label: 'Internal Policy' },
  { value: 'regulation', label: 'RBI Regulation' },
  { value: 'kyc', label: 'KYC Guidelines' },
  { value: 'aml', label: 'AML Guidelines' },
  { value: 'customer_profile', label: 'Customer Profile' },
  { value: 'other', label: 'Other' },
]

const STATUS_ICONS = {
  processing: <Loader2 size={14} className="animate-spin text-blue-500" />,
  ready: <CheckCircle size={14} className="text-green-500" />,
  failed: <XCircle size={14} className="text-red-500" />,
}

export default function Documents() {
  const [docs, setDocs] = useState([])
  const [dragOver, setDragOver] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [docType, setDocType] = useState('policy')
  const [error, setError] = useState('')

  const load = () => listDocuments().then(r => setDocs(r.data)).catch(() => {})

  useEffect(() => {
    load()
    const interval = setInterval(load, 4000)
    return () => clearInterval(interval)
  }, [])

  const handleFiles = async files => {
    const file = files[0]
    if (!file) return
    setUploading(true)
    setProgress(0)
    setError('')
    try {
      await uploadDocument(file, docType, pct => setProgress(pct))
      await load()
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed')
    } finally {
      setUploading(false)
      setProgress(0)
    }
  }

  const handleDelete = async id => {
    if (!confirm('Delete this document?')) return
    await deleteDocument(id)
    await load()
  }

  return (
    <div className="space-y-6 fade-in">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Documents</h1>
        <p className="text-gray-500 text-sm mt-1">Upload banking policies, RBI circulars, and guidelines for RAG</p>
      </div>

      {/* Upload Zone */}
      <div className="bg-white rounded-xl border shadow-sm p-6">
        <div className="flex items-center gap-4 mb-4">
          <label className="text-sm font-medium text-gray-700">Document Type:</label>
          <select
            value={docType}
            onChange={e => setDocType(e.target.value)}
            className="border rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            {DOC_TYPES.map(t => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </div>

        <div
          onDragOver={e => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={e => { e.preventDefault(); setDragOver(false); handleFiles(e.dataTransfer.files) }}
          className={`border-2 border-dashed rounded-xl p-10 text-center transition-colors ${
            dragOver ? 'border-blue-400 bg-blue-50' : 'border-gray-200 hover:border-gray-300'
          }`}
        >
          {uploading ? (
            <div className="space-y-3">
              <Loader2 size={32} className="animate-spin text-blue-500 mx-auto" />
              <p className="text-sm text-gray-600">Uploading & ingesting into vector DB…</p>
              <div className="w-48 mx-auto bg-gray-200 rounded-full h-2">
                <div className="bg-blue-500 h-2 rounded-full transition-all" style={{ width: `${progress}%` }} />
              </div>
              <p className="text-xs text-gray-400">{progress}%</p>
            </div>
          ) : (
            <>
              <Upload size={32} className="text-gray-300 mx-auto mb-3" />
              <p className="text-sm font-medium text-gray-700">Drop a PDF or text file here</p>
              <p className="text-xs text-gray-400 mt-1">Supported: .pdf, .txt, .md · Max 50MB</p>
              <label className="mt-4 inline-block cursor-pointer bg-[#0f2d52] text-white text-sm px-4 py-2 rounded-lg hover:bg-[#1e4d91] transition-colors">
                Browse File
                <input
                  type="file"
                  accept=".pdf,.txt,.md"
                  className="hidden"
                  onChange={e => handleFiles(e.target.files)}
                />
              </label>
            </>
          )}
        </div>
        {error && (
          <div className="flex items-center gap-2 mt-3 text-sm text-red-600 bg-red-50 rounded-lg p-3">
            <AlertCircle size={14} /> {error}
          </div>
        )}
      </div>

      {/* Sample Documents Notice */}
      <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 text-sm text-blue-800">
        <strong>Tip:</strong> Upload publicly available documents to populate the knowledge base:
        <ul className="list-disc list-inside mt-1 text-xs space-y-0.5">
          <li>RBI Master Direction on KYC (rbi.org.in)</li>
          <li>RBI Master Circular on Housing Finance</li>
          <li>RBI Guidelines on MSME Lending</li>
          <li>PMLA / AML guidelines</li>
          <li>Your bank's internal credit policy documents</li>
        </ul>
      </div>

      {/* Document List */}
      <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b bg-gray-50">
          <h2 className="font-semibold text-gray-900 text-sm">{docs.length} document{docs.length !== 1 ? 's' : ''} in knowledge base</h2>
        </div>
        {docs.length === 0 ? (
          <div className="p-8 text-center text-gray-400 text-sm">
            No documents uploaded yet. Upload RBI guidelines to start.
          </div>
        ) : (
          <div className="divide-y">
            {docs.map(doc => (
              <div key={doc.id} className="flex items-center gap-4 px-5 py-4">
                <div className="w-8 h-8 bg-gray-100 rounded-lg flex items-center justify-center flex-shrink-0">
                  <FileText size={16} className="text-gray-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">{doc.filename}</p>
                  <div className="flex items-center gap-3 mt-0.5">
                    <span className="text-xs text-gray-400">{DOC_TYPES.find(t => t.value === doc.doc_type)?.label || doc.doc_type}</span>
                    {doc.chunk_count > 0 && (
                      <span className="text-xs text-gray-400">{doc.chunk_count} chunks</span>
                    )}
                    <span className="text-xs text-gray-400">{new Date(doc.uploaded_at).toLocaleDateString()}</span>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <div className="flex items-center gap-1.5 text-xs">
                    {STATUS_ICONS[doc.status]}
                    <span className="capitalize text-gray-500">{doc.status}</span>
                  </div>
                  <button
                    onClick={() => handleDelete(doc.id)}
                    className="p-1.5 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
