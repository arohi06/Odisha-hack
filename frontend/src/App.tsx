import { useState } from 'react';
import { Link, NavLink, Route, Routes, useParams } from 'react-router-dom';
import { Activity, BarChart3, ClipboardList, Database, LayoutDashboard, Menu, Settings2, Zap } from 'lucide-react';
import { type Dashboard, type Detail, type Page, type Settings, type Transformer, bands, query } from './api';
import { AssetLink, BandTag, DownloadCsv, Empty, Head, Pager, Panel, Plot, Remote, Search, Select, Table, scoreText, useLoad } from './ui';
import { AnalyticsPage, ModelPage, SettingsPage } from './reports';
import { Planner } from './planner';

const navigation = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/transformers', label: 'Transformer inventory', icon: Zap },
  { to: '/rankings', label: 'Risk rankings', icon: Activity },
  { to: '/planner', label: 'Maintenance planner', icon: ClipboardList },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/model', label: 'Model information', icon: Database },
  { to: '/settings', label: 'Settings and exports', icon: Settings2 },
];

function AssetTable({ items }: { items: Transformer[] }) {
  if (!items.length) return <Empty>No transformers match these filters.</Empty>;
  return <Table columns={['Rank', 'Transformer', 'Region', 'Installed', 'Condition', 'Risk band', 'Score / 100']}>
    {items.map(asset => <tr key={asset.transformer_id}>
      <td>#{asset.rank}</td><td><AssetLink id={asset.transformer_id}>{asset.name}</AssetLink>
        <p className="text-xs text-slate-600">{asset.transformer_id}</p></td>
      <td>{asset.region}</td><td>{asset.installation_year}</td><td>{asset.condition}</td>
      <td><BandTag value={asset.band} /></td><td>{scoreText(asset.score)}</td>
    </tr>)}
  </Table>;
}

function Overview() {
  const result = useLoad<Dashboard>('/api/dashboard');
  return <><Head title="Fleet overview" description="Transformer condition, ranking, and maintenance workload." />
    <Remote result={result}>{data => <>
      <dl className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          ['Transformers', data.total], ['High risk', data.bands.High], ['Pending plans', data.pending],
          ['Average latest loading', data.average_latest_loading_pct === null ? 'Unavailable' : data.average_latest_loading_pct + '%'],
        ].map(([label, value]) => <div className="card p-5" key={label}><dt className="text-sm text-slate-600">{label}</dt>
          <dd className="mt-2 text-3xl font-extrabold">{value}</dd></div>)}
      </dl>
      <div className="mb-6 grid gap-6 lg:grid-cols-2">
        <Panel title="Risk distribution">
          <Plot rows={bands.map(name => ({ name, count: data.bands[name] }))} x="name" series={[{ key: 'count', label: 'Transformers' }]} />
          <p className="text-sm text-slate-600">{bands.map(name => name + ' ' + data.bands[name]).join(' · ')}</p>
        </Panel>
        <Panel title="Maintenance and model"><dl className="space-y-3 text-sm">
          <div className="flex justify-between gap-3"><dt>Historical records</dt><dd>{data.maintenance_records}</dd></div>
          {Object.entries(data.plan_statuses).map(([status, count]) => <div className="flex justify-between gap-3" key={status}><dt>{status}</dt><dd>{count}</dd></div>)}
          <div className="flex justify-between gap-3"><dt>Model snapshot</dt><dd>{data.run.version} · {data.run.as_of}</dd></div>
        </dl></Panel>
      </div>
      <Panel title="Top-ranked transformers"><AssetTable items={data.top_risks} />
        <Link className="btn-secondary mt-4" to="/rankings">View risk rankings</Link>
      </Panel>
    </>}</Remote></>;
}

function Inventory({ rankings = false }: { rankings?: boolean }) {
  const [filters, setFilters] = useState({ search: '', band: '', region: '', sort: 'risk_desc', page: 1, page_size: 20 });
  const regionOptions = useLoad<Settings>('/api/settings');
  const { search, band, region, sort, page, page_size } = filters;
  const params = rankings ? { search: search.trim(), band, page, page_size } : { ...filters, search: search.trim() };
  const result = useLoad<Page<Transformer>>(query(rankings ? '/api/rankings' : '/api/transformers', params));
  const filter = (values: Partial<typeof filters>) => setFilters(current => ({ ...current, page: 1, ...values }));
  return <><Head title={rankings ? 'Risk rankings' : 'Transformer inventory'}
    description={rankings ? 'Fleet-wide rank and relative risk score from the synthetic model.' : 'Search the fleet and open a transformer to review its history and maintenance plan.'}
    action={<DownloadCsv name={rankings ? 'predictions' : 'transformers'} />} />
    <div className="card mb-5 grid items-end gap-4 p-4 sm:grid-cols-2 xl:grid-cols-5">
      <Search value={search} onChange={value => filter({ search: value })} />
      <Select label="Risk band" value={band} options={[[ '', 'All bands'], ...bands]} onChange={value => filter({ band: value })} />
      {!rankings && <>
        <Select label="Region" value={region} options={[[ '', 'All regions'], ...(regionOptions.data?.regions ?? [])]} onChange={value => filter({ region: value })} />
        <Select label="Sort by" value={sort} options={[[ 'risk_desc', 'Highest risk'], ['risk_asc', 'Lowest risk'], ['id', 'Transformer ID'], ['age_desc', 'Oldest first']]} onChange={value => filter({ sort: value })} />
      </>}
      <Select label="Rows per page" value={String(page_size)} options={['10', '20', '50']} onChange={value => filter({ page_size: Number(value) })} />
    </div>
    <Remote result={result}>{data => <div className="card overflow-hidden">
      <AssetTable items={data.items} /><Pager data={data} select={value => filter({ page: value })} />
    </div>}</Remote></>;
}

function TransformerDetail() {
  const { id = '' } = useParams();
  const result = useLoad<Detail>('/api/transformers/' + encodeURIComponent(id));
  return <><Link to="/transformers" className="mb-4 inline-block text-sm font-semibold text-blue hover:underline">← Transformer inventory</Link>
    <Remote result={result}>{({ asset, loading, maintenance, plan, limitations }) => <>
      <Head title={asset.name} description={asset.transformer_id + ' · ' + asset.region} />
      <div className="mb-6 grid gap-6 lg:grid-cols-2">
        <Panel title="Transformer profile"><dl className="grid grid-cols-2 gap-3 text-sm">
          <dt>Capacity</dt><dd>{asset.capacity_kva} kVA</dd><dt>Installed</dt><dd>{asset.installation_year}</dd>
          <dt>Condition</dt><dd>{asset.condition}</dd><dt>Fleet rank</dt><dd>#{asset.rank}</dd>
          <dt>Risk band</dt><dd><BandTag value={asset.band} /></dd><dt>Risk score</dt><dd>{scoreText(asset.score)} / 100</dd>
        </dl></Panel>
        <Panel title="Risk explanation">
          <p className="mb-3 text-sm">Data coverage: <strong>{asset.data_quality}</strong></p>
          <ul className="list-disc space-y-1 pl-5 text-sm">{asset.factors.map(factor => <li key={factor}>{factor}</li>)}</ul>
          <ul className="mt-4 space-y-1 text-xs text-slate-600">{limitations.map(limit => <li key={limit}>{limit}</li>)}</ul>
        </Panel>
      </div>
      <div className="space-y-6">
        <Panel title="Maintenance plan">
          <p className="font-semibold">{plan.action}</p><p className="mt-1 text-sm text-slate-600">{plan.reason}</p>
          <p className="mt-2 text-sm">{plan.status} · {plan.suggested_timeframe}{plan.reviewed_by && ' · Reviewed by ' + plan.reviewed_by}</p>
          <Link className="btn-secondary mt-3" to={'/planner?search=' + encodeURIComponent(asset.transformer_id)}>Open plan in maintenance planner</Link>
        </Panel>
        <Panel title="Loading history">
          <Plot rows={loading} x="observed_on" line series={[{ key: 'loading_pct', label: 'Average loading (%)' }, { key: 'peak_loading_pct', label: 'Peak loading (%)', color: '#b65b20' }]} />
          {loading.length > 0 && <Table columns={['Observation date', 'Average loading', 'Peak loading']}>
            {loading.map(row => <tr key={row.record_id}><td>{row.observed_on}</td><td>{row.loading_pct}%</td><td>{row.peak_loading_pct}%</td></tr>)}
          </Table>}
        </Panel>
        <Panel title="Maintenance history">{maintenance.length
          ? <Table columns={['Date', 'Category', 'Observation', 'Status']}>
            {maintenance.map(row => <tr key={row.record_id}><td>{row.occurred_on}</td><td>{row.category}</td><td>{row.observation}</td><td>{row.status}</td></tr>)}
          </Table>
          : <Empty>No maintenance records for this transformer.</Empty>}</Panel>
      </div>
    </>}</Remote></>;
}

export default function App() {
  const [open, setOpen] = useState(false);
  return <div className="min-h-screen lg:grid lg:grid-cols-[16rem_minmax(0,1fr)]">
    <aside className="bg-navy text-white">
      <div className="flex items-center justify-between gap-3 border-b border-white/10 px-5 py-5">
        <Link to="/" onClick={() => setOpen(false)} className="brand flex items-center gap-3 text-lg font-extrabold"><Zap size={22} /> GridGuard AI</Link>
        <button className="rounded p-2 lg:hidden" aria-label="Toggle navigation" aria-expanded={open} aria-controls="main-nav" onClick={() => setOpen(value => !value)}><Menu size={22} /></button>
      </div>
      <nav id="main-nav" aria-label="Main navigation" className={(open ? 'block' : 'hidden') + ' space-y-1 px-3 py-4 lg:block'}>
        {navigation.map(({ to, label, icon: Icon }) => <NavLink key={to} to={to} end onClick={() => setOpen(false)}
          className={({ isActive }) => 'flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-semibold ' + (isActive ? 'bg-white/15 text-white' : 'text-slate-300 hover:bg-white/10')}>
          <Icon size={18} />{label}
        </NavLink>)}
      </nav>
    </aside>
    <div className="min-w-0">
      <div className="border-b border-slate-200 bg-white px-5 py-4 sm:px-8"><span className="tag tag-Medium">DEMO / SYNTHETIC DATA</span></div>
      <main className="mx-auto max-w-screen-2xl px-5 py-7 sm:px-8">
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/transformers" element={<Inventory key="inventory" />} />
          <Route path="/transformers/:id" element={<TransformerDetail />} />
          <Route path="/rankings" element={<Inventory key="rankings" rankings />} />
          <Route path="/planner" element={<Planner />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/model" element={<ModelPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Head title="Page unavailable" description="Use the navigation to open a GridGuard page." />} />
        </Routes>
      </main>
    </div>
  </div>;
}
