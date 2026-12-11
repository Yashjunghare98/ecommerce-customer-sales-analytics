import { useEffect, useState } from 'react'
import { Search, Filter, ChevronLeft, ChevronRight, X, Package, CreditCard, MapPin, Star, Clock } from 'lucide-react'
import api from '../services/api'
import Card from '../components/Card'
import { Loading, ErrorBox } from '../components/State'

const brl = (n) => 'R$ ' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const num = (n) => Number(n).toLocaleString('en-US')
const fmtDate = (iso) => (iso ? iso.slice(0, 10) : '-')
const fmtDateTime = (iso) => (iso ? iso.replace('T', ' ').slice(0, 16) : '-')

const STATUSES = ['delivered', 'shipped', 'canceled', 'unavailable', 'invoiced', 'processing', 'created', 'approved']
const PAYMENT_TYPES = ['credit_card', 'boleto', 'voucher', 'debit_card']
const STATES = [
  'AC', 'AL', 'AM', 'AP', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MG', 'MS', 'MT',
  'PA', 'PB', 'PE', 'PI', 'PR', 'RJ', 'RN', 'RO', 'RR', 'RS', 'SC', 'SE', 'SP', 'TO'
]

const STATUS_BADGE = {
  delivered: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  shipped: 'bg-sky-50 text-sky-700 border-sky-200',
  invoiced: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  processing: 'bg-amber-50 text-amber-700 border-amber-200',
  approved: 'bg-teal-50 text-teal-700 border-teal-200',
  created: 'bg-slate-100 text-slate-700 border-slate-200',
  canceled: 'bg-rose-50 text-rose-700 border-rose-200',
  unavailable: 'bg-orange-50 text-orange-700 border-orange-200',
}

export default function Orders() {
  const [searchInput, setSearchInput] = useState('')
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [state, setState] = useState('')
  const [paymentType, setPaymentType] = useState('')
  const [lateOnly, setLateOnly] = useState(false)
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [page, setPage] = useState(1)
  const pageSize = 20

  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [selectedOrderId, setSelectedOrderId] = useState(null)
  const [detail, setDetail] = useState(null)
  const [detailLoading, setDetailLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    setError('')
    const params = { page, page_size: pageSize }
    if (q) params.q = q
    if (status) params.status = status
    if (state) params.state = state
    if (paymentType) params.payment_type = paymentType
    if (lateOnly) params.late_only = true
    if (start) params.start = start
    if (end) params.end = end

    api
      .get('/orders', { params })
      .then((res) => setResult(res.data))
      .catch(() => setError('Could not load orders. Is the backend running?'))
      .finally(() => setLoading(false))
  }, [q, status, state, paymentType, lateOnly, start, end, page])

  const openOrderDetail = (orderId) => {
    setSelectedOrderId(orderId)
    setDetail(null)
    setDetailLoading(true)
    api
      .get(`/orders/${orderId}`)
      .then((res) => setDetail(res.data))
      .catch(() => setDetail({ error: 'Could not load order details.' }))
      .finally(() => setDetailLoading(false))
  }

  const handleSearchSubmit = (e) => {
    e.preventDefault()
    setPage(1)
    setQ(searchInput.trim())
  }

  const resetFilters = () => {
    setSearchInput('')
    setQ('')
    setStatus('')
    setState('')
    setPaymentType('')
    setLateOnly(false)
    setStart('')
    setEnd('')
    setPage(1)
  }

  if (loading && !result) return <Loading />
  if (error) return <ErrorBox message={error} />

  const items = result?.items || []
  const total = result?.total || 0
  const totalPages = result?.total_pages || 1

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Orders Management</h1>
          <p className="text-sm text-slate-500">
            Search and inspect all {num(total)} matching orders, line items, payments, and delivery status
          </p>
        </div>
      </div>

      {/* Search & Filters */}
      <Card>
        <form onSubmit={handleSearchSubmit} className="space-y-3">
          <div className="flex flex-wrap gap-2">
            <div className="relative min-w-[260px] flex-1">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search by Order ID, Customer Unique ID, or City..."
                className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm outline-none focus:border-emerald-500"
              />
            </div>
            <button
              type="submit"
              className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-emerald-700"
            >
              Search
            </button>
            <button
              type="button"
              onClick={resetFilters}
              className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm text-slate-600 transition hover:bg-slate-50"
            >
              Reset
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <span className="flex items-center gap-1 text-xs font-medium text-slate-500">
              <Filter className="h-3.5 w-3.5" /> Filters:
            </span>

            <select
              value={status}
              onChange={(e) => { setStatus(e.target.value); setPage(1) }}
              className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs outline-none focus:border-emerald-500"
            >
              <option value="">All Statuses</option>
              {STATUSES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>

            <select
              value={state}
              onChange={(e) => { setState(e.target.value); setPage(1) }}
              className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs outline-none focus:border-emerald-500"
            >
              <option value="">All States</option>
              {STATES.map((st) => (
                <option key={st} value={st}>{st}</option>
              ))}
            </select>

            <select
              value={paymentType}
              onChange={(e) => { setPaymentType(e.target.value); setPage(1) }}
              className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs outline-none focus:border-emerald-500"
            >
              <option value="">All Payments</option>
              {PAYMENT_TYPES.map((pt) => (
                <option key={pt} value={pt}>{pt}</option>
              ))}
            </select>

            <input
              type="date"
              value={start}
              min="2016-09-01"
              max="2018-10-31"
              onChange={(e) => { setStart(e.target.value); setPage(1) }}
              title="From purchase date"
              className="rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs outline-none focus:border-emerald-500"
            />
            <span className="text-xs text-slate-400">to</span>
            <input
              type="date"
              value={end}
              min="2016-09-01"
              max="2018-10-31"
              onChange={(e) => { setEnd(e.target.value); setPage(1) }}
              title="To purchase date"
              className="rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs outline-none focus:border-emerald-500"
            />

            <label className="flex cursor-pointer items-center gap-1.5 text-xs text-slate-600">
              <input
                type="checkbox"
                checked={lateOnly}
                onChange={(e) => { setLateOnly(e.target.checked); setPage(1) }}
                className="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
              />
              Late deliveries only
            </label>
          </div>
        </form>
      </Card>

      {/* Orders Table */}
      <Card>
        <div className={`overflow-x-auto transition-opacity ${loading ? 'opacity-50' : 'opacity-100'}`}>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-xs text-slate-400">
                <th className="pb-2.5">Order ID</th>
                <th className="pb-2.5">Purchased</th>
                <th className="pb-2.5">Customer / Location</th>
                <th className="pb-2.5">Status</th>
                <th className="pb-2.5">Payment</th>
                <th className="pb-2.5 text-right">Items</th>
                <th className="pb-2.5 text-right">Items Total</th>
                <th className="pb-2.5 text-right">Paid Total</th>
                <th className="pb-2.5 text-right">Delivery</th>
              </tr>
            </thead>
            <tbody>
              {items.length === 0 ? (
                <tr>
                  <td colSpan={9} className="py-8 text-center text-sm text-slate-400">
                    No orders match your current filters.
                  </td>
                </tr>
              ) : (
                items.map((o) => (
                  <tr
                    key={o.order_id}
                    onClick={() => openOrderDetail(o.order_id)}
                    className="cursor-pointer border-t border-slate-100 transition hover:bg-emerald-50/50"
                  >
                    <td className="py-2.5 font-mono text-xs font-medium text-emerald-700" title={o.order_id}>
                      {o.order_id.slice(0, 10)}...
                    </td>
                    <td className="py-2.5 text-xs text-slate-600">{fmtDate(o.purchase_timestamp)}</td>
                    <td className="py-2.5">
                      <div className="text-xs font-medium text-slate-800">{o.city}, {o.state}</div>
                      <div className="font-mono text-[11px] text-slate-400" title={o.customer_unique_id}>
                        {o.customer_unique_id.slice(0, 10)}...
                      </div>
                    </td>
                    <td className="py-2.5">
                      <span
                        className={`inline-block rounded-full border px-2 py-0.5 text-[11px] font-medium ${
                          STATUS_BADGE[o.order_status] || 'bg-slate-100 text-slate-700 border-slate-200'
                        }`}
                      >
                        {o.order_status}
                      </span>
                    </td>
                    <td className="py-2.5 text-xs text-slate-600">{o.payment_types}</td>
                    <td className="py-2.5 text-right text-xs">{o.item_count}</td>
                    <td className="py-2.5 text-right font-medium text-slate-800">{brl(o.items_price)}</td>
                    <td className="py-2.5 text-right text-xs text-slate-500">{brl(o.payment_total)}</td>
                    <td className="py-2.5 text-right text-xs">
                      {o.delivery_days !== null ? (
                        <span className={o.is_late ? 'font-semibold text-rose-600' : 'text-slate-600'}>
                          {o.delivery_days}d {o.is_late ? '(late)' : ''}
                        </span>
                      ) : (
                        <span className="text-slate-400">-</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Controls */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 text-xs text-slate-500">
          <span>
            Showing page <strong>{num(page)}</strong> of <strong>{num(totalPages)}</strong> ({num(total)} orders)
          </span>
          <div className="flex items-center gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 font-medium text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ChevronLeft className="h-3.5 w-3.5" /> Prev
            </button>
            <button
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 font-medium text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Next <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </Card>

      {/* Order Detail Modal */}
      {selectedOrderId && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
          onClick={() => setSelectedOrderId(null)}
        >
          <div
            className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl bg-white p-6 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between border-b border-slate-100 pb-3">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Order Details</h2>
                <p className="font-mono text-xs text-slate-500">{selectedOrderId}</p>
              </div>
              <button
                onClick={() => setSelectedOrderId(null)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {detailLoading && <div className="py-10"><Loading /></div>}
            {detail?.error && <div className="py-6"><ErrorBox message={detail.error} /></div>}

            {detail && !detail.error && (
              <div className="mt-4 space-y-5 text-sm">
                {/* Status & Timeline */}
                <div className="grid gap-3 rounded-xl bg-slate-50 p-4 sm:grid-cols-2">
                  <div className="space-y-1">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
                      <Clock className="h-3.5 w-3.5 text-emerald-600" /> Order Timeline
                    </div>
                    <p className="text-xs"><strong>Status:</strong> {detail.order_status}</p>
                    <p className="text-xs"><strong>Purchased:</strong> {fmtDateTime(detail.purchase_timestamp)}</p>
                    <p className="text-xs"><strong>Approved:</strong> {fmtDateTime(detail.approved_at)}</p>
                    <p className="text-xs"><strong>Delivered:</strong> {fmtDateTime(detail.delivered_customer_date)}</p>
                    <p className="text-xs"><strong>Estimated:</strong> {fmtDate(detail.estimated_delivery_date)}</p>
                  </div>

                  <div className="space-y-1">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
                      <MapPin className="h-3.5 w-3.5 text-emerald-600" /> Customer &amp; Delivery
                    </div>
                    <p className="font-mono text-xs"><strong>Unique ID:</strong> {detail.customer.customer_unique_id}</p>
                    <p className="text-xs">
                      <strong>Location:</strong> {detail.customer.city}, {detail.customer.state} (ZIP {detail.customer.zip_code_prefix ?? '-'})
                    </p>
                    <p className="text-xs">
                      <strong>Delivery Time:</strong>{' '}
                      {detail.delivery_days !== null ? `${detail.delivery_days} days` : 'Not delivered'}
                      {detail.is_late && (
                        <span className="ml-1.5 rounded bg-rose-100 px-1.5 py-0.5 text-[11px] font-semibold text-rose-700">
                          Late ({detail.delivery_delay_days}d delay)
                        </span>
                      )}
                    </p>
                  </div>
                </div>

                {/* Items */}
                <div>
                  <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
                    <Package className="h-3.5 w-3.5 text-emerald-600" /> Order Items ({detail.items.length})
                  </h3>
                  {detail.items.length === 0 ? (
                    <p className="text-xs text-slate-400">No line items recorded for this order.</p>
                  ) : (
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 text-left text-slate-400">
                          <th className="pb-1.5">#</th>
                          <th className="pb-1.5">Category</th>
                          <th className="pb-1.5">Product ID</th>
                          <th className="pb-1.5">Seller</th>
                          <th className="pb-1.5 text-right">Price</th>
                          <th className="pb-1.5 text-right">Freight</th>
                        </tr>
                      </thead>
                      <tbody>
                        {detail.items.map((it) => (
                          <tr key={it.order_item_id} className="border-t border-slate-100">
                            <td className="py-1.5">{it.order_item_id}</td>
                            <td className="py-1.5 font-medium">{it.category}</td>
                            <td className="py-1.5 font-mono text-slate-500">{it.product_id.slice(0, 10)}...</td>
                            <td className="py-1.5 text-slate-600">{it.seller_city}, {it.seller_state}</td>
                            <td className="py-1.5 text-right font-medium text-emerald-700">{brl(it.price)}</td>
                            <td className="py-1.5 text-right text-slate-500">{brl(it.freight_value)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>

                {/* Payments */}
                <div>
                  <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
                    <CreditCard className="h-3.5 w-3.5 text-emerald-600" /> Payments ({detail.payments.length})
                  </h3>
                  {detail.payments.length === 0 ? (
                    <p className="text-xs text-slate-400">No payment records for this order.</p>
                  ) : (
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 text-left text-slate-400">
                          <th className="pb-1.5">Seq</th>
                          <th className="pb-1.5">Method</th>
                          <th className="pb-1.5 text-right">Installments</th>
                          <th className="pb-1.5 text-right">Value</th>
                        </tr>
                      </thead>
                      <tbody>
                        {detail.payments.map((p) => (
                          <tr key={p.payment_sequential} className="border-t border-slate-100">
                            <td className="py-1.5">{p.payment_sequential}</td>
                            <td className="py-1.5 font-medium">{p.payment_type}</td>
                            <td className="py-1.5 text-right">{p.payment_installments ?? '-'}x</td>
                            <td className="py-1.5 text-right font-medium">{brl(p.payment_value)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>

                {/* Customer Review */}
                {detail.review && (
                  <div className="rounded-xl border border-slate-200 p-3.5">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                        <Star className="h-3.5 w-3.5 text-amber-500" /> Customer Review: {detail.review.review_score} / 5 ★
                      </span>
                      <span className="text-[11px] text-slate-400">{fmtDate(detail.review.creation_date)}</span>
                    </div>
                    {detail.review.comment_title && (
                      <p className="mt-1 text-xs font-semibold text-slate-800">{detail.review.comment_title}</p>
                    )}
                    {detail.review.comment_message && (
                      <p className="mt-1 text-xs text-slate-600">{detail.review.comment_message}</p>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}