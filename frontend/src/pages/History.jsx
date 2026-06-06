import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getHistory } from '../api'
import { RiskBadge, ActionBadge } from '../components/RiskBadge'
import { Clock, ChevronRight } from 'lucide-react'

export default function History() {
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getHistory(50)
      .then(r => setHistory(r.data))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="text-center py-20 text-gray-400 text-sm">Loading…</div>

  return (
    <div className="space-y-6 fade-in">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Analysis History</h1>
        <p className="text-gray-500 text-sm mt-1">{history.length} queries recorded</p>
      </div>

      <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
        {history.length === 0 ? (
          <div className="p-10 text-center text-gray-400 text-sm">
            No analyses yet. <Link to="/analyze" className="text-blue-600 hover:underline">Start one →</Link>
          </div>
        ) : (
          <div className="divide-y">
            {history.map(q => (
              <Link
                key={q.query_id}
                to={`/analyze?id=${q.query_id}`}
                className="flex items-center gap-4 px-5 py-4 hover:bg-gray-50 transition-colors"
              >
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">{q.question}</p>
                  <div className="flex items-center gap-2 mt-1">
                    <Clock size={11} className="text-gray-400" />
                    <span className="text-xs text-gray-400">{new Date(q.created_at).toLocaleString()}</span>
                    {q.completed_at && (
                      <span className="text-xs text-gray-300">
                        · {((new Date(q.completed_at) - new Date(q.created_at)) / 1000).toFixed(0)}s
                      </span>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  <span className={`text-xs px-2 py-0.5 rounded-full ${
                    q.status === 'completed' ? 'bg-green-50 text-green-700' :
                    q.status === 'failed' ? 'bg-red-50 text-red-700' :
                    'bg-gray-100 text-gray-500'
                  }`}>{q.status}</span>
                  <RiskBadge level={q.risk_level} />
                  <ActionBadge action={q.recommendation_action} />
                  <ChevronRight size={16} className="text-gray-300" />
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
