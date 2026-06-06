import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Upload, MessageSquare, History,
  Users, Calculator, BarChart3, Server
} from 'lucide-react'

const links = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/analyze', icon: MessageSquare, label: 'Analyze' },
  { to: '/documents', icon: Upload, label: 'Documents' },
  { to: '/customers', icon: Users, label: 'Customers' },
  { to: '/simulator', icon: Calculator, label: 'Risk Simulator' },
  { to: '/history', icon: History, label: 'History' },
  { to: '/mcp-tools', icon: Server, label: 'MCP Tools' },
]

export default function Sidebar() {
  return (
    <aside className="fixed left-0 top-0 h-screen w-60 bg-[#0f2d52] text-white flex flex-col shadow-xl z-50">
      <div className="px-6 py-5 border-b border-white/10">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-[#c9a227] rounded-lg flex items-center justify-center">
            <BarChart3 size={18} className="text-white" />
          </div>
          <div>
            <p className="font-bold text-sm leading-none">BankAI Analyst</p>
            <p className="text-xs text-blue-200 mt-0.5">Risk & Compliance</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1">
        {links.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all ${
                isActive
                  ? 'bg-white/15 text-white font-medium'
                  : 'text-blue-200 hover:bg-white/10 hover:text-white'
              }`
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="px-4 py-4 border-t border-white/10">
        <div className="flex items-center gap-2 text-xs text-blue-300">
          <Server size={12} />
          <span>MCP Server Active</span>
          <span className="ml-auto w-2 h-2 bg-green-400 rounded-full" />
        </div>
      </div>
    </aside>
  )
}
