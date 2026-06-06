import { useState, useEffect, useRef } from 'react'
import { useSearchParams } from 'react-router-dom'
import { submitQuery, getQueryResult, submitFeedback } from '../api'
import AgentTrace from '../components/AgentTrace'
import { RiskBadge, ActionBadge, ComplianceBadge, RiskMeter } from '../components/RiskBadge'
import { Send, Loader2, ThumbsUp, ThumbsDown, RotateCcw } from 'lucide-react'
import ReactMarkdown from 'react-markdown'

const EXAMPLE_QUERIES = [
  'Can we approve a ₹50 lakh unsecured business loan for a customer with credit score 720?',
  'What KYC documents are required for a new NRI current account?',
  'Is a ₹25 lakh home loan at 90% LTV compliant with RBI guidelines?',
  'What are the AML red flags for this cash transaction pattern?',
  'Can we restructure an MSME loan that has been SMA-2 for 60 days?',
]

export default function Analyze() {
  const [params] = useSearchParams()
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [queryId, setQueryId] = useState(params.get('id') || null)
  const [result, setResult] = useState(null)
  const [polling, setPolling] = useState(false)
  const [feedback, setFeedback] = useState(null)
  const pollRef = useRef(null)

  useEffect(() => {
    if (queryId && !result) {
      startPolling(queryId)
    }
    return () => clearInterval(pollRef.current)
  }, [queryId])

  const startPolling = id => {
    setPolling(true)
    let errorCount = 0
    pollRef.current = setInterval(async () => {
      try {
        const r = await getQueryResult(id)
        errorCount = 0
        if (r.data.status === 'completed' || r.data.status === 'failed') {
          setResult(r.data)
          setPolling(false)
          setLoading(false)
          clearInterval(pollRef.current)
        } else {
          // Still processing — update partial state to show agent progress
          setResult(prev => ({ ...(prev || {}), ...r.data }))
        }
      } catch {
        errorCount++
        // Only give up after 5 consecutive errors — transient 500s while
        // agents are mid-run should not kill the polling loop
        if (errorCount >= 5) {
          clearInterval(pollRef.current)
          setPolling(false)
          setLoading(false)
        }
      }
    }, 2000)
  }

  const handleSubmit = async e => {
    e?.preventDefault()
    if (!question.trim() || loading) return
    setLoading(true)
    setResult(null)
    setFeedback(null)
    try {
      const r = await submitQuery(question)
      setQueryId(r.data.query_id)
      startPolling(r.data.query_id)
    } catch (err) {
      setLoading(false)
      alert('Failed to submit query: ' + (err.response?.data?.detail || err.message))
    }
  }

  const handleFeedback = async helpful => {
    if (!queryId || feedback !== null) return
    try {
      await submitFeedback({ query_id: queryId, rating: helpful ? 5 : 1, helpful })
      setFeedback(helpful)
    } catch {}
  }

  const reset = () => {
    clearInterval(pollRef.current)
    setQuestion('')
    setQueryId(null)
    setResult(null)
    setLoading(false)
    setPolling(false)
    setFeedback(null)
  }

  const isProcessing = loading || polling || result?.status === 'processing'

  return (
    <div className="space-y-6 fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Analyze</h1>
          <p className="text-gray-500 text-sm mt-1">Multi-agent risk & compliance analysis</p>
        </div>
        {result && (
          <button onClick={reset} className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900 border rounded-lg px-3 py-2">
            <RotateCcw size={14} /> New Query
          </button>
        )}
      </div>

      {/* Query Input */}
      <form onSubmit={handleSubmit} className="bg-white rounded-xl border shadow-sm p-5">
        <label className="block text-sm font-medium text-gray-700 mb-2">Your Question</label>
        <textarea
          value={question}
          onChange={e => setQuestion(e.target.value)}
          placeholder="e.g. Can we approve a ₹50 lakh unsecured business loan for this customer?"
          rows={3}
          disabled={isProcessing}
          className="w-full border rounded-lg px-3 py-2 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
          onKeyDown={e => { if (e.key === 'Enter' && e.ctrlKey) handleSubmit() }}
        />
        <div className="flex items-center justify-between mt-3">
          <div className="flex gap-2 flex-wrap">
            {!isProcessing && EXAMPLE_QUERIES.slice(0, 3).map(q => (
              <button
                type="button"
                key={q}
                onClick={() => setQuestion(q)}
                className="text-xs text-blue-600 bg-blue-50 hover:bg-blue-100 px-2.5 py-1 rounded-full transition-colors"
              >
                {q.slice(0, 50)}…
              </button>
            ))}
          </div>
          <button
            type="submit"
            disabled={!question.trim() || isProcessing}
            className="flex items-center gap-2 bg-[#0f2d52] hover:bg-[#1e4d91] text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isProcessing ? <Loader2 size={15} className="animate-spin" /> : <Send size={15} />}
            {isProcessing ? 'Analyzing…' : 'Analyze'}
          </button>
        </div>
      </form>

      {/* Results */}
      {(result || isProcessing) && (
        <div className="grid grid-cols-1 lg:grid-cols-5 gap-5">
          {/* Agent Trace — left column */}
          <div className="lg:col-span-2">
            <AgentTrace trace={result?.agent_trace || []} status={result?.status} />
          </div>

          {/* Summary — right column */}
          <div className="lg:col-span-3 space-y-4">
            {/* Decision Card */}
            {result?.status === 'completed' && (
              <div className="bg-white rounded-xl border shadow-sm p-5 fade-in">
                <h3 className="font-semibold text-gray-900 mb-4 text-sm uppercase tracking-wide">Final Recommendation</h3>
                <div className="flex flex-wrap gap-3 mb-4">
                  <ActionBadge action={result.recommendation_action} />
                  <ComplianceBadge status={result.compliance_status} />
                  <RiskBadge level={result.risk_level} />
                </div>
                <RiskMeter score={result.risk_score} />
                <div className="mt-4 prose prose-sm max-w-none text-gray-700">
                  <ReactMarkdown>{result.final_recommendation}</ReactMarkdown>
                </div>

                {/* Feedback */}
                <div className="flex items-center gap-3 mt-5 pt-4 border-t">
                  <span className="text-xs text-gray-500">Was this analysis helpful?</span>
                  <button
                    onClick={() => handleFeedback(true)}
                    disabled={feedback !== null}
                    className={`flex items-center gap-1 text-xs px-2.5 py-1 rounded-full border transition-colors ${
                      feedback === true
                        ? 'bg-green-100 text-green-700 border-green-200'
                        : 'hover:bg-gray-100 text-gray-500'
                    }`}
                  >
                    <ThumbsUp size={12} /> Yes
                  </button>
                  <button
                    onClick={() => handleFeedback(false)}
                    disabled={feedback !== null}
                    className={`flex items-center gap-1 text-xs px-2.5 py-1 rounded-full border transition-colors ${
                      feedback === false
                        ? 'bg-red-100 text-red-700 border-red-200'
                        : 'hover:bg-gray-100 text-gray-500'
                    }`}
                  >
                    <ThumbsDown size={12} /> No
                  </button>
                  {feedback !== null && (
                    <span className="text-xs text-gray-400">Feedback recorded. Thank you!</span>
                  )}
                </div>
              </div>
            )}

            {result?.status === 'failed' && (
              <div className="bg-red-50 border border-red-200 rounded-xl p-5 text-red-700 text-sm">
                Analysis failed. Please check your OpenAI API key and try again.
              </div>
            )}

            {isProcessing && !result?.final_recommendation && (
              <div className="bg-white rounded-xl border shadow-sm p-8 text-center">
                <Loader2 size={32} className="animate-spin text-blue-500 mx-auto mb-3" />
                <p className="text-sm text-gray-600 font-medium">Agents are working…</p>
                <p className="text-xs text-gray-400 mt-1">Research → Compliance → Risk → Recommendation</p>
              </div>
            )}

            {/* Execution Stats */}
            {result?.execution_times && Object.keys(result.execution_times).length > 0 && (
              <div className="bg-white rounded-xl border shadow-sm p-4">
                <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">Execution Times</h4>
                <div className="grid grid-cols-2 gap-2">
                  {Object.entries(result.execution_times).map(([k, v]) => (
                    <div key={k} className="flex justify-between text-xs">
                      <span className="text-gray-600 capitalize">{k}</span>
                      <span className="font-mono text-gray-900">{v?.toFixed(0)}ms</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
