import { useState } from 'react'
import { predictApproval } from '../api'
import { RiskBadge, RiskMeter } from '../components/RiskBadge'
import { Calculator, AlertCircle, CheckCircle, XCircle, ArrowRight } from 'lucide-react'

const DEFAULTS = {
  credit_score: 720,
  annual_income_lakhs: 20,
  loan_amount_lakhs: 50,
  existing_debt_lakhs: 5,
  employment_type: 'business',
  years_in_business: 4,
  kyc_status: 'complete',
  aml_status: 'clear',
  loan_type: 'business',
}

function Field({ label, children, hint }) {
  return (
    <div className="space-y-1.5">
      <label className="text-sm font-medium text-gray-700">{label}</label>
      {children}
      {hint && <p className="text-xs text-gray-400">{hint}</p>}
    </div>
  )
}

function Input({ ...props }) {
  return (
    <input
      className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      {...props}
    />
  )
}

function Select({ children, ...props }) {
  return (
    <select
      className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      {...props}
    >
      {children}
    </select>
  )
}

export default function Simulator() {
  const [form, setForm] = useState(DEFAULTS)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const set = (key, val) => setForm(f => ({ ...f, [key]: val }))

  const handleSubmit = async e => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const r = await predictApproval({
        ...form,
        credit_score: Number(form.credit_score),
        annual_income_lakhs: Number(form.annual_income_lakhs),
        loan_amount_lakhs: Number(form.loan_amount_lakhs),
        existing_debt_lakhs: Number(form.existing_debt_lakhs),
        years_in_business: Number(form.years_in_business),
      })
      setResult(r.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Prediction failed')
    } finally {
      setLoading(false)
    }
  }

  const actionIcon = action =>
    action?.includes('Approve') ? <CheckCircle size={20} className="text-green-600" />
    : action?.includes('Reject') ? <XCircle size={20} className="text-red-600" />
    : <AlertCircle size={20} className="text-yellow-600" />

  const actionColor = action =>
    action?.includes('Approve') ? 'border-green-200 bg-green-50'
    : action?.includes('Reject') ? 'border-red-200 bg-red-50'
    : 'border-yellow-200 bg-yellow-50'

  return (
    <div className="space-y-6 fade-in">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Risk Simulator</h1>
        <p className="text-gray-500 text-sm mt-1">Instant loan approval prediction based on customer parameters</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Form */}
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border shadow-sm p-6 space-y-5">
          <h2 className="font-semibold text-gray-900">Customer & Loan Parameters</h2>

          <div className="grid grid-cols-2 gap-4">
            <Field label="Credit Score" hint="300–900">
              <Input type="number" min="300" max="900" value={form.credit_score}
                onChange={e => set('credit_score', e.target.value)} />
            </Field>
            <Field label="Annual Income (₹ lakhs)">
              <Input type="number" min="0" step="0.5" value={form.annual_income_lakhs}
                onChange={e => set('annual_income_lakhs', e.target.value)} />
            </Field>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <Field label="Loan Amount (₹ lakhs)">
              <Input type="number" min="0" step="0.5" value={form.loan_amount_lakhs}
                onChange={e => set('loan_amount_lakhs', e.target.value)} />
            </Field>
            <Field label="Existing Debt (₹ lakhs)">
              <Input type="number" min="0" step="0.5" value={form.existing_debt_lakhs}
                onChange={e => set('existing_debt_lakhs', e.target.value)} />
            </Field>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <Field label="Employment Type">
              <Select value={form.employment_type} onChange={e => set('employment_type', e.target.value)}>
                <option value="salaried">Salaried</option>
                <option value="self-employed">Self-Employed</option>
                <option value="business">Business Owner</option>
              </Select>
            </Field>
            <Field label="Years in Business">
              <Input type="number" min="0" value={form.years_in_business}
                onChange={e => set('years_in_business', e.target.value)} />
            </Field>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <Field label="KYC Status">
              <Select value={form.kyc_status} onChange={e => set('kyc_status', e.target.value)}>
                <option value="complete">Complete</option>
                <option value="pending">Pending</option>
                <option value="incomplete">Incomplete</option>
              </Select>
            </Field>
            <Field label="AML Status">
              <Select value={form.aml_status} onChange={e => set('aml_status', e.target.value)}>
                <option value="clear">Clear</option>
                <option value="flagged">Flagged</option>
                <option value="under_review">Under Review</option>
              </Select>
            </Field>
          </div>

          {error && (
            <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-3 flex items-center gap-2">
              <AlertCircle size={14} /> {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full flex items-center justify-center gap-2 bg-[#0f2d52] hover:bg-[#1e4d91] text-white font-medium py-2.5 rounded-lg transition-colors disabled:opacity-50"
          >
            <Calculator size={16} />
            {loading ? 'Calculating…' : 'Predict Approval'}
            {!loading && <ArrowRight size={16} />}
          </button>
        </form>

        {/* Result */}
        <div className="space-y-4">
          {result ? (
            <div className="space-y-4 fade-in">
              {/* Main Decision */}
              <div className={`rounded-xl border p-6 ${actionColor(result.recommendation)}`}>
                <div className="flex items-center gap-3 mb-4">
                  {actionIcon(result.recommendation)}
                  <h3 className="font-bold text-gray-900">{result.recommendation}</h3>
                </div>
                <div className="space-y-4">
                  <div className="flex items-center gap-4">
                    <div className="flex-1">
                      <p className="text-xs text-gray-500 mb-1">Approval Probability</p>
                      <div className="flex items-baseline gap-1">
                        <span className="text-3xl font-bold text-gray-900">{result.approval_probability_pct}</span>
                        <span className="text-gray-500">%</span>
                      </div>
                    </div>
                    <div className="text-right">
                      <RiskBadge level={result.risk_level} />
                    </div>
                  </div>
                  <RiskMeter score={result.risk_score} />
                </div>
              </div>

              {/* Key Factors */}
              {result.key_factors?.length > 0 && (
                <div className="bg-white rounded-xl border shadow-sm p-5">
                  <h4 className="font-semibold text-gray-900 text-sm mb-3">Key Factors</h4>
                  <ul className="space-y-2">
                    {result.key_factors.map((f, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm text-gray-700">
                        <span className="text-gray-300 mt-0.5">•</span>
                        {f}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Conditions */}
              {result.conditions?.length > 0 && (
                <div className="bg-yellow-50 rounded-xl border border-yellow-200 p-5">
                  <h4 className="font-semibold text-yellow-900 text-sm mb-3">Conditions for Approval</h4>
                  <ul className="space-y-2">
                    {result.conditions.map((c, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm text-yellow-800">
                        <AlertCircle size={14} className="mt-0.5 flex-shrink-0" />
                        {c}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <div className="bg-white rounded-xl border shadow-sm p-10 text-center text-gray-400">
              <Calculator size={40} className="mx-auto mb-3 opacity-30" />
              <p className="text-sm">Fill in the parameters and click Predict Approval</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
