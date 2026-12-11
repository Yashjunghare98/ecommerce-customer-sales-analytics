import { useEffect, useState } from 'react'
import { Users, UserPlus, Repeat, Wallet } from 'lucide-react'
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'
import api from '../services/api'
import KpiCard from '../components/KpiCard'
import Card from '../components/Card'
import { Loading, ErrorBox } from '../components/State'

const brl = (n) => 'R$ ' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const num = (n) => Number(n).toLocaleString('en-US')

// Colour a retention cell: darker green = higher retention
const cellColor = (pct) => {
  if (pct >= 100) return '#047857'
  const alpha = Math.min(1, 0.12 + pct / 6)
  return `rgba(16,185,129,${alpha})`
}

function Cohorts({ cells, note }) {
  const cohorts = [...new Set(cells.map((c) => c.cohort))]
  const lookup = Object.fromEntries(cells.map((c) => [`${c.cohort}|${c.month}`, c]))
  return (
    <div>
      <p className="mb-3 text-xs text-slate-400">{note}</p>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-slate-400">
              <th className="p-1 text-left">Cohort</th>
              <th className="p-1 text-right">Size</th>
              {[1, 2, 3, 4, 5, 6].map((m) => <th key={m} className="p-1 text-center">M+{m}</th>)}
            </tr>
          </thead>
          <tbody>
            {cohorts.map((co) => (
              <tr key={co}>
                <td className="p-1 font-medium">{co.slice(0, 7)}</td>
                <td className="p-1 text-right">{num(lookup[`${co}|0`]?.customers ?? 0)}</td>
                {[1, 2, 3, 4, 5, 6].map((m) => {
                  const c = lookup[`${co}|${m}`]
                  return (
                    <td key={m} className="p-0.5">
                      <div className="rounded px-1 py-1.5 text-center" style={{ background: c ? cellColor(c.retention_pct) : '#f1f5f9' }}>
                        {c ? c.retention_pct + '%' : '-'}
                      </div>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default function Customers() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    Promise.all([
      api.get('/customers/summary'),
      api.get('/customers/repeat-distribution'),
      api.get('/customers/segments'),
      api.get('/customers/cohorts'),
    ])
      .then(([s, r, g, c]) => setData({ summary: s.data, repeat: r.data, segments: g.data, cohorts: c.data }))
      .catch(() => setError(true))
  }, [])

  if (error) return <ErrorBox />
  if (!data) return <Loading />
  const { summary: s, repeat, segments, cohorts } = data

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Customer Analytics</h1>
        <p className="text-sm text-slate-500">Customers are real people (customer_unique_id), not per-order IDs.</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Total Customers" value={num(s.total_customers)} icon={Users} />
        <KpiCard label="New (one order)" value={num(s.new_customers)} icon={UserPlus} />
        <KpiCard label="Returning" value={num(s.returning_customers)} hint={`${s.returning_rate}% of customers`} icon={Repeat} />
        <KpiCard label="Observed Customer Value" value={brl(s.observed_clv)} hint="Average spend over the dataset period, not a forecast" icon={Wallet} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Repeat Purchase Analysis" subtitle="Customers by number of orders">
          <div className="h-64">
            <ResponsiveContainer>
              <BarChart data={repeat}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="segment" fontSize={11} />
                <YAxis fontSize={11} tickFormatter={(v) => v / 1000 + 'k'} />
                <Tooltip formatter={(v) => num(v)} />
                <Bar dataKey="customers" fill="#10b981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-2 text-xs text-slate-400">{repeat.map((r) => `${r.segment}: ${r.pct}%`).join('  |  ')}</p>
        </Card>

        <Card title="Customer Segments" subtitle="Rule-based RFM (recency measured from the last order in the dataset)">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-slate-400">
                  <th className="pb-2">Segment</th><th className="pb-2 text-right">Customers</th>
                  <th className="pb-2 text-right">Revenue</th><th className="pb-2 text-right">Avg recency</th>
                </tr>
              </thead>
              <tbody>
                {segments.map((g) => (
                  <tr key={g.segment} className="border-t border-slate-50">
                    <td className="py-2">{g.segment}</td>
                    <td className="py-2 text-right">{num(g.customers)}</td>
                    <td className="py-2 text-right">{brl(g.revenue)}</td>
                    <td className="py-2 text-right">{g.avg_recency_days} d</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      <Card title="Cohort Retention" subtitle="Share of each first-purchase month's customers who ordered again">
        <Cohorts cells={cohorts.cells} note={cohorts.note} />
      </Card>
    </div>
  )
}