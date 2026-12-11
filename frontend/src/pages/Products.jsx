import { useEffect, useState } from 'react'
import { Package, Star, Layers, AlertTriangle } from 'lucide-react'
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Cell
} from 'recharts'
import api from '../services/api'
import KpiCard from '../components/KpiCard'
import Card from '../components/Card'
import { Loading, ErrorBox } from '../components/State'

const brl = (n) => 'R$ ' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const num = (n) => Number(n).toLocaleString('en-US')

const SCORE_COLORS = {
  1: '#ef4444',
  2: '#f97316',
  3: '#eab308',
  4: '#34d399',
  5: '#059669',
}

export default function Products() {
  const [data, setData] = useState(null)
  const [low, setLow] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [lowLoading, setLowLoading] = useState(true)
  const [minOrders, setMinOrders] = useState(20)

  useEffect(() => {
    setLoading(true)
    setError('')
    Promise.all([
      api.get('/products/top', { params: { limit: 10 } }),
      api.get('/products/categories'),
      api.get('/products/reviews'),
    ])
      .then(([top, categories, reviews]) =>
        setData({
          top: top.data,
          categories: categories.data,
          reviews: reviews.data,
        })
      )
      .catch(() => setError('Could not load product analytics. Is the backend running?'))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    setLowLoading(true)
    api
      .get('/products/low-performers', { params: { limit: 10, min_orders: minOrders } })
      .then((res) => setLow(res.data))
      .catch(() => setError('Could not load low-rated products.'))
      .finally(() => setLowLoading(false))
  }, [minOrders])

  if (loading && !data) return <Loading />
  if (error) return <ErrorBox message={error} />

  const topCategory = data.categories[0]
  const totalReviewedOrders = data.reviews.reduce((acc, r) => acc + r.orders, 0)
  const weightedScoreSum = data.reviews.reduce((acc, r) => acc + r.score * r.orders, 0)
  const overallAvgReview = totalReviewedOrders > 0 ? (weightedScoreSum / totalReviewedOrders).toFixed(2) : '0.00'
  const fiveStarPct = data.reviews.find((r) => r.score === 5)?.pct ?? 0

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Product Analytics</h1>
        <p className="text-sm text-slate-500">
          Category revenue, SKU performance, and latest customer review scores per order
        </p>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label="Top Category"
          value={topCategory ? topCategory.category : '-'}
          hint={topCategory ? `${brl(topCategory.revenue)} revenue` : ''}
          icon={Layers}
        />
        <KpiCard
          label="Active Categories"
          value={num(data.categories.length)}
          hint="With valid paid orders"
          icon={Package}
        />
        <KpiCard
          label="Avg Review Score"
          value={`${overallAvgReview} / 5`}
          hint={`${fiveStarPct}% 5-star orders`}
          icon={Star}
        />
        <KpiCard
          label="Reviewed Orders"
          value={num(totalReviewedOrders)}
          hint="Latest review per order"
          icon={AlertTriangle}
        />
      </div>

      {/* Charts Row: Top 10 Categories & Review Score Distribution */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Top 10 Categories by Revenue" subtitle="Excludes cancelled & unavailable orders">
          <div className="h-80">
            <ResponsiveContainer>
              <BarChart data={data.categories.slice(0, 10)} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" fontSize={11} tickFormatter={(v) => `${Math.round(v / 1000)}k`} />
                <YAxis type="category" dataKey="category" width={135} fontSize={11} />
                <Tooltip formatter={(v) => brl(v)} />
                <Bar dataKey="revenue" fill="#10b981" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Review Score Distribution" subtitle="Deduplicated to latest review per order">
          <div className="h-64">
            <ResponsiveContainer>
              <BarChart data={data.reviews}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="score" fontSize={12} tickFormatter={(s) => `${s} ★`} />
                <YAxis fontSize={11} />
                <Tooltip formatter={(v) => num(v)} />
                <Bar dataKey="orders" radius={[6, 6, 0, 0]}>
                  {data.reviews.map((entry) => (
                    <Cell key={entry.score} fill={SCORE_COLORS[entry.score] || '#10b981'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <table className="mt-2 w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-400">
                <th className="pb-1">Rating</th>
                <th className="pb-1 text-right">Orders</th>
                <th className="pb-1 text-right">Share</th>
              </tr>
            </thead>
            <tbody>
              {data.reviews.map((r) => (
                <tr key={r.score} className="border-t border-slate-50">
                  <td className="py-1 font-medium">{r.score} ★</td>
                  <td className="py-1 text-right">{num(r.orders)}</td>
                  <td className="py-1 text-right">{r.pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>

      {/* Tables Row: Top Products & Low Performers */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Top 10 Products by Revenue" subtitle="Highest-grossing individual SKUs">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-left text-xs text-slate-400">
                  <th className="pb-2">Product ID</th>
                  <th className="pb-2">Category</th>
                  <th className="pb-2 text-right">Units</th>
                  <th className="pb-2 text-right">Revenue</th>
                </tr>
              </thead>
              <tbody>
                {data.top.map((p) => (
                  <tr key={p.product_id} className="border-t border-slate-50">
                    <td className="py-2 font-mono text-xs text-slate-600" title={p.product_id}>
                      {p.product_id.slice(0, 8)}...
                    </td>
                    <td className="py-2">{p.category}</td>
                    <td className="py-2 text-right">{num(p.items_sold)}</td>
                    <td className="py-2 text-right font-medium text-emerald-700">{brl(p.revenue)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card
          title="Low-Rated Products"
          subtitle={`Lowest average review among products with ≥ ${minOrders} reviewed orders`}
        >
          <div className="mb-3 flex items-center gap-2">
            <span className="text-xs text-slate-500">Min reviewed orders:</span>
            {[10, 20, 50].map((n) => (
              <button
                key={n}
                onClick={() => setMinOrders(n)}
                className={`rounded-lg px-2.5 py-1 text-xs font-medium transition ${
                  minOrders === n
                    ? 'bg-emerald-600 text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {n}+
              </button>
            ))}
            {lowLoading && <span className="text-xs text-slate-400">Updating...</span>}
          </div>
          <div className={`overflow-x-auto transition-opacity ${lowLoading ? 'opacity-50' : 'opacity-100'}`}>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-left text-xs text-slate-400">
                  <th className="pb-2">Product ID</th>
                  <th className="pb-2">Category</th>
                  <th className="pb-2 text-right">Orders</th>
                  <th className="pb-2 text-right">Avg Rating</th>
                </tr>
              </thead>
              <tbody>
                {low.map((p) => (
                  <tr key={p.product_id} className="border-t border-slate-50">
                    <td className="py-2 font-mono text-xs text-slate-600" title={p.product_id}>
                      {p.product_id.slice(0, 8)}...
                    </td>
                    <td className="py-2">{p.category}</td>
                    <td className="py-2 text-right">{num(p.reviewed_orders)}</td>
                    <td className="py-2 text-right font-semibold text-rose-600">
                      {p.avg_review.toFixed(2)} ★
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      {/* Full Category Performance Table */}
      <Card title="All Categories Performance" subtitle="Complete breakdown of revenue, orders, average price, and rating">
        <div className="max-h-96 overflow-y-auto">
          <table className="w-full text-sm">
            <thead className="sticky top-0 bg-white">
              <tr className="border-b border-slate-200 text-left text-xs text-slate-400">
                <th className="pb-2">Category</th>
                <th className="pb-2 text-right">Orders</th>
                <th className="pb-2 text-right">Units Sold</th>
                <th className="pb-2 text-right">Avg Price</th>
                <th className="pb-2 text-right">Avg Rating</th>
                <th className="pb-2 text-right">Revenue</th>
              </tr>
            </thead>
            <tbody>
              {data.categories.map((c) => (
                <tr key={c.category} className="border-t border-slate-50 hover:bg-slate-50/60">
                  <td className="py-2 font-medium">{c.category}</td>
                  <td className="py-2 text-right">{num(c.orders)}</td>
                  <td className="py-2 text-right">{num(c.items_sold)}</td>
                  <td className="py-2 text-right">{brl(c.avg_price)}</td>
                  <td className="py-2 text-right">
                    {c.avg_review !== null ? `${c.avg_review.toFixed(2)} ★` : '-'}
                  </td>
                  <td className="py-2 text-right font-medium text-emerald-700">{brl(c.revenue)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}