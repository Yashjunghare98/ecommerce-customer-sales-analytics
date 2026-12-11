import { useEffect, useState } from 'react'
import { ShieldCheck, Database, FileCheck2, Users, Sliders, AlertCircle, CheckCircle2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'
import KpiCard from '../components/KpiCard'
import Card from '../components/Card'
import { Loading, ErrorBox } from '../components/State'

const num = (n) => Number(n).toLocaleString('en-US')
const fmtUtc = (iso) => (iso ? iso.replace('T', ' ').slice(0, 19) + ' UTC' : '-')

export default function Admin() {
  const { user } = useAuth()
  const [overview, setOverview] = useState(null)
  const [dq, setDq] = useState(null)
  const [users, setUsers] = useState([])
  const [settings, setSettings] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [actionMsg, setActionMsg] = useState('')
  const [updatingId, setUpdatingId] = useState(null)

  useEffect(() => {
    if (user && user.role !== 'admin') {
      setError('Administrator access required (403). Your current role is "' + user.role + '".')
      setLoading(false)
      return
    }

    setLoading(true)
    setError('')
    Promise.all([
      api.get('/admin/overview'),
      api.get('/admin/data-quality'),
      api.get('/admin/users'),
      api.get('/admin/settings'),
    ])
      .then(([ovRes, dqRes, uRes, setRes]) => {
        setOverview(ovRes.data)
        setDq(dqRes.data)
        setUsers(uRes.data)
        setSettings(setRes.data)
      })
      .catch((err) => {
        if (err?.response?.status === 403) {
          setError('Administrator access required.')
        } else {
          setError('Could not load admin panel data. Is the backend running?')
        }
      })
      .finally(() => setLoading(false))
  }, [user])

  const handleUserUpdate = async (targetUser, patch) => {
    setUpdatingId(targetUser.id)
    setActionMsg('')
    try {
      const res = await api.patch(`/admin/users/${targetUser.id}`, patch)
      setUsers((prev) => prev.map((u) => (u.id === targetUser.id ? res.data : u)))
      setActionMsg(`Updated ${res.data.email} (${res.data.role}, ${res.data.is_active ? 'active' : 'disabled'}).`)
    } catch (err) {
      setActionMsg(err?.response?.data?.detail || 'Could not update user.')
    } finally {
      setUpdatingId(null)
    }
  }

  if (loading) return <Loading />
  if (error) return <ErrorBox message={error} />

  const etlOk = overview?.etl_status?.status === 'completed'

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Admin Panel</h1>
          <p className="text-sm text-slate-500">
            User role management, PostgreSQL table diagnostics, ETL status, and data quality audit
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
          <ShieldCheck className="h-3.5 w-3.5" /> Signed in as Admin ({user?.email})
        </span>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label="ETL Pipeline Status"
          value={etlOk ? 'Completed' : 'Missing Report'}
          hint={overview?.etl_status?.last_run_utc ? fmtUtc(overview.etl_status.last_run_utc) : 'docs/data_quality_report.json'}
          icon={FileCheck2}
        />
        <KpiCard
          label="Total Dataset Rows"
          value={num(overview?.total_dataset_rows || 0)}
          hint="Across 9 Olist tables"
          icon={Database}
        />
        <KpiCard
          label="Registered Users"
          value={num(users.length)}
          hint={`${users.filter((u) => u.role === 'admin').length} admin · ${users.filter((u) => u.is_active).length} active`}
          icon={Users}
        />
        <KpiCard
          label="Revenue Filter"
          value="Valid Paid"
          hint="Excludes canceled & unavailable"
          icon={Sliders}
        />
      </div>

      {/* User & Role Management */}
      <Card
        title="User & Role Management"
        subtitle="Promote/demote user roles or enable/disable account access (self-lockout prevented)"
      >
        {actionMsg && (
          <div className="mb-3 rounded-xl bg-emerald-50 px-3.5 py-2 text-xs font-medium text-emerald-800">
            {actionMsg}
          </div>
        )}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-xs text-slate-400">
                <th className="pb-2">ID</th>
                <th className="pb-2">Name</th>
                <th className="pb-2">Email</th>
                <th className="pb-2">Role</th>
                <th className="pb-2">Status</th>
                <th className="pb-2">Created</th>
                <th className="pb-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => {
                const isSelf = u.id === user?.id
                const busy = updatingId === u.id
                return (
                  <tr key={u.id} className="border-t border-slate-100">
                    <td className="py-2.5 text-xs text-slate-500">#{u.id}</td>
                    <td className="py-2.5 font-medium text-slate-800">
                      {u.full_name}{' '}
                      {isSelf && (
                        <span className="ml-1 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                          You
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 text-xs text-slate-600">{u.email}</td>
                    <td className="py-2.5">
                      <span
                        className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                          u.role === 'admin'
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-slate-100 text-slate-700'
                        }`}
                      >
                        {u.role}
                      </span>
                    </td>
                    <td className="py-2.5">
                      {u.is_active ? (
                        <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" /> Active
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-xs font-medium text-rose-600">
                          <AlertCircle className="h-3.5 w-3.5" /> Disabled
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 text-xs text-slate-500">
                      {u.created_at ? u.created_at.slice(0, 10) : '-'}
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center gap-2">
                        <button
                          disabled={isSelf || busy}
                          onClick={() =>
                            handleUserUpdate(u, { role: u.role === 'admin' ? 'user' : 'admin' })
                          }
                          className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                        >
                          {u.role === 'admin' ? 'Set User' : 'Make Admin'}
                        </button>
                        <button
                          disabled={isSelf || busy}
                          onClick={() => handleUserUpdate(u, { is_active: !u.is_active })}
                          className={`rounded-lg px-2.5 py-1 text-xs font-medium transition disabled:cursor-not-allowed disabled:opacity-40 ${
                            u.is_active
                              ? 'border border-rose-200 text-rose-600 hover:bg-rose-50'
                              : 'bg-emerald-600 text-white hover:bg-emerald-700'
                          }`}
                        >
                          {u.is_active ? 'Disable' : 'Activate'}
                        </button>
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Dataset Row Counts + Platform Rules */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="PostgreSQL Table Row Counts" subtitle="Live record counts verified directly from the database">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-xs text-slate-400">
                <th className="pb-2">Table Name</th>
                <th className="pb-2 text-right">Row Count</th>
              </tr>
            </thead>
            <tbody>
              {(overview?.tables || []).map((t) => (
                <tr key={t.table} className="border-t border-slate-100">
                  <td className="py-2 font-mono text-xs text-slate-700">{t.table}</td>
                  <td className="py-2 text-right font-medium text-slate-900">{num(t.rows)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>

        <Card title="Business Rules & Data Limitations" subtitle="Active configuration and documented dataset caveats">
          {settings && (
            <div className="space-y-4 text-xs">
              <div className="rounded-xl bg-slate-50 p-3.5 space-y-1.5">
                <p className="font-semibold text-slate-800">Revenue Definition</p>
                <p className="text-slate-600">{settings.revenue_rule}</p>
              </div>

              <div className="rounded-xl bg-slate-50 p-3.5 space-y-1.5">
                <p className="font-semibold text-slate-800">Usable Trend Window</p>
                <p className="text-slate-600">{settings.usable_trend_window}</p>
              </div>

              <div className="rounded-xl bg-slate-50 p-3.5 space-y-1.5">
                <p className="font-semibold text-slate-800">Customer Segmentation Thresholds</p>
                <p className="text-slate-600">
                  High-Value Spend: <strong>R$ {settings.segmentation_rules.high_value_spend_threshold_brl}</strong> · Active Recency:{' '}
                  <strong>{settings.segmentation_rules.active_recency_threshold_days} days</strong> ({settings.segmentation_rules.note})
                </p>
              </div>

              <div>
                <p className="mb-1.5 font-semibold text-slate-800">Documented Dataset Limits</p>
                <ul className="list-disc space-y-1 pl-4 text-slate-600">
                  {settings.known_data_limits.map((lim, idx) => (
                    <li key={idx}>{lim}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </Card>
      </div>

      {/* ETL Data Quality Report JSON */}
      <Card
        title="ETL Data Quality Report (docs/data_quality_report.json)"
        subtitle={
          dq?.exists
            ? `Last generated: ${fmtUtc(dq.last_modified_utc)}`
            : 'Report file not found at docs/data_quality_report.json'
        }
      >
        {dq?.exists ? (
          <pre className="max-h-96 overflow-auto rounded-xl bg-slate-900 p-4 font-mono text-xs leading-relaxed text-emerald-300">
            {JSON.stringify(dq.report, null, 2)}
          </pre>
        ) : (
          <p className="text-xs text-slate-500">Run python etl/run_etl.py to generate the data quality report.</p>
        )}
      </Card>
    </div>
  )
}