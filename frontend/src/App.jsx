import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import Dashboard from './pages/Dashboard'
import Analyze from './pages/Analyze'
import Documents from './pages/Documents'
import Customers from './pages/Customers'
import Simulator from './pages/Simulator'
import History from './pages/History'
import McpTools from './pages/McpTools'

export default function App() {
  return (
    <BrowserRouter>
      <div style={{ display: 'flex', minHeight: '100vh', background: '#f8fafc' }}>
        <Sidebar />
        <main style={{ flex: 1, marginLeft: '240px', padding: '32px', maxWidth: '1200px' }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/analyze" element={<Analyze />} />
            <Route path="/documents" element={<Documents />} />
            <Route path="/customers" element={<Customers />} />
            <Route path="/simulator" element={<Simulator />} />
            <Route path="/history" element={<History />} />
            <Route path="/mcp-tools" element={<McpTools />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
