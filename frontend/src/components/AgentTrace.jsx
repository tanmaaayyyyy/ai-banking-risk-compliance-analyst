import { useState } from 'react'
import { ChevronDown, ChevronRight, Search, Shield, TrendingUp, Star, Clock, Zap } from 'lucide-react'
import ReactMarkdown from 'react-markdown'

const AGENTS = [
  { name: 'Research Agent', icon: Search, color: 'bg-blue-500', key: 'Research Agent' },
  { name: 'Compliance Agent', icon: Shield, color: 'bg-purple-500', key: 'Compliance Agent' },
  { name: 'Risk Agent', icon: TrendingUp, color: 'bg-orange-500', key: 'Risk Agent' },
  { name: 'Recommendation Agent', icon: Star, color: 'bg-green-500', key: 'Recommendation Agent' },
]

function AgentCard({ agent, trace, index }) {
  const [open, setOpen] = useState(index === 3)
  const traceEntry = trace?.find(t => t.agent === agent.key)
  const Icon = agent.icon

  const isRunning = !traceEntry
  const hasData = !!traceEntry?.output

  return (
    <div className={`border rounded-xl overflow-hidden transition-all ${open ? 'shadow-md' : ''}`}>
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-3 p-4 bg-white hover:bg-gray-50 text-left"
      >
        <div className={`w-8 h-8 ${agent.color} rounded-lg flex items-center justify-center flex-shrink-0`}>
          <Icon size={15} className="text-white" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="font-medium text-sm text-gray-900">{agent.name}</p>
          {traceEntry && (
            <div className="flex items-center gap-3 mt-0.5">
              <span className="flex items-center gap-1 text-xs text-gray-500">
                <Clock size={10} /> {traceEntry.execution_time_ms?.toFixed(0)}ms
              </span>
              {traceEntry.token_usage && (
                <span className="flex items-center gap-1 text-xs text-gray-500">
                  <Zap size={10} />
                  {(traceEntry.token_usage.input || 0) + (traceEntry.token_usage.output || 0)} tokens
                </span>
              )}
            </div>
          )}
        </div>
        <div className="flex items-center gap-2">
          {isRunning ? (
            <span className="text-xs bg-blue-50 text-blue-600 px-2 py-0.5 rounded-full animate-pulse">
              Processing…
            </span>
          ) : hasData ? (
            <span className="text-xs bg-green-50 text-green-700 px-2 py-0.5 rounded-full">Done</span>
          ) : (
            <span className="text-xs bg-gray-100 text-gray-500 px-2 py-0.5 rounded-full">Pending</span>
          )}
          {open ? <ChevronDown size={16} className="text-gray-400" /> : <ChevronRight size={16} className="text-gray-400" />}
        </div>
      </button>

      {open && traceEntry?.output && (
        <div className="border-t bg-gray-50 p-4">
          <div className="prose prose-sm max-w-none text-gray-700 text-sm leading-relaxed">
            <ReactMarkdown>{traceEntry.output}</ReactMarkdown>
          </div>
          {traceEntry.retrieved_chunks?.length > 0 && (
            <div className="mt-3">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                Retrieved Chunks ({traceEntry.retrieved_chunks.length})
              </p>
              <div className="space-y-2">
                {traceEntry.retrieved_chunks.slice(0, 3).map((chunk, i) => (
                  <div key={i} className="bg-white border rounded-lg p-3 text-xs text-gray-600">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="font-medium text-gray-800">{chunk.source}</span>
                      <span className="text-gray-400">·</span>
                      <span className="text-blue-600">{chunk.doc_type}</span>
                      <span className="ml-auto text-gray-400">score: {chunk.score}</span>
                    </div>
                    <p className="line-clamp-2">{chunk.content}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default function AgentTrace({ trace = [], status }) {
  return (
    <div className="space-y-3">
      <h3 className="font-semibold text-gray-900 text-sm uppercase tracking-wide">Agent Trace</h3>
      {AGENTS.map((agent, i) => (
        <AgentCard key={agent.key} agent={agent} trace={trace} index={i} />
      ))}
    </div>
  )
}
