    import { useEffect, useState } from 'react'
    import { DollarSign, ShoppingCart, Receipt } from 'lucide-react'
    import {
    ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid,
    BarChart, Bar, PieChart, Pie, Cell, Legend,
    } from 'recharts'
    import api from '../services/api'
    import KpiCard from '../components/KpiCard'
    import Card from '../components/Card'
    import { Loading, ErrorBox } from '../components/State'

    const brl = (n) => 'R$ ' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
    const num = (n) => Number(n).toLocaleString('en-US')
    const COLORS = ['#059669', '#10b981', '#34d399', '#6ee7b7', '#a7f3d0']
    const GRANULARITIES = [['day', 'Daily'], ['week', 'Weekly'], ['month', 'Monthly']]

    const growthHint = (g, prevOrders) =>
    g === null || g === undefined || prevOrders < 500
        ? 'No comparable previous period'
        : `${g >= 0 ? '+' : ''}${g}% vs previous period`

    export default function Sales() {
    const [start, setStart] = useState('2017-01-01')
    const [end, setEnd] = useState('2018-08-31')
    const [granularity, setGranularity] = useState('month')
    const [data, setData] = useState(null)
    const [error, setError] = useState('')
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        if (!start || !end) return
        if (start > end) { setError('Start date must not be after end date.'); return }
        setError('')
        setLoading(true)
        const params = { start, end }
        Promise.all([
        api.get('/sales/summary', { params }),
        api.get('/sales/trend', { params: { ...params, granularity } }),
        api.get('/sales/payment-methods', { params }),
        api.get('/sales/categories', { params: { ...params, limit: 10 } }),
        ])
        .then(([s, t, p, c]) => setData({ summary: s.data, trend: t.data, payments: p.data, categories: c.data }))
        .catch(() => setError('Could not load data. Is the backend running?'))
        .finally(() => setLoading(false))
    }, [start, end, granularity])

    const s = data?.summary
    const outsideFull = start < '2017-01-01' || end > '2018-08-31'
    const dateInput = 'rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500'

    return (
        <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
            <h1 className="text-2xl font-bold">Sales Analytics</h1>
            <p className="text-sm text-slate-500">Revenue = item prices on orders not cancelled or unavailable (freight excluded).</p>
            </div>
            <div className="flex flex-wrap items-end gap-3">
            <label className="text-xs text-slate-500">From
                <input type="date" className={dateInput + ' mt-1 block'} value={start} min="2016-09-01" max="2018-10-31" onChange={(e) => setStart(e.target.value)} />
            </label>
            <label className="text-xs text-slate-500">To
                <input type="date" className={dateInput + ' mt-1 block'} value={end} min="2016-09-01" max="2018-10-31" onChange={(e) => setEnd(e.target.value)} />
            </label>
            </div>
        </div>

        {outsideFull && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-amber-50 px-4 py-2.5 text-sm text-amber-800">
          <span>
            The selected range includes sparse or partial months outside Jan 2017 – Aug 2018, so trend edges and growth figures are hidden or muted.
          </span>
          <button
            type="button"
            onClick={() => { setStart('2017-01-01'); setEnd('2018-08-31') }}
            className="rounded-lg bg-amber-600 px-3 py-1 text-xs font-semibold text-white transition hover:bg-amber-700"
          >
            Reset to Full Months
          </button>
        </div>
      )}

        {s && (
            <>
            <div className="grid gap-4 sm:grid-cols-3">
                <KpiCard label="Revenue" value={brl(s.revenue)} hint={growthHint(s.revenue_growth_pct, s.previous.orders)} icon={DollarSign} />
                <KpiCard label="Orders" value={num(s.orders)} hint={growthHint(s.orders_growth_pct, s.previous.orders)} icon={ShoppingCart} />
                <KpiCard label="Average Order Value" value={brl(s.avg_order_value)} hint={growthHint(s.aov_growth_pct, s.previous.orders)} icon={Receipt} />
            </div>
            <p className="-mt-3 text-xs text-slate-400">
                Previous period: {s.previous_start} to {s.previous_end} (same length as the selected range).
            </p>

            <Card title="Revenue Trend">
                <div className="mb-3 flex gap-2">
                {GRANULARITIES.map(([k, label]) => (
                    <button key={k} onClick={() => setGranularity(k)}
                    className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${granularity === k ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>
                    {label}
                    </button>
                ))}
                </div>
                <div className="h-72">
                <ResponsiveContainer>
                    <LineChart data={data.trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="period" fontSize={11} tickFormatter={(v) => (granularity === 'month' ? v.slice(0, 7) : v.slice(2))} minTickGap={30} />
                    <YAxis fontSize={11} tickFormatter={(v) => (v >= 1000 ? v / 1000 + 'k' : v)} />
                    <Tooltip formatter={(v) => brl(v)} />
                    <Line type="monotone" dataKey="revenue" stroke="#059669" strokeWidth={2.5} dot={false} />
                    </LineChart>
                </ResponsiveContainer>
                </div>
            </Card>

            <div className="grid gap-6 lg:grid-cols-2">
                <Card title="Order Volume" subtitle="Orders per period">
                <div className="h-64">
                    <ResponsiveContainer>
                    <BarChart data={data.trend}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="period" fontSize={11} tickFormatter={(v) => (granularity === 'month' ? v.slice(0, 7) : v.slice(2))} minTickGap={30} />
                        <YAxis fontSize={11} />
                        <Tooltip formatter={(v) => num(v)} />
                        <Bar dataKey="orders" fill="#10b981" radius={[4, 4, 0, 0]} />
                    </BarChart>
                    </ResponsiveContainer>
                </div>
                </Card>

                <Card title="Average Order Value" subtitle="Revenue / orders per period">
                <div className="h-64">
                    <ResponsiveContainer>
                    <LineChart data={data.trend}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="period" fontSize={11} tickFormatter={(v) => (granularity === 'month' ? v.slice(0, 7) : v.slice(2))} minTickGap={30} />
                        <YAxis fontSize={11} />
                        <Tooltip formatter={(v) => brl(v)} />
                        <Line type="monotone" dataKey="avg_order_value" stroke="#047857" strokeWidth={2} dot={false} />
                    </LineChart>
                    </ResponsiveContainer>
                </div>
                </Card>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
                <Card title="Payment Methods" subtitle="Share of payment value. Payment value includes freight, so it is higher than revenue.">
                <div className="h-64">
                    <ResponsiveContainer>
                    <PieChart>
                        <Pie data={data.payments.filter((p) => p.total_value > 0)} dataKey="total_value" nameKey="payment_type" outerRadius={90} innerRadius={50}>
                        {data.payments.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                        </Pie>
                        <Tooltip formatter={(v) => brl(v)} />
                        <Legend />
                    </PieChart>
                    </ResponsiveContainer>
                </div>
                <table className="mt-2 w-full text-sm">
                    <thead><tr className="text-left text-xs text-slate-400"><th className="pb-1">Type</th><th className="pb-1 text-right">Payments</th><th className="pb-1 text-right">Share</th></tr></thead>
                    <tbody>
                    {data.payments.map((p) => (
                        <tr key={p.payment_type} className="border-t border-slate-50">
                        <td className="py-1.5">{p.payment_type}</td>
                        <td className="py-1.5 text-right">{num(p.payments)}</td>
                        <td className="py-1.5 text-right">{p.pct_value}%</td>
                        </tr>
                    ))}
                    </tbody>
                </table>
                </Card>

                <Card title="Category-wise Sales" subtitle="Top 10 categories by revenue in the selected range">
                <div className="h-96">
                    <ResponsiveContainer>
                    <BarChart data={data.categories} layout="vertical" margin={{ left: 30 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis type="number" fontSize={11} tickFormatter={(v) => v / 1000 + 'k'} />
                        <YAxis type="category" dataKey="category" width={130} fontSize={11} />
                        <Tooltip formatter={(v) => brl(v)} />
                        <Bar dataKey="revenue" fill="#10b981" radius={[0, 6, 6, 0]} />
                    </BarChart>
                    </ResponsiveContainer>
                </div>
                </Card>
            </div>
            </>
        )}
        </div>
    )
    }