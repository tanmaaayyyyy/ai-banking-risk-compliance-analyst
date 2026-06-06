export function RiskBadge({ level }) {
  const classes = {
    Low: 'bg-green-100 text-green-800 border border-green-200',
    Medium: 'bg-yellow-100 text-yellow-800 border border-yellow-200',
    High: 'bg-red-100 text-red-800 border border-red-200',
    Unknown: 'bg-gray-100 text-gray-600 border border-gray-200',
  }
  return (
    <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${classes[level] || classes.Unknown}`}>
      {level || 'Unknown'}
    </span>
  )
}

export function ActionBadge({ action }) {
  const classes = {
    Approve: 'bg-green-100 text-green-800 border border-green-200',
    Reject: 'bg-red-100 text-red-800 border border-red-200',
    Escalate: 'bg-yellow-100 text-yellow-800 border border-yellow-200',
    Pending: 'bg-indigo-100 text-indigo-800 border border-indigo-200',
  }
  return (
    <span className={`px-3 py-1 rounded-full text-sm font-bold ${classes[action] || classes.Pending}`}>
      {action || 'Pending'}
    </span>
  )
}

export function ComplianceBadge({ status }) {
  const classes = {
    Compliant: 'bg-green-100 text-green-800',
    'Non-Compliant': 'bg-red-100 text-red-800',
    'Requires Review': 'bg-yellow-100 text-yellow-800',
    Unknown: 'bg-gray-100 text-gray-600',
  }
  return (
    <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${classes[status] || classes.Unknown}`}>
      {status || 'Unknown'}
    </span>
  )
}

export function RiskMeter({ score }) {
  const pct = Math.min(100, Math.max(0, score))
  const color = pct < 40 ? '#16a34a' : pct < 70 ? '#d97706' : '#dc2626'
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs text-gray-500">
        <span>Risk Score</span>
        <span className="font-bold" style={{ color }}>{pct.toFixed(0)}/100</span>
      </div>
      <div className="h-2.5 bg-gray-200 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
    </div>
  )
}
