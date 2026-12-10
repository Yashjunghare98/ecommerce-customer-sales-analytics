import { useEffect, useState } from 'react'
import { DollarSign, ShoppingCart, Receipt, Users, Repeat, Truck } from 'lucide-react'
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar } from 'recharts'
import api from '../services/api'
import KpiCard from '../components/KpiCard'
import Card from '../components/Card'
import { Loading, ErrorBox } from '../components/State'

const brl = (n) => 'R$ ' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const num = (n) => Number(n).toLocaleString('en-US')

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    Promise.all([
      api.get('/dashboard/kpis'),
      api.get('/dashboard/monthly-revenue'),
      api.get('/dashboard/category-revenue'),
      api.get('/dashboard/order-status'),
      api.get('/dashboard/recent-orders'),
    ])
      .then(([k, m, c, s, r]) => setData({ kpis: k.data, monthly: m.data, categories: c.data, status: s.data, recent: r.data }))
      .catch(() => setError(true))
  }, [])

  if (error) return <ErrorBox />
  if (!data) return <Loading />

  const { kpis, categories, status, recent } = data
  const monthly = data.monthly.filter((m) => m.is_full_month)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Executive Dashboard</h1>
        <p className="text-sm text-slate-500">Revenue = item prices on orders that were not cancelled or unavailable (freight excluded).</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <KpiCard label="Total Revenue" value={brl(kpis.total_revenue)} icon={DollarSign} />
        <KpiCard label="Total Orders" value={num(kpis.total_orders)} icon={ShoppingCart} />
        <KpiCard label="Average Order Value" value={brl(kpis.avg_order_value)} icon={Receipt} />
        <KpiCard label="Unique Customers" value={num(kpis.unique_customers)} icon={Users} />
        <KpiCard label="Returning Customer Rate" value={kpis.returning_customer_rate + '%'} hint={`${num(kpis.returning_customers)} repeat buyers`} icon={Repeat} />
        <KpiCard label="Avg Delivery Time" value={kpis.avg_delivery_days + ' days'} hint={`${kpis.pct_late}% delivered late`} icon={Truck} />
      </div>

      <Card title="Monthly Revenue" subtitle="Full months only: Jan 2017 to Aug 2018 (earlier and later months are sparse or partial)">
        <div className="h-72">
          <ResponsiveContainer>
            <LineChart data={monthly}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="month" tickFormatter={(v) => v.slice(0, 7)} fontSize={11} />
              <YAxis tickFormatter={(v) => v / 1000 + 'k'} fontSize={11} />
              <Tooltip formatter={(v) => brl(v)} labelFormatter={(v) => v.slice(0, 7)} />
              <Line type="monotone" dataKey="revenue" stroke="#059669" strokeWidth={2.5} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Top 10 Categories by Revenue">
          <div className="h-80">
            <ResponsiveContainer>
              <BarChart data={categories} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tickFormatter={(v) => v / 1000 + 'k'} fontSize={11} />
                <YAxis type="category" dataKey="category" width={130} fontSize={11} />
                <Tooltip formatter={(v) => brl(v)} />
                <Bar dataKey="revenue" fill="#10b981" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Order Status" subtitle="Share of all 99,441 orders">
          <table className="w-full text-sm">
            <thead><tr className="text-left text-xs text-slate-400"><th className="pb-2">Status</th><th className="pb-2 text-right">Orders</th><th className="pb-2 text-right">Share</th></tr></thead>
            <tbody>
              {status.map((s) => (
                <tr key={s.status} className="border-t border-slate-50">
                  <td className="py-2 capitalize">{s.status}</td>
                  <td className="py-2 text-right">{num(s.orders)}</td>
                  <td className="py-2 text-right">{s.pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>

      <Card title="Recent Orders" subtitle="Latest purchases in the dataset">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead><tr className="text-left text-xs text-slate-400"><th className="pb-2">Order ID</th><th className="pb-2">Status</th><th className="pb-2">Purchased</th><th className="pb-2 text-right">Value</th></tr></thead>
            <tbody>
              {recent.map((o) => (
                <tr key={o.order_id} className="border-t border-slate-50">
                  <td className="py-2 font-mono text-xs">{o.order_id.slice(0, 12)}...</td>
                  <td className="py-2 capitalize">{o.status}</td>
                  <td className="py-2">{o.purchased_at.replace('T', ' ').slice(0, 16)}</td>
                  <td className="py-2 text-right">{brl(o.order_value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}