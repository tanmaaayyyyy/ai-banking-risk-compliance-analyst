import { useState, useEffect } from 'react'
import axios from 'axios'
import { Server, Play, ChevronDown, ChevronRight, Code } from 'lucide-react'

const api = axios.create({ baseURL: '/api/v1' })

const DEFAULT_ARGS = {
  search_policy: { query: 'unsecured business loan eligibility criteria', limit: 4 },
  search_regulation: { query: 'KYC documents required for business account', limit: 4 },
  lookup_customer: { customer_id: 'CUST001' },
  calculate_risk: { credit_score: 720, annual_income: 20, loan_amount: 50, existing_debt: 5, employment_type: 'business', years_in_business: 4 },
  search_documents: { query: 'AML red flags cash transactions', limit: 5 },
}

function ToolCard({ tool }) {
  const [open, setOpen] = useState(false)
  const [args, setArgs] = useState(JSON.stringify(DEFAULT_ARGS[tool.name] || {}, null, 2))
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const run = async () => {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const parsed = JSON.parse(args)
      const r = await api.post('/mcp/call', { tool: tool.name, arguments: parsed })
      setResult(r.data.result)
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-3 p-4 text-left hover:bg-gray-50"
      >
        <div className="w-8 h-8 bg-indigo-100 rounded-lg flex items-center justify-center flex-shrink-0">
          <Code size={15} className="text-indigo-600" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="font-mono text-sm font-semibold text-gray-900">{tool.name}()</p>
          <p className="text-xs text-gray-500 mt-0.5 truncate">{tool.description}</p>
        </div>
        {open ? <ChevronDown size={16} className="text-gray-400" /> : <ChevronRight size={16} className="text-gray-400" />}
      </button>

      {open && (
        <div className="border-t">
          {/* Schema */}
          <div className="p-4 bg-gray-50 border-b">
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Input Schema</p>
            <pre className="text-xs text-gray-700 overflow-x-auto">
              {JSON.stringify(tool.inputSchema.properties, null, 2)}
            </pre>
          </div>

          {/* Arguments editor */}
          <div className="p-4 space-y-3">
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Arguments (JSON)</p>
            <textarea
              value={args}
              onChange={e => setArgs(e.target.value)}
              rows={6}
              className="w-full font-mono text-xs border rounded-lg p-3 bg-gray-50 focus:outline-none focus:ring-2 focus:ring-indigo-400"
            />
            <button
              onClick={run}
              disabled={loading}
              className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium px-4 py-2 rounded-lg disabled:opacity-50"
            >
              <Play size={13} />
              {loading ? 'Running…' : 'Run Tool'}
            </button>

            {error && (
              <div className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">{error}</div>
            )}

            {result !== null && (
              <div>
                <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Result</p>
                <pre className="text-xs text-gray-800 bg-gray-900 text-green-300 rounded-lg p-4 overflow-x-auto max-h-80">
                  {JSON.stringify(result, null, 2)}
                </pre>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default function McpTools() {
  const [tools, setTools] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get('/mcp/tools')
      .then(r => setTools(r.data.tools))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="space-y-6 fade-in">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">MCP Tools</h1>
        <p className="text-gray-500 text-sm mt-1">
          Banking domain tools exposed via the Model Context Protocol (MCP) interface
        </p>
      </div>

      <div className="bg-indigo-50 border border-indigo-200 rounded-xl p-4 text-sm text-indigo-900">
        <strong>What is MCP?</strong> The Model Context Protocol lets AI agents call structured tools.
        These tools are called by the LangGraph agents during analysis — and can also be called by
        any MCP-compatible AI client. This page lets you call them directly.
        <div className="mt-2 font-mono text-xs text-indigo-700">
          POST /api/v1/mcp/call  {'{ "tool": "search_policy", "arguments": { "query": "..." } }'}
        </div>
      </div>

      {loading ? (
        <div className="text-center py-10 text-gray-400 text-sm">Loading tools…</div>
      ) : (
        <div className="space-y-3">
          {tools.map(tool => (
            <ToolCard key={tool.name} tool={tool} />
          ))}
        </div>
      )}
    </div>
  )
}
