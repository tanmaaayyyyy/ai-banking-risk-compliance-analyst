import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getStats, getHistory } from '../api'
import { RiskBadge, ActionBadge } from '../components/RiskBadge'
import { BarChart3, FileText, Users, TrendingUp, CheckCircle, XCircle, AlertTriangle, Clock } from 'lucide-react'

function StatCard({ icon: Icon, label, value, color = 'blue', sub }) {
  const colors = {
    blue: 'bg-blue-50 text-blue-600',
    green: 'bg-green-50 text-green-600',
    red: 'bg-red-50 text-red-600',
    yellow: 'bg-yellow-50 text-yellow-600',
  }
  return (
    <div className="bg-white rounded-xl border p-5 shadow-sm">
      <div className="flex items-center justify-between mb-3">
        <p className="text-sm text-gray-500">{label}</p>
        <div className={`p-2 rounded-lg ${colors[color]}`}>
          <Icon size={18} />
        </div>
      </div>
      <p className="text-2xl font-bold text-gray-900">{value ?? '—'}</p>
      {sub && <p className="text-xs text-gray-400 mt-1">{sub}</p>}
    </div>
  )
}

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [recent, setRecent] = useState([])

  useEffect(() => {
    getStats().then(r => setStats(r.data)).catch(() => {})
    getHistory(5).then(r => setRecent(r.data)).catch(() => {})
  }, [])

  const approvals = recent.filter(q => q.recommendation_action === 'Approve').length
  const rejections = recent.filter(q => q.recommendation_action === 'Reject').length

  return (
    <div className="space-y-6 fade-in">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500 text-sm mt-1">AI Banking Risk & Compliance Analyst — Overview</p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={BarChart3} label="Total Queries" value={stats?.total_queries} color="blue" />
        <StatCard icon={CheckCircle} label="Completed" value={stats?.completed_queries} color="green" />
        <StatCard icon={Clock} label="Pending" value={stats?.pending_queries} color="yellow" />
        <StatCard icon={TrendingUp} label="Approvals (Recent)" value={approvals} color="green" sub="Last 5 queries" />
      </div>

      {/* Agent Pipeline Diagram */}
      <div className="bg-white rounded-xl border p-6 shadow-sm">
        <h2 className="font-semibold text-gray-900 mb-4">Multi-Agent Pipeline</h2>
        <div className="flex items-center gap-2 overflow-x-auto pb-2">
          {[
            { label: 'Research Agent', desc: 'Document retrieval & synthesis', color: 'bg-blue-500' },
            { label: 'Compliance Agent', desc: 'KYC · AML · RBI checks', color: 'bg-purple-500' },
            { label: 'Risk Agent', desc: 'Credit · Market · Operational risk', color: 'bg-orange-500' },
            { label: 'Recommendation Agent', desc: 'Final decision synthesis', color: 'bg-green-500' },
          ].map((agent, i, arr) => (
            <div key={agent.label} className="flex items-center gap-2 flex-shrink-0">
              <div className="text-center">
                <div className={`${agent.color} text-white rounded-xl px-4 py-3 min-w-[140px]`}>
                  <p className="font-semibold text-sm">{agent.label}</p>
                  <p className="text-xs opacity-80 mt-0.5">{agent.desc}</p>
                </div>
              </div>
              {i < arr.length - 1 && (
                <div className="text-gray-300 font-bold text-xl">→</div>
              )}
            </div>
          ))}
        </div>
        <p className="text-xs text-gray-400 mt-3 text-center">
          Powered by LangGraph · RAG (ChromaDB + pgvector) · MCP Tools · FastAPI
        </p>
      </div>

      {/* Recent Queries */}
      <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
        <div className="flex items-center justify-between p-5 border-b">
          <h2 className="font-semibold text-gray-900">Recent Analyses</h2>
          <Link to="/history" className="text-sm text-blue-600 hover:underline">View all →</Link>
        </div>
        {recent.length === 0 ? (
          <div className="p-8 text-center text-gray-400 text-sm">
            No analyses yet.{' '}
            <Link to="/analyze" className="text-blue-600 hover:underline">Start your first analysis →</Link>
          </div>
        ) : (
          <div className="divide-y">
            {recent.map(q => (
              <Link key={q.query_id} to={`/analyze?id=${q.query_id}`} className="block px-5 py-4 hover:bg-gray-50">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">{q.question}</p>
                    <p className="text-xs text-gray-400 mt-0.5">
                      {new Date(q.created_at).toLocaleString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <RiskBadge level={q.risk_level} />
                    <ActionBadge action={q.recommendation_action} />
                  </div>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { to: '/analyze', icon: BarChart3, label: 'New Analysis', desc: 'Ask compliance or risk questions', color: 'blue' },
          { to: '/documents', icon: FileText, label: 'Upload Policy', desc: 'Add RBI circulars, loan policies', color: 'purple' },
          { to: '/simulator', icon: TrendingUp, label: 'Risk Simulator', desc: 'Instant loan approval prediction', color: 'green' },
        ].map(({ to, icon: Icon, label, desc, color }) => (
          <Link key={to} to={to} className="bg-white rounded-xl border p-5 shadow-sm hover:shadow-md transition-shadow group">
            <div className={`w-10 h-10 bg-${color}-50 rounded-lg flex items-center justify-center mb-3 group-hover:bg-${color}-100`}>
              <Icon size={20} className={`text-${color}-600`} />
            </div>
            <p className="font-semibold text-gray-900 text-sm">{label}</p>
            <p className="text-xs text-gray-500 mt-1">{desc}</p>
          </Link>
        ))}
      </div>
    </div>
  )
}
