import { useEffect, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Download } from 'lucide-react';
import { api, exports, exportUrl, type Band, type ExportName, type Page } from './api';

type Result<T> = { data?: T; error?: string };
export function useLoad<T>(path: string) {
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState<Result<T> & { path: string; revision: number }>();
  useEffect(() => {
    const controller = new AbortController();
    api<T>(path, { signal: controller.signal }).then(
      data => { if (!controller.signal.aborted) setResult({ path, revision, data }); },
      error => { if (!controller.signal.aborted) setResult({ path, revision, error: error.message }); },
    );
    return () => controller.abort();
  }, [path, revision]);
  const current = result?.path === path && result.revision === revision ? result : undefined;
  return { ...current, loading: !current, reload: () => setRevision(value => value + 1) };
}

export function Remote<T>({ result, children }: {
  result: ReturnType<typeof useLoad<T>>; children: (data: T) => ReactNode;
}) {
  if (result.loading) return <p className="card p-6 text-slate-600" role="status">Loading data…</p>;
  if (result.error) return <div className="card flex flex-wrap items-center gap-4 p-6">
    <p role="alert" className="text-red-700">{result.error}</p>
    <button className="btn-secondary" onClick={result.reload}>Retry</button>
  </div>;
  return result.data === undefined ? null : <>{children(result.data)}</>;
}

export function Head({ title, description, action }: { title: string; description: string; action?: ReactNode }) {
  return <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
    <div><h1 className="text-3xl font-extrabold text-ink">{title}</h1>
      <p className="mt-2 text-sm text-slate-600">{description}</p></div>{action}
  </header>;
}

export function Panel({ title, children }: { title: string; children: ReactNode }) {
  return <section className="card min-w-0 p-5"><h2 className="mb-4 text-lg font-bold">{title}</h2>{children}</section>;
}

export function Table({ columns, children }: { columns: string[]; children: ReactNode }) {
  return <div className="overflow-x-auto"><table>
    <thead><tr>{columns.map(column => <th key={column} scope="col">{column}</th>)}</tr></thead>
    <tbody>{children}</tbody>
  </table></div>;
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="p-5 text-sm text-slate-600">{children}</p>;
}

export function Pager<T>({ data, select }: { data: Page<T>; select: (page: number) => void }) {
  const pages = Math.max(1, Math.ceil(data.total / data.page_size));
  return <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 p-4 text-sm">
    <p>Page {data.page} of {pages} · {data.total} results</p>
    <div className="flex gap-2">
      <button className="btn-secondary" disabled={data.page <= 1} onClick={() => select(data.page - 1)}>Previous</button>
      <button className="btn-secondary" disabled={data.page >= pages} onClick={() => select(data.page + 1)}>Next</button>
    </div>
  </div>;
}

export function Select({ label, value, options, onChange }: {
  label: string; value: string; options: (string | [string, string])[]; onChange: (value: string) => void;
}) {
  return <label className="block min-w-0 text-sm font-semibold">{label}
    <select className="input mt-1" value={value} onChange={event => onChange(event.target.value)}>
      {options.map(option => {
        const [key, text] = typeof option === 'string' ? [option, option] : option;
        return <option key={key} value={key}>{text}</option>;
      })}
    </select>
  </label>;
}

export function Search({ value, onChange }: { value: string; onChange: (value: string) => void }) {
  return <label className="text-sm font-semibold">Search transformers
    <input className="input mt-1" type="search" maxLength={100} placeholder="Transformer name or ID" value={value}
      onChange={event => onChange(event.target.value)} />
  </label>;
}

export function DownloadCsv({ name }: { name: ExportName }) {
  return <a className="btn-secondary" href={exportUrl(name)} download><Download size={16} />{exports[name]} CSV</a>;
}

export function AssetLink({ id, children }: { id: string; children?: ReactNode }) {
  return <Link className="font-semibold text-blue hover:underline" to={'/transformers/' + encodeURIComponent(id)}>{children ?? id}</Link>;
}

export function BandTag({ value }: { value: Band }) {
  return <span className={'tag tag-' + value}>{value}</span>;
}

export const scoreText = (score: number) => (score * 100).toFixed(1);

export function Plot({ rows, x, series, line = false }: {
  rows: object[]; x: string; series: { key: string; label: string; color?: string }[]; line?: boolean;
}) {
  if (!rows.length) return <Empty>No records to chart.</Empty>;
  const Chart = line ? LineChart : BarChart;
  return <div className="h-56 min-w-0" aria-hidden="true"><ResponsiveContainer>
    <Chart data={rows} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
      <CartesianGrid stroke="#e2e8f0" vertical={false} /><XAxis dataKey={x} tick={{ fontSize: 11 }} />
      <YAxis width={44} tick={{ fontSize: 11 }} /><Tooltip />
      {series.map(({ key, label, color = '#2368d5' }) => line
        ? <Line key={key} dataKey={key} name={label} stroke={color} strokeWidth={2} dot={false} isAnimationActive={false} />
        : <Bar key={key} dataKey={key} name={label} fill={color} radius={[5, 5, 0, 0]} isAnimationActive={false} />)}
    </Chart>
  </ResponsiveContainer></div>;
}
