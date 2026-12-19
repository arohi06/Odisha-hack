import { useEffect, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Download, RefreshCw } from 'lucide-react';
import { api, exports, exportUrl, type Band, type ExportName, type Page } from './api';

type Result<T> = { data?: T; error?: string };

export function useLoad<T>(path: string) {
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState<Result<T> & { path: string; revision: number }>();

  useEffect(() => {
    const controller = new AbortController();
    api<T>(path, { signal: controller.signal }).then(
      (data) => {
        if (!controller.signal.aborted) setResult({ path, revision, data });
      },
      (error) => {
        if (!controller.signal.aborted) setResult({ path, revision, error: error.message });
      },
    );
    return () => controller.abort();
  }, [path, revision]);

  const current = result?.path === path && result.revision === revision ? result : undefined;
  return { ...current, loading: !current, reload: () => setRevision((value) => value + 1) };
}

export function Remote<T>({
  result,
  children,
}: {
  result: ReturnType<typeof useLoad<T>>;
  children: (data: T) => ReactNode;
}) {
  if (result.loading) {
    return (
      <div className="card flex items-center gap-3 p-6 text-sm text-ink-muted" role="status">
        <RefreshCw size={16} className="animate-spin text-forest" />
        <span>Loading data…</span>
      </div>
    );
  }
  if (result.error) {
    return (
      <div className="card flex flex-wrap items-center justify-between gap-4 border-danger/30 bg-[#FDF5F4] p-6">
        <p role="alert" className="text-sm font-medium text-danger">
          {result.error}
        </p>
        <button className="btn-secondary" onClick={result.reload}>
          Retry
        </button>
      </div>
    );
  }
  return result.data === undefined ? null : <>{children(result.data)}</>;
}

export function Head({
  title,
  description,
  action,
  serif = false,
}: {
  title: string;
  description: string;
  action?: ReactNode;
  serif?: boolean;
}) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className={(serif ? 'font-serif text-4xl font-normal' : 'text-2xl font-bold') + ' text-ink'}>
          {title}
        </h1>
        <p className="mt-1.5 text-sm text-ink-muted">{description}</p>
      </div>
      {action}
    </header>
  );
}

export function Panel({
  title,
  action,
  children,
  className = '',
}: {
  title: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={'card min-w-0 p-5 ' + className}>
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-ink">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}

export function Table({ columns, children }: { columns: string[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto">
      <table>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column} scope="col">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="p-5 text-sm text-ink-muted">{children}</p>;
}

export function Pager<T>({ data, select }: { data: Page<T>; select: (page: number) => void }) {
  const pages = Math.max(1, Math.ceil(data.total / data.page_size));
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border px-4 py-3 text-sm text-ink-muted">
      <p>
        Page {data.page} of {pages} · {data.total} results
      </p>
      <div className="flex gap-2">
        <button className="btn-secondary" disabled={data.page <= 1} onClick={() => select(data.page - 1)}>
          Previous
        </button>
        <button className="btn-secondary" disabled={data.page >= pages} onClick={() => select(data.page + 1)}>
          Next
        </button>
      </div>
    </div>
  );
}

export function Select({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: (string | [string, string])[];
  onChange: (value: string) => void;
}) {
  return (
    <label className="block min-w-0 text-xs font-semibold text-ink-muted">
      {label}
      <select className="input mt-1.5" value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => {
          const [key, text] = typeof option === 'string' ? [option, option] : option;
          return (
            <option key={key} value={key}>
              {text}
            </option>
          );
        })}
      </select>
    </label>
  );
}

export function Search({ value, onChange }: { value: string; onChange: (value: string) => void }) {
  return (
    <label className="block min-w-0 text-xs font-semibold text-ink-muted">
      Search transformers
      <input
        className="input mt-1.5"
        type="search"
        maxLength={100}
        placeholder="Transformer name or ID"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

export function DownloadCsv({ name }: { name: ExportName }) {
  return (
    <a className="btn-secondary" href={exportUrl(name)} download>
      <Download size={15} />
      {exports[name]} CSV
    </a>
  );
}

export function AssetLink({ id, children }: { id: string; children?: ReactNode }) {
  return (
    <Link className="font-semibold text-forest hover:underline" to={'/transformers/' + encodeURIComponent(id)}>
      {children ?? id}
    </Link>
  );
}

export function BandTag({ value }: { value: Band }) {
  return <span className={'tag tag-' + value}>{value}</span>;
}

export const scoreText = (score: number) => (score * 100).toFixed(1);

export function Plot({
  rows,
  x,
  series,
  line = false,
}: {
  rows: object[];
  x: string;
  series: { key: string; label: string; color?: string }[];
  line?: boolean;
}) {
  if (!rows.length) return <Empty>No records to chart.</Empty>;
  const Chart = line ? LineChart : BarChart;
  return (
    <div className="h-56 min-w-0" aria-hidden="true">
      <ResponsiveContainer>
        <Chart data={rows} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="#E8E5DD" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey={x} tick={{ fontSize: 11, fill: '#68736C' }} axisLine={{ stroke: '#E8E5DD' }} tickLine={false} />
          <YAxis width={44} tick={{ fontSize: 11, fill: '#68736C' }} axisLine={false} tickLine={false} />
          <Tooltip
            contentStyle={{
              backgroundColor: '#FCFAF6',
              borderColor: '#E8E5DD',
              borderRadius: '12px',
              fontSize: '12px',
              color: '#19251F',
            }}
          />
          {series.map(({ key, label, color = '#287B4B' }) =>
            line ? (
              <Line
                key={key}
                type="monotone"
                dataKey={key}
                name={label}
                stroke={color}
                strokeWidth={2}
                dot={{ r: 3, fill: color, strokeWidth: 0 }}
                activeDot={{ r: 5 }}
                isAnimationActive={false}
              />
            ) : (
              <Bar key={key} dataKey={key} name={label} fill={color} radius={[6, 6, 0, 0]} isAnimationActive={false} />
            ),
          )}
        </Chart>
      </ResponsiveContainer>
    </div>
  );
}
