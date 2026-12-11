import { useEffect, useState } from 'react'
import { FileSpreadsheet, FileText, Download, TrendingUp, Users, Package, MapPin } from 'lucide-react'
import api from '../services/api'
import Card from '../components/Card'
import { Loading, ErrorBox } from '../components/State'

const brl = (n) => 'R$ ' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const num = (n) => Number(n).toLocaleString('en-US')

const REPORTS = [
  {
    id: 'sales',
    title: 'Sales Performance',
    desc: 'Monthly orders, revenue (BRL), and average order value across valid paid orders.',
    icon: TrendingUp,
  },
  {
    id: 'customers',
    title: 'Customer Segments',
    desc: 'Rule-based RFM segments, unique customer counts, total spend, and recency.',
    icon: Users,
  },
  {
    id: 'products',
    title: 'Product Categories',
    desc: 'Category revenue, orders, units sold, average price, and deduplicated review score.',
    icon: Package,
  },
  {
    id: 'regions',
    title: 'Regional Performance',
    desc: 'State-level revenue share, unique customers, AOV, delivery days, and late rate.',
    icon: MapPin,
  },
]

const CURRENCY_COLS = new Set(['revenue', 'avg_order_value', 'avg_spend', 'avg_price'])
const INT_COLS = new Set(['orders', 'customers', 'items_sold', 'avg_recency_days'])
const PCT_COLS = new Set(['late_delivery_pct', 'revenue_share_pct'])

function formatCell(col, val) {
  if (val === null || val === undefined || val === '') return '-'
  if (CURRENCY_COLS.has(col)) return brl(val)
  if (INT_COLS.has(col)) return num(val)
  if (PCT_COLS.has(col)) return `${Number(val).toFixed(2)}%`
  if (col === 'avg_review') return `${Number(val).toFixed(2)} ★`
  if (col === 'avg_delivery_days') return `${Number(val).toFixed(2)}d`
  return String(val)
}

export default function Reports() {
  const [reportType, setReportType] = useState('sales')
  const [start, setStart] = useState('2017-01-01')
  const [end, setEnd] = useState('2018-08-31')
  const [preview, setPreview] = useState(null)
  const [loading, setLoading] = useState(true)
  const [downloading, setDownloading] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (!start || !end) return
    if (start > end) {
      setError('Start date must not be after end date.')
      return
    }
    setLoading(true)
    setError('')
    api
      .get('/reports/preview', { params: { report_type: reportType, start, end } })
      .then((res) => setPreview(res.data))
      .catch(() => setError('Could not load report preview. Is the backend running?'))
      .finally(() => setLoading(false))
  }, [reportType, start, end])

  const handleDownload = async (fmt) => {
    setDownloading(fmt)
    setError('')
    try {
      const res = await api.get('/reports/export', {
        params: { report_type: reportType, fmt, start, end },
        responseType: 'blob',
      })
      const blob = new Blob([res.data], { type: res.headers['content-type'] })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `shopinsight_${reportType}_report.${fmt}`
      document.body.appendChild(a)
      a.click()
      a.remove()
      window.URL.revokeObjectURL(url)
    } catch {
      setError(`Failed to export ${fmt.toUpperCase()} report.`)
    } finally {
      setDownloading('')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Reports &amp; Data Export</h1>
          <p className="text-sm text-slate-500">
            Generate, preview, and download verified analytics reports in CSV or Excel (.xlsx) format
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => handleDownload('csv')}
            disabled={loading || !!downloading}
            className="flex items-center gap-2 rounded-xl border border-emerald-600 bg-white px-4 py-2 text-sm font-medium text-emerald-700 transition hover:bg-emerald-50 disabled:opacity-50"
          >
            <FileText className="h-4 w-4" />
            {downloading === 'csv' ? 'Exporting CSV...' : 'Download CSV'}
          </button>
          <button
            onClick={() => handleDownload('xlsx')}
            disabled={loading || !!downloading}
            className="flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-emerald-700 disabled:opacity-50"
          >
            <FileSpreadsheet className="h-4 w-4" />
            {downloading === 'xlsx' ? 'Exporting Excel...' : 'Download Excel (.xlsx)'}
          </button>
        </div>
      </div>

      {/* Report Type Selector Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {REPORTS.map((r) => {
          const Icon = r.icon
          const active = reportType === r.id
          return (
            <button
              key={r.id}
              type="button"
              onClick={() => setReportType(r.id)}
              className={`rounded-2xl border p-4 text-left transition ${
                active
                  ? 'border-emerald-600 bg-emerald-50/60 shadow-sm'
                  : 'border-slate-200 bg-white hover:border-emerald-300'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className={`rounded-xl p-2 ${active ? 'bg-emerald-600 text-white' : 'bg-slate-100 text-slate-600'}`}>
                  <Icon className="h-4 w-4" />
                </div>
                {active && (
                  <span className="rounded-full bg-emerald-600 px-2 py-0.5 text-[10px] font-semibold text-white">
                    Selected
                  </span>
                )}
              </div>
              <h2 className="mt-3 text-sm font-bold text-slate-900">{r.title}</h2>
              <p className="mt-1 text-xs leading-relaxed text-slate-500">{r.desc}</p>
            </button>
          )
        })}
      </div>

      {/* Date Range Filter (for Sales Report) */}
      {reportType === 'sales' && (
        <Card>
          <div className="flex flex-wrap items-end gap-4">
            <label className="text-xs text-slate-500">
              From
              <input
                type="date"
                value={start}
                min="2016-09-01"
                max="2018-10-31"
                onChange={(e) => setStart(e.target.value)}
                className="mt-1 block rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-sm outline-none focus:border-emerald-500"
              />
            </label>
            <label className="text-xs text-slate-500">
              To
              <input
                type="date"
                value={end}
                min="2016-09-01"
                max="2018-10-31"
                onChange={(e) => setEnd(e.target.value)}
                className="mt-1 block rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-sm outline-none focus:border-emerald-500"
              />
            </label>
            <p className="pb-1.5 text-xs text-slate-400">
              Default range covers all 20 full usable months (Jan 2017 – Aug 2018).
            </p>
          </div>
        </Card>
      )}

      {error && <ErrorBox message={error} />}
      {loading && !preview && <Loading />}

      {/* Live Report Preview Table */}
      {preview && (
        <Card
          title={preview.title}
          subtitle={`${preview.subtitle} · ${num(preview.rows.length)} rows`}
        >
          <div className={`max-h-[480px] overflow-auto transition-opacity ${loading ? 'opacity-50' : 'opacity-100'}`}>
            <table className="w-full text-sm">
              <thead className="sticky top-0 bg-white">
                <tr className="border-b border-slate-200 text-left text-xs text-slate-400">
                  {preview.headers.map((h, idx) => {
                    const colKey = preview.columns[idx]
                    const isNumeric = idx > 0
                    return (
                      <th key={colKey} className={`pb-2.5 ${isNumeric ? 'text-right' : ''}`}>
                        {h}
                      </th>
                    )
                  })}
                </tr>
              </thead>
              <tbody>
                {preview.rows.map((row, rIdx) => (
                  <tr key={rIdx} className="border-t border-slate-100 hover:bg-slate-50/70">
                    {preview.columns.map((col, cIdx) => (
                      <td
                        key={col}
                        className={`py-2 ${
                          cIdx === 0
                            ? 'font-medium text-slate-800'
                            : col === 'revenue'
                            ? 'text-right font-medium text-emerald-700'
                            : 'text-right text-slate-600'
                        }`}
                      >
                        {formatCell(col, row[col])}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-3 flex items-center justify-end gap-2 border-t border-slate-100 pt-3 text-xs text-slate-400">
            <Download className="h-3.5 w-3.5" />
            <span>Exported files include all {num(preview.rows.length)} rows shown above.</span>
          </div>
        </Card>
      )}
    </div>
  )
}