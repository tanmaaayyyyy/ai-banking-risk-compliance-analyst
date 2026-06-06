import { useState, useEffect } from 'react'
import { listCustomers, createCustomer } from '../api'
import { UserPlus, User, CheckCircle, AlertCircle } from 'lucide-react'

const DEFAULTS = {
  customer_id: '',
  name: '',
  credit_score: 720,
  annual_income: 20,
  existing_loans: 0,
  employment_type: 'business',
  years_in_business: 3,
  industry: 'Retail',
  kyc_status: 'complete',
  aml_status: 'clear',
}

export default function Customers() {
  const [customers, setCustomers] = useState([])
  const [form, setForm] = useState(DEFAULTS)
  const [showForm, setShowForm] = useState(false)
  const [saving, setSaving] = useState(false)
  const [success, setSuccess] = useState(false)

  const load = () => listCustomers().then(r => setCustomers(r.data)).catch(() => {})

  useEffect(() => { load() }, [])

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  const handleSubmit = async e => {
    e.preventDefault()
    setSaving(true)
    try {
      await createCustomer({
        ...form,
        credit_score: Number(form.credit_score),
        annual_income: Number(form.annual_income),
        existing_loans: Number(form.existing_loans),
        years_in_business: Number(form.years_in_business),
      })
      setSuccess(true)
      setForm(DEFAULTS)
      setShowForm(false)
      await load()
      setTimeout(() => setSuccess(false), 3000)
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to save customer')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-6 fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Customer Profiles</h1>
          <p className="text-gray-500 text-sm mt-1">Manage customer data for MCP tool lookups</p>
        </div>
        <button
          onClick={() => setShowForm(s => !s)}
          className="flex items-center gap-2 bg-[#0f2d52] text-white text-sm font-medium px-4 py-2 rounded-lg hover:bg-[#1e4d91]"
        >
          <UserPlus size={15} /> Add Customer
        </button>
      </div>

      {success && (
        <div className="flex items-center gap-2 bg-green-50 border border-green-200 text-green-700 text-sm rounded-xl p-4">
          <CheckCircle size={16} /> Customer profile saved successfully.
        </div>
      )}

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border shadow-sm p-6 space-y-4 fade-in">
          <h2 className="font-semibold text-gray-900">New Customer Profile</h2>
          <div className="grid grid-cols-2 gap-4">
            {[
              { label: 'Customer ID', key: 'customer_id', type: 'text', placeholder: 'CUST001' },
              { label: 'Full Name', key: 'name', type: 'text', placeholder: 'Amit Sharma' },
              { label: 'Credit Score', key: 'credit_score', type: 'number' },
              { label: 'Annual Income (₹ lakhs)', key: 'annual_income', type: 'number' },
              { label: 'Existing Loans (₹ lakhs)', key: 'existing_loans', type: 'number' },
              { label: 'Years in Business', key: 'years_in_business', type: 'number' },
              { label: 'Industry', key: 'industry', type: 'text', placeholder: 'Retail' },
            ].map(({ label, key, type, placeholder }) => (
              <div key={key} className="space-y-1">
                <label className="text-xs font-medium text-gray-600">{label}</label>
                <input
                  type={type}
                  placeholder={placeholder}
                  value={form[key]}
                  onChange={e => set(key, e.target.value)}
                  className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  required
                />
              </div>
            ))}
            {[
              { label: 'Employment Type', key: 'employment_type', options: ['salaried', 'self-employed', 'business'] },
              { label: 'KYC Status', key: 'kyc_status', options: ['complete', 'pending', 'incomplete'] },
              { label: 'AML Status', key: 'aml_status', options: ['clear', 'flagged', 'under_review'] },
            ].map(({ label, key, options }) => (
              <div key={key} className="space-y-1">
                <label className="text-xs font-medium text-gray-600">{label}</label>
                <select
                  value={form[key]}
                  onChange={e => set(key, e.target.value)}
                  className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  {options.map(o => <option key={o} value={o}>{o}</option>)}
                </select>
              </div>
            ))}
          </div>
          <div className="flex gap-3 pt-2">
            <button type="submit" disabled={saving}
              className="bg-[#0f2d52] text-white text-sm font-medium px-4 py-2 rounded-lg hover:bg-[#1e4d91] disabled:opacity-50">
              {saving ? 'Saving…' : 'Save Customer'}
            </button>
            <button type="button" onClick={() => setShowForm(false)}
              className="text-sm text-gray-600 border rounded-lg px-4 py-2 hover:bg-gray-50">
              Cancel
            </button>
          </div>
        </form>
      )}

      <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
        {customers.length === 0 ? (
          <div className="p-10 text-center text-gray-400 text-sm">
            No customer profiles yet. Add one to enable the MCP customer lookup tool.
          </div>
        ) : (
          <div className="divide-y">
            {customers.map(c => (
              <div key={c.id} className="flex items-center gap-4 px-5 py-4">
                <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                  <User size={16} className="text-blue-600" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900">{c.name}</p>
                  <p className="text-xs text-gray-400 mt-0.5">ID: {c.customer_id} · Score: {c.credit_score}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`text-xs px-2 py-0.5 rounded-full ${c.kyc_status === 'complete' ? 'bg-green-50 text-green-700' : 'bg-yellow-50 text-yellow-700'}`}>
                    KYC: {c.kyc_status}
                  </span>
                  <span className={`text-xs px-2 py-0.5 rounded-full ${c.aml_status === 'clear' ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700'}`}>
                    AML: {c.aml_status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
