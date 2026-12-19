import { Link, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Cpu,
  ShieldAlert,
  ShieldCheck,
  TrendingUp,
  Trophy,
  Zap,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  bands,
  type Analytics,
  type Dashboard,
  type Page,
  type RankedPlan,
} from './api';
import { AssetLink, BandTag, Empty, Remote, scoreText, useLoad } from './ui';
import heroGridImg from './assets/hero-grid.jpg';

const RISK_COLORS: Record<'High' | 'Medium' | 'Low', string> = {
  High: '#D94C3D',
  Medium: '#E78A32',
  Low: '#4B9466',
};

const PLAN_COLORS: Record<string, string> = {
  Completed: '#287B4B',
  Scheduled: '#4D91B5',
  Approved: '#7CA88B',
  Pending: '#E78A32',
  Deferred: '#9CA69F',
};

function formatDateLabel(value?: string): string {
  if (!value) return 'Current snapshot';
  const parsed = new Date(value + (value.length === 10 ? 'T00:00:00' : ''));
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function formatMonthLabel(ym: string): string {
  const [year, month] = ym.split('-');
  if (!year || !month) return ym;
  const parsed = new Date(Number(year), Number(month) - 1, 1);
  if (Number.isNaN(parsed.getTime())) return ym;
  return parsed.toLocaleDateString('en-US', { month: 'short', year: '2-digit' });
}

function Sparkline({ data, color }: { data: { value: number }[]; color: string }) {
  if (data.length < 2) return null;
  return (
    <div className="h-11 w-20 shrink-0" aria-hidden="true">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 2, right: 2, bottom: 2, left: 2 }}>
          <Area
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={1.75}
            fill={color}
            fillOpacity={0.16}
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function Overview() {
  const navigate = useNavigate();
  const dashboardResult = useLoad<Dashboard>('/api/dashboard');
  const analyticsResult = useLoad<Analytics>('/api/analytics');
  const plansResult = useLoad<Page<RankedPlan>>('/api/maintenance-plans?page=1&page_size=4');
  const healthResult = useLoad<{ status: string }>('/health');

  const loadingTrend = (analyticsResult.data?.loading_trend ?? []).map((row) => ({
    ...row,
    label: formatMonthLabel(row.month),
  }));
  const maintenanceTrend = analyticsResult.data?.maintenance_trend ?? [];
  const loadingSpark = loadingTrend.slice(-6).map((item) => ({ value: item.average_pct }));
  const maintenanceSpark = maintenanceTrend.slice(-6).map((item) => ({ value: item.count }));

  const isBackendHealthy = !healthResult.error && (!healthResult.data || healthResult.data.status === 'ok');

  return (
    <div className="space-y-6">
      {/* Editorial Hero Header with clearly visible right-side transmission tower photograph */}
      <section className="relative overflow-hidden rounded-2xl border border-border bg-canvas px-6 py-7 sm:px-8 sm:py-8">
        <div
          className="pointer-events-none absolute inset-y-0 right-0 w-full sm:w-[68%] lg:w-[60%]"
          aria-hidden="true"
        >
          <img
            src={heroGridImg}
            alt=""
            className="h-full w-full object-cover object-[72%_38%] opacity-90 contrast-[1.06] saturate-[0.9]"
          />
          <div
            className="absolute inset-0"
            style={{
              background:
                'linear-gradient(90deg, #F7F4EE 0%, rgba(247,244,238,0.88) 24%, rgba(247,244,238,0.28) 52%, rgba(247,244,238,0) 76%)',
            }}
          />
          <div
            className="absolute inset-0 sm:hidden"
            style={{
              background: 'rgba(247,244,238,0.68)',
            }}
          />
        </div>
        <div className="relative z-10 max-w-xl">
          <h1 className="font-serif text-3xl font-normal tracking-tight text-ink sm:text-[2.65rem] sm:leading-[1.12]">
            GridGuard AI
          </h1>
          <p className="mt-2 text-sm font-normal text-ink/80 sm:text-[15px]">
            AI-Powered Predictive Maintenance for Distribution Transformers
          </p>
        </div>
      </section>

      <Remote result={dashboardResult}>
        {(data) => {
          const totalRisk = Math.max(1, bands.reduce((sum, b) => sum + data.bands[b], 0));
          const riskPie = bands.map((band) => ({
            name: band + ' Risk',
            band,
            value: data.bands[band],
            pct: ((data.bands[band] / totalRisk) * 100).toFixed(1),
          }));

          const planStatusOrder = ['Completed', 'Scheduled', 'Approved', 'Pending', 'Deferred'] as const;
          const planEntries = planStatusOrder.map((status) => ({
            name: status,
            value: data.plan_statuses[status] ?? 0,
          }));

          const totalPlans = Object.values(data.plan_statuses).reduce(
            (sum, count) => sum + (count ?? 0),
            0,
          );
          const completedPlans = data.plan_statuses.Completed ?? 0;
          const completionPct = totalPlans > 0 ? Math.round((completedPlans / totalPlans) * 100) : 0;

          const modelReport = analyticsResult.data?.model;
          const selectedModelMetrics = modelReport ? modelReport.comparison[modelReport.selected] : undefined;

          const recentActivities: {
            id: string;
            time: string;
            text: string;
            tone: 'green' | 'blue' | 'amber';
          }[] = [];

          if (plansResult.data?.items) {
            plansResult.data.items.slice(0, 3).forEach((plan) => {
              recentActivities.push({
                id: plan.plan_id,
                time: formatDateLabel(plan.updated_at),
                text: plan.reviewed_by
                  ? `Plan for ${plan.transformer_id} updated to ${plan.status} by ${plan.reviewed_by}`
                  : `${plan.transformer_id}: ${plan.action} (${plan.status})`,
                tone:
                  plan.status === 'Completed' || plan.status === 'Scheduled'
                    ? 'green'
                    : plan.status === 'Pending'
                    ? 'amber'
                    : 'blue',
              });
            });
          }

          if (data.run?.version) {
            const aucLabel =
              selectedModelMetrics?.roc_auc != null
                ? ` · ROC AUC ${selectedModelMetrics.roc_auc.toFixed(2)}`
                : '';
            recentActivities.push({
              id: 'model-run',
              time: formatDateLabel(data.run.as_of),
              text: `Model ${data.run.version} scored ${data.total} transformers${aucLabel}`,
              tone: 'green',
            });
          }

          return (
            <>
              {/* 4 Balanced KPI Cards */}
              <dl className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <div className="card flex h-full items-center justify-between gap-3 p-5">
                  <div className="flex min-w-0 items-center gap-3.5">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-sage-muted text-forest">
                      <Cpu size={20} strokeWidth={1.75} />
                    </div>
                    <div className="min-w-0">
                      <dd className="text-2xl font-bold leading-tight tracking-tight text-ink tabular-nums sm:text-[1.75rem]">
                        {data.total}
                      </dd>
                      <dt className="mt-0.5 text-xs font-medium text-ink-muted">Total Transformers</dt>
                      <p className="mt-1 text-[11px] font-medium text-forest">
                        {data.maintenance_records} maintenance logs
                      </p>
                    </div>
                  </div>
                  <Sparkline data={maintenanceSpark} color="#287B4B" />
                </div>

                <div className="card flex h-full items-center justify-between gap-3 p-5">
                  <div className="flex min-w-0 items-center gap-3.5">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#FCECE9] text-danger">
                      <AlertTriangle size={20} strokeWidth={1.75} />
                    </div>
                    <div className="min-w-0">
                      <dd className="text-2xl font-bold leading-tight tracking-tight text-ink tabular-nums sm:text-[1.75rem]">
                        {data.bands.High}
                      </dd>
                      <dt className="mt-0.5 text-xs font-medium text-ink-muted">High Risk</dt>
                      <p className="mt-1 text-[11px] font-medium text-danger">
                        {((data.bands.High / totalRisk) * 100).toFixed(1)}% of active fleet
                      </p>
                    </div>
                  </div>
                </div>

                <div className="card flex h-full items-center justify-between gap-3 p-5">
                  <div className="flex min-w-0 items-center gap-3.5">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#FDF3E6] text-warn">
                      <CalendarClock size={20} strokeWidth={1.75} />
                    </div>
                    <div className="min-w-0">
                      <dd className="text-2xl font-bold leading-tight tracking-tight text-ink tabular-nums sm:text-[1.75rem]">
                        {data.pending}
                      </dd>
                      <dt className="mt-0.5 text-xs font-medium text-ink-muted">Pending Plans</dt>
                      <p className="mt-1 text-[11px] font-medium text-ink-muted">
                        {totalPlans > 0 ? `${totalPlans} total plans tracked` : 'Awaiting review'}
                      </p>
                    </div>
                  </div>
                </div>

                <div className="card flex h-full items-center justify-between gap-3 p-5">
                  <div className="flex min-w-0 items-center gap-3.5">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#E9F2F7] text-info">
                      <Zap size={20} strokeWidth={1.75} />
                    </div>
                    <div className="min-w-0">
                      <dd className="text-2xl font-bold leading-tight tracking-tight text-ink tabular-nums sm:text-[1.75rem]">
                        {data.average_latest_loading_pct === null
                          ? 'Unavailable'
                          : `${data.average_latest_loading_pct}%`}
                      </dd>
                      <dt className="mt-0.5 text-xs font-medium text-ink-muted">Average Loading</dt>
                      <p className="mt-1 text-[11px] font-medium text-info">
                        Latest fleet reading
                      </p>
                    </div>
                  </div>
                  <Sparkline data={loadingSpark} color="#4D91B5" />
                </div>
              </dl>

              {/* Main 3-Column Analytics Section */}
              <div className="grid gap-5 lg:grid-cols-12">
                {/* Card 1: Risk Distribution Donut */}
                <section className="card flex flex-col justify-between p-5 lg:col-span-4">
                  <div className="mb-4 flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Activity size={17} className="text-ink-muted" strokeWidth={1.75} />
                      <h2 className="text-base font-semibold text-ink">Risk Distribution</h2>
                    </div>
                    <span className="whitespace-nowrap rounded-lg border border-border bg-canvas px-2.5 py-1 text-[11px] font-medium text-ink-muted">
                      As of {formatDateLabel(data.run.as_of)}
                    </span>
                  </div>

                  <div className="flex flex-col items-center gap-5 sm:flex-row">
                    <div className="relative h-44 w-44 shrink-0" aria-hidden="true">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={riskPie}
                            dataKey="value"
                            nameKey="name"
                            innerRadius={54}
                            outerRadius={76}
                            paddingAngle={2}
                            stroke="none"
                            isAnimationActive={false}
                          >
                            {riskPie.map((entry) => (
                              <Cell key={entry.band} fill={RISK_COLORS[entry.band]} />
                            ))}
                          </Pie>
                          <Tooltip
                            formatter={(value: number, name: string) => [`${value} transformers`, name]}
                            contentStyle={{
                              backgroundColor: '#FCFAF6',
                              borderColor: '#E8E5DD',
                              borderRadius: '12px',
                              fontSize: '12px',
                            }}
                          />
                        </PieChart>
                      </ResponsiveContainer>
                      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                        <span className="text-2xl font-bold tabular-nums text-ink">{data.total}</span>
                        <span className="text-xs text-ink-muted">Total</span>
                      </div>
                    </div>

                    <ul className="w-full min-w-0 space-y-3 text-sm">
                      {riskPie.map((entry) => (
                        <li key={entry.band} className="flex items-center justify-between gap-2">
                          <span className="flex items-center gap-2 whitespace-nowrap text-ink">
                            <span
                              className="h-2.5 w-2.5 shrink-0 rounded-full"
                              style={{ backgroundColor: RISK_COLORS[entry.band] }}
                            />
                            {entry.name}
                          </span>
                          <span className="whitespace-nowrap font-semibold tabular-nums text-ink">
                            {entry.value}{' '}
                            <span className="text-xs font-normal text-ink-muted">({entry.pct}%)</span>
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </section>

                {/* Card 2: Loading Trend Line Chart (single real series from /api/analytics) */}
                <section className="card flex flex-col justify-between p-5 lg:col-span-5">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <TrendingUp size={17} className="text-ink-muted" strokeWidth={1.75} />
                      <h2 className="text-base font-semibold text-ink">Loading Trend</h2>
                    </div>
                    <span className="flex items-center gap-1.5 text-xs font-medium text-ink-muted">
                      <span className="h-2 w-2 rounded-full bg-forest" />
                      Monthly Avg Loading (%)
                    </span>
                  </div>

                  {analyticsResult.loading ? (
                    <div className="flex h-44 items-center justify-center text-sm text-ink-muted">
                      Loading historical trend…
                    </div>
                  ) : analyticsResult.error ? (
                    <div className="flex h-44 flex-col items-center justify-center gap-2 text-center text-sm text-danger">
                      <span>{analyticsResult.error}</span>
                      <button className="btn-secondary text-xs" onClick={analyticsResult.reload}>
                        Retry
                      </button>
                    </div>
                  ) : loadingTrend.length === 0 ? (
                    <Empty>No historical loading trend available.</Empty>
                  ) : (
                    <div className="h-44 min-w-0" aria-hidden="true">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={loadingTrend} margin={{ top: 8, right: 14, bottom: 0, left: -10 }}>
                          <CartesianGrid stroke="#E8E5DD" strokeDasharray="3 3" vertical={false} />
                          <XAxis
                            dataKey="label"
                            tick={{ fontSize: 11, fill: '#68736C' }}
                            axisLine={{ stroke: '#E8E5DD' }}
                            tickLine={false}
                          />
                          <YAxis
                            tick={{ fontSize: 11, fill: '#68736C' }}
                            axisLine={false}
                            tickLine={false}
                            unit="%"
                          />
                          <Tooltip
                            formatter={(value: number) => [`${value}%`, 'Average Loading']}
                            labelFormatter={(label) => `Month: ${label}`}
                            contentStyle={{
                              backgroundColor: '#FCFAF6',
                              borderColor: '#E8E5DD',
                              borderRadius: '12px',
                              fontSize: '12px',
                            }}
                          />
                          <Line
                            type="monotone"
                            dataKey="average_pct"
                            name="Average Loading"
                            stroke="#193126"
                            strokeWidth={2.25}
                            dot={{ r: 3.5, fill: '#287B4B', stroke: '#FCFAF6', strokeWidth: 1.5 }}
                            activeDot={{ r: 5 }}
                            isAnimationActive={false}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </section>

                {/* Card 3: System Health (distinguishing API health vs fleet risk alerts) */}
                <section
                  className={
                    'flex flex-col justify-between rounded-2xl border p-5 shadow-card lg:col-span-3 ' +
                    (isBackendHealthy
                      ? 'border-[#CFE0CA] bg-gradient-to-br from-[#E7EEE4] via-[#EBF1E8] to-[#DCE7D8]'
                      : 'border-danger/30 bg-[#FDF5F4]')
                  }
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div
                        className={
                          'flex h-10 w-10 items-center justify-center rounded-xl ' +
                          (isBackendHealthy ? 'bg-forest text-white' : 'bg-danger text-white')
                        }
                      >
                        {isBackendHealthy ? <ShieldCheck size={20} /> : <ShieldAlert size={20} />}
                      </div>
                      <span
                        className={
                          'inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold ' +
                          (isBackendHealthy
                            ? 'bg-white/75 text-forest-dark'
                            : 'bg-danger/15 text-danger')
                        }
                      >
                        <CheckCircle2 size={12} />
                        {isBackendHealthy ? 'API Online' : 'API Error'}
                      </span>
                    </div>

                    <h2 className="mt-4 text-lg font-bold text-ink">
                      {isBackendHealthy ? 'System Healthy' : 'Service Degraded'}
                    </h2>

                    <div className="mt-2.5 space-y-1.5 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-ink-muted">Backend Service</span>
                        <span className="font-semibold text-ink">
                          {isBackendHealthy ? 'Operational' : 'Unavailable'}
                        </span>
                      </div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-ink-muted">Fleet Risk Alerts</span>
                        <span
                          className={
                            'font-semibold ' +
                            (data.bands.High > 0 ? 'text-danger' : 'text-forest')
                          }
                        >
                          {data.bands.High > 0 ? `${data.bands.High} High-Risk` : 'None'}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-black/10 pt-4">
                    <div className="flex items-center gap-2 text-xs text-ink-muted">
                      <Clock size={14} className="shrink-0" />
                      <div>
                        <p className="font-semibold text-ink">Last Model Run</p>
                        <p>
                          {data.run.version} · {formatDateLabel(data.run.as_of)}
                        </p>
                      </div>
                    </div>
                    <Link
                      to="/model"
                      className="inline-flex items-center gap-1.5 rounded-full bg-sidebar px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-forest"
                    >
                      View Details
                      <ArrowRight size={13} />
                    </Link>
                  </div>
                </section>
              </div>

              {/* Bottom 3-Column Section */}
              <div className="grid gap-5 lg:grid-cols-12">
                {/* A. Top Risk Transformers */}
                <section className="card p-5 lg:col-span-5">
                  <div className="mb-3 flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Trophy size={17} className="text-ink-muted" strokeWidth={1.75} />
                      <h2 className="text-base font-semibold text-ink">Top Risk Transformers</h2>
                    </div>
                    <Link
                      to="/rankings"
                      className="inline-flex items-center gap-1 text-xs font-semibold text-forest hover:underline"
                    >
                      View All <ArrowRight size={13} />
                    </Link>
                  </div>

                  {data.top_risks.length === 0 ? (
                    <Empty>No ranked transformers available.</Empty>
                  ) : (
                    <div className="overflow-x-auto">
                      <table>
                        <thead>
                          <tr>
                            <th scope="col" className="py-2.5">Rank</th>
                            <th scope="col" className="py-2.5">Transformer ID</th>
                            <th scope="col" className="py-2.5">Region</th>
                            <th scope="col" className="py-2.5 text-right">Risk Score</th>
                            <th scope="col" className="py-2.5 text-right">Status</th>
                          </tr>
                        </thead>
                        <tbody>
                          {data.top_risks.map((asset) => (
                            <tr
                              key={asset.transformer_id}
                              onClick={() => navigate('/transformers/' + encodeURIComponent(asset.transformer_id))}
                              className="cursor-pointer"
                            >
                              <td className="py-2.5 font-semibold tabular-nums text-ink-muted">
                                #{asset.rank}
                              </td>
                              <td className="whitespace-nowrap py-2.5">
                                <AssetLink id={asset.transformer_id} />
                              </td>
                              <td className="py-2.5 text-ink-muted">{asset.region}</td>
                              <td className="py-2.5 text-right font-semibold tabular-nums text-ink">
                                {scoreText(asset.score)}
                              </td>
                              <td className="whitespace-nowrap py-2.5 text-right">
                                <BandTag value={asset.band} />
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </section>

                {/* B. Maintenance Plan Overview */}
                <section className="card flex flex-col justify-between p-5 lg:col-span-4">
                  <div className="mb-3 flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <ClipboardCheck size={17} className="text-ink-muted" strokeWidth={1.75} />
                      <h2 className="text-base font-semibold text-ink">Maintenance Plan Overview</h2>
                    </div>
                  </div>

                  <div className="flex flex-col items-center gap-5 sm:flex-row">
                    <div className="relative h-40 w-40 shrink-0" aria-hidden="true">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={planEntries}
                            dataKey="value"
                            nameKey="name"
                            innerRadius={48}
                            outerRadius={68}
                            paddingAngle={2}
                            stroke="none"
                            isAnimationActive={false}
                          >
                            {planEntries.map((entry) => (
                              <Cell key={entry.name} fill={PLAN_COLORS[entry.name] ?? '#A8BEA3'} />
                            ))}
                          </Pie>
                          <Tooltip
                            formatter={(value: number, name: string) => [`${value} plans`, name]}
                            contentStyle={{
                              backgroundColor: '#FCFAF6',
                              borderColor: '#E8E5DD',
                              borderRadius: '12px',
                              fontSize: '12px',
                            }}
                          />
                        </PieChart>
                      </ResponsiveContainer>
                      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                        <span className="text-2xl font-bold tabular-nums text-ink">{completionPct}%</span>
                        <span className="text-[11px] text-ink-muted">Completed</span>
                      </div>
                    </div>

                    <ul className="w-full min-w-0 space-y-2 text-sm">
                      {planEntries.map((entry) => (
                        <li key={entry.name} className="flex items-center justify-between gap-2">
                          <span className="flex items-center gap-2 whitespace-nowrap text-ink">
                            <span
                              className="h-2.5 w-2.5 shrink-0 rounded-full"
                              style={{ backgroundColor: PLAN_COLORS[entry.name] ?? '#A8BEA3' }}
                            />
                            {entry.name}
                          </span>
                          <span className="font-semibold tabular-nums text-ink">{entry.value}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="mt-4 border-t border-border/70 pt-3 text-center text-xs text-ink-muted">
                    {data.pending} pending · {totalPlans} total plans
                  </div>
                </section>

                {/* C. Recent Activity */}
                <section className="card flex flex-col justify-between p-5 lg:col-span-3">
                  <div>
                    <div className="mb-4 flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <Activity size={17} className="text-ink-muted" strokeWidth={1.75} />
                        <h2 className="text-base font-semibold text-ink">Recent Activity</h2>
                      </div>
                      <Link
                        to="/planner"
                        className="inline-flex items-center gap-1 text-xs font-semibold text-forest hover:underline"
                      >
                        View All <ArrowRight size={13} />
                      </Link>
                    </div>

                    {recentActivities.length === 0 ? (
                      <Empty>No recent activity recorded.</Empty>
                    ) : (
                      <ul className="space-y-4">
                        {recentActivities.map((item) => (
                          <li key={item.id} className="flex items-start gap-3">
                            <span
                              className={
                                'mt-1.5 h-2 w-2 shrink-0 rounded-full ' +
                                (item.tone === 'green'
                                  ? 'bg-forest'
                                  : item.tone === 'blue'
                                  ? 'bg-info'
                                  : 'bg-warn')
                              }
                            />
                            <div className="min-w-0 text-xs">
                              <p className="font-medium text-ink-muted">{item.time}</p>
                              <p className="mt-0.5 leading-relaxed text-ink">{item.text}</p>
                            </div>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </section>
              </div>
            </>
          );
        }}
      </Remote>
    </div>
  );
}
