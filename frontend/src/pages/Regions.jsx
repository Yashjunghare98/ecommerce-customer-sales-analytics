import { useEffect, useState } from 'react'
import { MapPin, DollarSign, Users, Truck, Info } from 'lucide-react'
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid
} from 'recharts'
import api from '../services/api'
import KpiCard from '../components/KpiCard'
import Card from '../components/Card'
import { Loading, ErrorBox } from '../components/State'

const brl = (n) => 'R$ ' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const num = (n) => Number(n).toLocaleString('en-US')

const SOUTHEAST = new Set(['SP', 'RJ', 'MG', 'ES'])

// Simplified Brazil mainland boundary outline in [lng, lat] for SVG context
const BRAZIL_OUTLINE = [
  [-60.2, 5.2], [-51.5, 4.3], [-48.5, -1.2], [-41.8, -2.8], [-35.0, -5.8],
  [-34.8, -8.1], [-38.5, -13.0], [-39.2, -17.8], [-40.3, -20.3], [-42.0, -22.9],
  [-46.3, -23.9], [-48.6, -25.6], [-50.1, -30.0], [-53.4, -33.7], [-57.6, -30.2],
  [-54.6, -25.5], [-57.9, -22.1], [-58.0, -17.8], [-60.4, -13.6], [-65.3, -10.5],
  [-73.8, -7.5], [-70.0, -4.2], [-67.0, 1.8], [-60.2, 5.2],
]

// Project Brazil lat/lng (lng: -74 to -34, lat: -34 to +6) into a 420x420 SVG viewport
function projectBrazil(lng, lat) {
  const x = ((lng - -74.5) / (-33.5 - -74.5)) * 380 + 20
  const y = ((6.0 - lat) / (6.0 - -34.5)) * 380 + 20
  return [x, y]
}

export default function Regions() {
  const [states, setStates] = useState([])
  const [cities, setCities] = useState([])
  const [geo, setGeo] = useState(null)
  const [selectedState, setSelectedState] = useState('')
  const [hoveredState, setHoveredState] = useState(null)
  const [loading, setLoading] = useState(true)
  const [citiesLoading, setCitiesLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    setLoading(true)
    setError('')
    Promise.all([
      api.get('/regions/states'),
      api.get('/regions/geo-coverage'),
    ])
      .then(([stRes, geoRes]) => {
        setStates(stRes.data)
        setGeo(geoRes.data)
      })
      .catch(() => setError('Could not load regional analytics. Is the backend running?'))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    setCitiesLoading(true)
    const params = { limit: 15 }
    if (selectedState) params.state = selectedState
    api
      .get('/regions/cities', { params })
      .then((res) => setCities(res.data))
      .catch(() => setError('Could not load city breakdown.'))
      .finally(() => setCitiesLoading(false))
  }, [selectedState])

  if (loading && states.length === 0) return <Loading />
  if (error) return <ErrorBox message={error} />

  const topState = states[0]
  const southeastShare = states
    .filter((s) => SOUTHEAST.has(s.state))
    .reduce((acc, s) => acc + s.revenue_share_pct, 0)
    .toFixed(1)
  const maxRevenue = topState ? topState.revenue : 1

  const outlinePoints = BRAZIL_OUTLINE
    .map(([lng, lat]) => projectBrazil(lng, lat).join(','))
    .join(' ')

  const activeInfo = hoveredState || states.find((s) => s.state === selectedState) || topState

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Regional Analytics</h1>
          <p className="text-sm text-slate-500">
            State &amp; city revenue distribution, customer concentration, and delivery speed across Brazil
          </p>
        </div>

        <div className="flex items-center gap-2">
          <label className="text-xs text-slate-500" htmlFor="state-filter">Filter cities by state:</label>
          <select
            id="state-filter"
            value={selectedState}
            onChange={(e) => setSelectedState(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm outline-none focus:border-emerald-500"
          >
            <option value="">All States (Brazil)</option>
            {states.map((s) => (
              <option key={s.state} value={s.state}>
                {s.state} — {brl(s.revenue)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Data Limitation Banner */}
      {geo && (
        <div className="flex items-start gap-2.5 rounded-xl bg-emerald-50/80 px-4 py-2.5 text-xs text-emerald-900">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
          <span>
            State map coordinates use average zip-prefix latitude/longitude from the geolocation table.{' '}
            <strong>{num(geo.missing_geo_records)}</strong> customer order records ({num(geo.missing_geo_unique_customers)} unique customers) lack zip coordinates in geolocation and are included in state totals via their customer state code.
          </span>
        </div>
      )}

      {/* KPI Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label="Top State"
          value={topState ? `${topState.state} (${topState.revenue_share_pct}%)` : '-'}
          hint={topState ? `${brl(topState.revenue)} revenue` : ''}
          icon={DollarSign}
        />
        <KpiCard
          label="Southeast Share"
          value={`${southeastShare}%`}
          hint="SP, RJ, MG & ES combined"
          icon={MapPin}
        />
        <KpiCard
          label="Active States"
          value={num(states.length)}
          hint="All 26 states + Federal District (DF)"
          icon={Users}
        />
        <KpiCard
          label="Fastest Delivery"
          value={
            states.length
              ? `${[...states].sort((a, b) => (a.avg_delivery_days ?? 99) - (b.avg_delivery_days ?? 99))[0].state} (${[...states].sort((a, b) => (a.avg_delivery_days ?? 99) - (b.avg_delivery_days ?? 99))[0].avg_delivery_days}d)`
              : '-'
          }
          hint="Lowest state average delivery time"
          icon={Truck}
        />
      </div>

      {/* Brazil Map + Top 10 States Chart */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card
          title="Brazil Revenue & Customer Map (State Level)"
          subtitle="Bubble size scales with revenue. Click a state to filter cities."
        >
          <div className="flex flex-col items-center">
            <svg viewBox="0 0 420 420" className="h-80 w-full max-w-md rounded-xl bg-slate-50/70">
              <polygon
                points={outlinePoints}
                fill="#ecfdf5"
                stroke="#6ee7b7"
                strokeWidth="2"
                strokeLinejoin="round"
              />
              {states
                .filter((s) => s.lat !== null && s.lng !== null)
                .map((s) => {
                  const [cx, cy] = projectBrazil(s.lng, s.lat)
                  const r = Math.max(6, Math.sqrt(s.revenue / maxRevenue) * 28)
                  const isSelected = selectedState === s.state
                  return (
                    <g
                      key={s.state}
                      className="cursor-pointer"
                      onClick={() => setSelectedState(isSelected ? '' : s.state)}
                      onMouseEnter={() => setHoveredState(s)}
                      onMouseLeave={() => setHoveredState(null)}
                    >
                      <circle
                        cx={cx}
                        cy={cy}
                        r={r}
                        fill={isSelected ? '#047857' : '#10b981'}
                        fillOpacity={isSelected ? 0.9 : 0.65}
                        stroke={isSelected ? '#064e3b' : '#059669'}
                        strokeWidth={isSelected ? 2.5 : 1.5}
                      />
                      <text
                        x={cx}
                        y={cy + 3.5}
                        textAnchor="middle"
                        fontSize={r > 12 ? 10 : 8.5}
                        fontWeight="700"
                        fill="#064e3b"
                      >
                        {s.state}
                      </text>
                    </g>
                  )
                })}
            </svg>

            {activeInfo && (
              <div className="mt-3 flex w-full flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50 px-3.5 py-2 text-xs">
                <span className="font-semibold text-slate-800">
                  State: {activeInfo.state} ({activeInfo.revenue_share_pct}% of revenue)
                </span>
                <span className="text-slate-600">
                  {brl(activeInfo.revenue)} · {num(activeInfo.customers)} customers · {activeInfo.avg_delivery_days ?? '-'}d avg delivery
                </span>
              </div>
            )}
          </div>
        </Card>

        <Card title="Top 10 States by Revenue" subtitle="Excludes cancelled & unavailable orders">
          <div className="h-96">
            <ResponsiveContainer>
              <BarChart data={states.slice(0, 10)} layout="vertical" margin={{ left: 10, right: 15 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" fontSize={11} tickFormatter={(v) => `${(v / 1_000_000).toFixed(1)}M`} />
                <YAxis type="category" dataKey="state" width={40} fontSize={12} />
                <Tooltip formatter={(v) => brl(v)} />
                <Bar dataKey="revenue" fill="#10b981" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Top Cities + All States Table */}
      <div className="grid gap-6 lg:grid-cols-5">
        <div className="lg:col-span-2">
          <Card
            title={selectedState ? `Top Cities in ${selectedState}` : 'Top 15 Cities by Revenue'}
            subtitle={selectedState ? 'Click "All States" above to reset' : 'Click any state on the map to filter'}
          >
            <div className={`overflow-x-auto transition-opacity ${citiesLoading ? 'opacity-50' : 'opacity-100'}`}>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-100 text-left text-xs text-slate-400">
                    <th className="pb-2">City</th>
                    <th className="pb-2">State</th>
                    <th className="pb-2 text-right">Customers</th>
                    <th className="pb-2 text-right">Revenue</th>
                  </tr>
                </thead>
                <tbody>
                  {cities.map((c) => (
                    <tr key={`${c.city}-${c.state}`} className="border-t border-slate-50">
                      <td className="py-2 font-medium">{c.city}</td>
                      <td className="py-2 text-slate-500">{c.state}</td>
                      <td className="py-2 text-right">{num(c.customers)}</td>
                      <td className="py-2 text-right font-medium text-emerald-700">{brl(c.revenue)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>

        <div className="lg:col-span-3">
          <Card title="All States Performance" subtitle="Revenue, customer count, AOV, and delivery performance by state">
            <div className="max-h-[460px] overflow-y-auto">
              <table className="w-full text-sm">
                <thead className="sticky top-0 bg-white">
                  <tr className="border-b border-slate-200 text-left text-xs text-slate-400">
                    <th className="pb-2">State</th>
                    <th className="pb-2 text-right">Customers</th>
                    <th className="pb-2 text-right">Orders</th>
                    <th className="pb-2 text-right">AOV</th>
                    <th className="pb-2 text-right">Avg Deliv.</th>
                    <th className="pb-2 text-right">Late %</th>
                    <th className="pb-2 text-right">Revenue</th>
                  </tr>
                </thead>
                <tbody>
                  {states.map((s) => (
                    <tr
                      key={s.state}
                      onClick={() => setSelectedState(selectedState === s.state ? '' : s.state)}
                      className={`cursor-pointer border-t border-slate-50 hover:bg-emerald-50/50 ${
                        selectedState === s.state ? 'bg-emerald-50' : ''
                      }`}
                    >
                      <td className="py-2 font-semibold">{s.state}</td>
                      <td className="py-2 text-right">{num(s.customers)}</td>
                      <td className="py-2 text-right">{num(s.orders)}</td>
                      <td className="py-2 text-right">{brl(s.avg_order_value)}</td>
                      <td className="py-2 text-right">
                        {s.avg_delivery_days !== null ? `${s.avg_delivery_days}d` : '-'}
                      </td>
                      <td className="py-2 text-right">{s.late_delivery_pct}%</td>
                      <td className="py-2 text-right font-medium text-emerald-700">{brl(s.revenue)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}