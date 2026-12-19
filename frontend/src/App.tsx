import { useState, type FormEvent } from 'react';
import {
  Link,
  NavLink,
  Route,
  Routes,
  useNavigate,
  useParams,
  useSearchParams,
} from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Bell,
  ChevronDown,
  ClipboardList,
  Cpu,
  Database,
  LayoutDashboard,
  Menu,
  Search as SearchIcon,
  Settings2,
  X,
  Zap,
} from 'lucide-react';
import {
  type Dashboard,
  type Detail,
  type Page,
  type Settings,
  type Transformer,
  bands,
  query,
} from './api';
import {
  AssetLink,
  BandTag,
  DownloadCsv,
  Empty,
  Head,
  Pager,
  Panel,
  Plot,
  Remote,
  Search,
  Select,
  Table,
  scoreText,
  useLoad,
} from './ui';
import { Overview } from './dashboard';
import { AnalyticsPage, ModelPage, SettingsPage } from './reports';
import { Planner } from './planner';
import sidebarGridImg from './assets/sidebar-grid.jpg';

const navigation = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/transformers', label: 'Transformers', icon: Cpu },
  { to: '/rankings', label: 'Risk Rankings', icon: Activity },
  { to: '/planner', label: 'Maintenance Planner', icon: ClipboardList },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/model', label: 'Model Insights', icon: Database },
  { to: '/settings', label: 'Settings', icon: Settings2 },
];

function AssetTable({ items }: { items: Transformer[] }) {
  if (!items.length) return <Empty>No transformers match these filters.</Empty>;
  return (
    <Table columns={['Rank', 'Transformer', 'Region', 'Installed', 'Condition', 'Risk band', 'Score / 100']}>
      {items.map((asset) => (
        <tr key={asset.transformer_id}>
          <td className="font-semibold text-ink-muted">#{asset.rank}</td>
          <td>
            <AssetLink id={asset.transformer_id}>{asset.name}</AssetLink>
            <p className="text-xs text-ink-muted">{asset.transformer_id}</p>
          </td>
          <td>{asset.region}</td>
          <td>{asset.installation_year}</td>
          <td>{asset.condition}</td>
          <td>
            <BandTag value={asset.band} />
          </td>
          <td className="font-semibold tabular-nums">{scoreText(asset.score)}</td>
        </tr>
      ))}
    </Table>
  );
}

function Inventory({ rankings = false }: { rankings?: boolean }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialSearch = !rankings ? searchParams.get('search') ?? '' : '';
  const [filters, setFilters] = useState({
    search: initialSearch,
    band: '',
    region: '',
    sort: 'risk_desc',
    page: 1,
    page_size: 20,
  });
  const regionOptions = useLoad<Settings>('/api/settings');
  const { search, band, region, sort, page, page_size } = filters;
  const activeSearch = !rankings && searchParams.has('search') ? searchParams.get('search') ?? '' : search;
  const params = rankings
    ? { search: activeSearch.trim(), band, page, page_size }
    : { ...filters, search: activeSearch.trim() };
  const result = useLoad<Page<Transformer>>(query(rankings ? '/api/rankings' : '/api/transformers', params));

  const filter = (values: Partial<typeof filters>) => {
    if (!rankings && 'search' in values) {
      setSearchParams(values.search ? { search: values.search } : {}, { replace: true });
    }
    setFilters((current) => ({ ...current, page: 1, ...values }));
  };

  return (
    <>
      <Head
        title={rankings ? 'Risk rankings' : 'Transformer inventory'}
        description={
          rankings
            ? 'Fleet-wide rank and relative risk score from the synthetic model.'
            : 'Search the fleet and open a transformer to review its history and maintenance plan.'
        }
        action={<DownloadCsv name={rankings ? 'predictions' : 'transformers'} />}
      />
      <div className="card mb-5 grid items-end gap-4 p-4 sm:grid-cols-2 xl:grid-cols-5">
        <Search value={activeSearch} onChange={(value) => filter({ search: value })} />
        <Select
          label="Risk band"
          value={band}
          options={[['', 'All bands'], ...bands]}
          onChange={(value) => filter({ band: value })}
        />
        {!rankings && (
          <>
            <Select
              label="Region"
              value={region}
              options={[['', 'All regions'], ...(regionOptions.data?.regions ?? [])]}
              onChange={(value) => filter({ region: value })}
            />
            <Select
              label="Sort by"
              value={sort}
              options={[
                ['risk_desc', 'Highest risk'],
                ['risk_asc', 'Lowest risk'],
                ['id', 'Transformer ID'],
                ['age_desc', 'Oldest first'],
              ]}
              onChange={(value) => filter({ sort: value })}
            />
          </>
        )}
        <Select
          label="Rows per page"
          value={String(page_size)}
          options={['10', '20', '50']}
          onChange={(value) => filter({ page_size: Number(value) })}
        />
      </div>
      <Remote result={result}>
        {(data) => (
          <div className="card overflow-hidden">
            <AssetTable items={data.items} />
            <Pager data={data} select={(value) => filter({ page: value })} />
          </div>
        )}
      </Remote>
    </>
  );
}

function TransformerDetail() {
  const { id = '' } = useParams();
  const result = useLoad<Detail>('/api/transformers/' + encodeURIComponent(id));
  return (
    <>
      <Link to="/transformers" className="mb-4 inline-block text-sm font-semibold text-forest hover:underline">
        ← Transformer inventory
      </Link>
      <Remote result={result}>
        {({ asset, loading, maintenance, plan, limitations }) => (
          <>
            <Head title={asset.name} description={asset.transformer_id + ' · ' + asset.region} />
            <div className="mb-6 grid gap-6 lg:grid-cols-2">
              <Panel title="Transformer profile">
                <dl className="grid grid-cols-2 gap-3 text-sm">
                  <dt className="text-ink-muted">Capacity</dt>
                  <dd className="font-medium">{asset.capacity_kva} kVA</dd>
                  <dt className="text-ink-muted">Installed</dt>
                  <dd className="font-medium">{asset.installation_year}</dd>
                  <dt className="text-ink-muted">Condition</dt>
                  <dd className="font-medium">{asset.condition}</dd>
                  <dt className="text-ink-muted">Fleet rank</dt>
                  <dd className="font-medium">#{asset.rank}</dd>
                  <dt className="text-ink-muted">Risk band</dt>
                  <dd>
                    <BandTag value={asset.band} />
                  </dd>
                  <dt className="text-ink-muted">Risk score</dt>
                  <dd className="font-semibold">{scoreText(asset.score)} / 100</dd>
                </dl>
              </Panel>
              <Panel title="Risk explanation">
                <p className="mb-3 text-sm">
                  Data coverage: <strong>{asset.data_quality}</strong>
                </p>
                <ul className="list-disc space-y-1 pl-5 text-sm">
                  {asset.factors.map((factor) => (
                    <li key={factor}>{factor}</li>
                  ))}
                </ul>
                <ul className="mt-4 space-y-1 text-xs text-ink-muted">
                  {limitations.map((limit) => (
                    <li key={limit}>{limit}</li>
                  ))}
                </ul>
              </Panel>
            </div>
            <div className="space-y-6">
              <Panel title="Maintenance plan">
                <p className="font-semibold">{plan.action}</p>
                <p className="mt-1 text-sm text-ink-muted">{plan.reason}</p>
                <p className="mt-2 text-sm">
                  {plan.status} · {plan.suggested_timeframe}
                  {plan.reviewed_by && ' · Reviewed by ' + plan.reviewed_by}
                </p>
                <Link
                  className="btn-secondary mt-3"
                  to={'/planner?search=' + encodeURIComponent(asset.transformer_id)}
                >
                  Open plan in maintenance planner
                </Link>
              </Panel>
              <Panel title="Loading history">
                <Plot
                  rows={loading}
                  x="observed_on"
                  line
                  series={[
                    { key: 'loading_pct', label: 'Average loading (%)', color: '#287B4B' },
                    { key: 'peak_loading_pct', label: 'Peak loading (%)', color: '#E78A32' },
                  ]}
                />
                {loading.length > 0 && (
                  <Table columns={['Observation date', 'Average loading', 'Peak loading']}>
                    {loading.map((row) => (
                      <tr key={row.record_id}>
                        <td>{row.observed_on}</td>
                        <td>{row.loading_pct}%</td>
                        <td>{row.peak_loading_pct}%</td>
                      </tr>
                    ))}
                  </Table>
                )}
              </Panel>
              <Panel title="Maintenance history">
                {maintenance.length ? (
                  <Table columns={['Date', 'Category', 'Observation', 'Status']}>
                    {maintenance.map((row) => (
                      <tr key={row.record_id}>
                        <td>{row.occurred_on}</td>
                        <td>{row.category}</td>
                        <td>{row.observation}</td>
                        <td>{row.status}</td>
                      </tr>
                    ))}
                  </Table>
                ) : (
                  <Empty>No maintenance records for this transformer.</Empty>
                )}
              </Panel>
            </div>
          </>
        )}
      </Remote>
    </>
  );
}

export default function App() {
  const [open, setOpen] = useState(false);
  const [globalSearch, setGlobalSearch] = useState('');
  const [notifOpen, setNotifOpen] = useState(false);
  const [userOpen, setUserOpen] = useState(false);
  const navigate = useNavigate();

  const health = useLoad<{ status: string }>('/health');
  const dashboard = useLoad<Dashboard>('/api/dashboard');
  const isOnline = !health.error && (!health.data || health.data.status === 'ok');

  function handleGlobalSearch(event: FormEvent) {
    event.preventDefault();
    const term = globalSearch.trim();
    navigate(term ? '/transformers?search=' + encodeURIComponent(term) : '/transformers');
  }

  return (
    <div className="min-h-screen bg-canvas text-ink">
      {/* Fixed Forest-Green Sidebar */}
      <aside className="bg-sidebar text-white lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:flex lg:w-64 lg:flex-col lg:justify-between">
        <div>
          <div className="flex items-center justify-between gap-3 border-b border-white/10 px-5 py-5">
            <Link to="/" onClick={() => setOpen(false)} className="flex items-center gap-3">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-forest text-white shadow-sm">
                <Zap size={19} strokeWidth={2} />
              </span>
              <div>
                <span className="brand block font-serif text-lg leading-tight text-white">GridGuard AI</span>
                <span className="block text-[11px] text-sage">Predict • Prevent • Power</span>
              </div>
            </Link>
            <button
              className="rounded-lg p-2 text-slate-200 hover:bg-white/10 lg:hidden"
              aria-label="Toggle navigation"
              aria-expanded={open}
              aria-controls="main-nav"
              onClick={() => setOpen((value) => !value)}
            >
              {open ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>

          <nav
            id="main-nav"
            aria-label="Main navigation"
            className={(open ? 'block' : 'hidden') + ' space-y-1 px-3 py-4 lg:block'}
          >
            {navigation.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  'flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ' +
                  (isActive
                    ? 'bg-[#3A5648] text-white shadow-sm'
                    : 'text-[#C8D4CC] hover:bg-white/10 hover:text-white')
                }
              >
                <Icon size={18} strokeWidth={1.75} />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>
        </div>

        {/* Bottom Visual Card & System Status */}
        <div className={(open ? 'block' : 'hidden') + ' px-4 pb-5 pt-2 lg:block'}>
          <div className="relative overflow-hidden rounded-xl border border-white/15 bg-[#193126]">
            <img
              src={sidebarGridImg}
              alt=""
              aria-hidden="true"
              className="h-32 w-full object-cover object-center opacity-90 brightness-110 contrast-105"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#11231B]/95 via-[#11231B]/35 to-transparent" />
            <div className="relative -mt-12 px-3.5 pb-3.5">
              <p className="text-xs font-semibold leading-snug text-white">Smarter Grid.</p>
              <p className="text-[11px] text-[#DCE6DF]">A More Reliable Tomorrow.</p>
            </div>
          </div>

          <div className="mt-4 flex items-center gap-2.5 px-1 text-xs">
            <span
              className={
                'h-2 w-2 rounded-full ' + (isOnline ? 'bg-[#57C983]' : 'bg-danger')
              }
            />
            <div>
              <p className="font-medium text-white">{isOnline ? 'System Online' : 'System Offline'}</p>
              <p className="text-[11px] text-sage">
                {dashboard.data?.run?.as_of ? `Snapshot: ${dashboard.data.run.as_of}` : 'Local CSV runtime'}
              </p>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="min-w-0 lg:pl-64">
        {/* Top Navigation Bar */}
        <header className="sticky top-0 z-20 border-b border-border bg-canvas/90 backdrop-blur-sm">
          <div className="mx-auto flex max-w-screen-2xl flex-wrap items-center justify-between gap-3 px-5 py-3 sm:px-8">
            <form onSubmit={handleGlobalSearch} className="relative w-full max-w-md flex-1">
              <SearchIcon
                size={16}
                className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-ink-muted"
              />
              <input
                type="search"
                value={globalSearch}
                onChange={(e) => setGlobalSearch(e.target.value)}
                placeholder="Search transformers, regions..."
                aria-label="Global transformer search"
                className="w-full rounded-full border border-border bg-card py-2 pl-10 pr-4 text-sm text-ink placeholder:text-ink-muted outline-none transition-colors focus:border-forest focus:ring-2 focus:ring-forest/15"
              />
            </form>

            <div className="flex items-center gap-3">
              <span className="inline-flex items-center gap-2 rounded-full border border-border bg-card px-3.5 py-1.5 text-xs font-medium text-ink">
                <span className="h-2 w-2 rounded-full bg-forest" />
                Demo Mode • Synthetic Data
              </span>

              {/* Notifications Dropdown */}
              <div className="relative">
                <button
                  type="button"
                  aria-label="Notifications"
                  aria-expanded={notifOpen}
                  onClick={() => {
                    setNotifOpen((v) => !v);
                    setUserOpen(false);
                  }}
                  className="relative flex h-9 w-9 items-center justify-center rounded-full border border-border bg-card text-ink-muted transition-colors hover:bg-[#F1EDE4] hover:text-ink"
                >
                  <Bell size={17} strokeWidth={1.75} />
                  {(dashboard.data?.bands.High ?? 0) > 0 && (
                    <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-danger" />
                  )}
                </button>
                {notifOpen && (
                  <div className="card absolute right-0 mt-2 w-72 p-4 text-xs shadow-lg">
                    <p className="font-semibold text-ink">Fleet Notifications</p>
                    <div className="mt-2.5 space-y-2 text-ink-muted">
                      {dashboard.data ? (
                        <>
                          <p>
                            <strong className="text-danger">{dashboard.data.bands.High}</strong> high-risk
                            transformers require review.
                          </p>
                          <p>
                            <strong className="text-ink">{dashboard.data.pending}</strong> maintenance plans
                            are currently pending.
                          </p>
                          <Link
                            to="/planner"
                            onClick={() => setNotifOpen(false)}
                            className="inline-block pt-1 font-semibold text-forest hover:underline"
                          >
                            Open Maintenance Planner →
                          </Link>
                        </>
                      ) : (
                        <p>No active notifications available.</p>
                      )}
                    </div>
                  </div>
                )}
              </div>

              {/* Workspace User Dropdown */}
              <div className="relative">
                <button
                  type="button"
                  aria-expanded={userOpen}
                  onClick={() => {
                    setUserOpen((v) => !v);
                    setNotifOpen(false);
                  }}
                  className="flex items-center gap-2 rounded-full border border-border bg-card py-1 pl-1.5 pr-3 text-xs font-medium text-ink transition-colors hover:bg-[#F1EDE4]"
                >
                  <span className="flex h-7 w-7 items-center justify-center rounded-full bg-sidebar text-[11px] font-semibold text-white">
                    GG
                  </span>
                  <span className="hidden sm:inline">Grid Engineer</span>
                  <ChevronDown size={14} className="text-ink-muted" />
                </button>
                {userOpen && (
                  <div className="card absolute right-0 mt-2 w-64 p-4 text-xs shadow-lg">
                    <p className="font-semibold text-ink">GridGuard Demo Workspace</p>
                    <p className="mt-1 text-ink-muted">
                      No login in local CSV demo; engineer name is required when saving plan updates.
                    </p>
                    <Link
                      to="/settings"
                      onClick={() => setUserOpen(false)}
                      className="mt-2.5 inline-block font-semibold text-forest hover:underline"
                    >
                      Workspace Settings & Exports →
                    </Link>
                  </div>
                )}
              </div>
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-screen-2xl px-5 py-6 sm:px-8">
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/transformers" element={<Inventory key="inventory" />} />
            <Route path="/transformers/:id" element={<TransformerDetail />} />
            <Route path="/rankings" element={<Inventory key="rankings" rankings />} />
            <Route path="/planner" element={<Planner />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/model" element={<ModelPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route
              path="*"
              element={<Head title="Page unavailable" description="Use the navigation to open a GridGuard page." />}
            />
          </Routes>
        </main>
      </div>
    </div>
  );
}
