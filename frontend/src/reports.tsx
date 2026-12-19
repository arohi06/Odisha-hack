import { type Analytics, type ModelReport, type Settings, bands, exports, type ExportName } from './api';
import { DownloadCsv, Empty, Head, Panel, Plot, Remote, Table, useLoad } from './ui';

function DataChart({
  title,
  rows,
  axis,
  percent = false,
  valueLabel,
  line = false,
}: {
  title: string;
  rows: { label: string; value: number }[];
  axis: string;
  percent?: boolean;
  valueLabel: string;
  line?: boolean;
}) {
  return (
    <Panel title={title}>
      <Plot rows={rows} x="label" series={[{ key: 'value', label: valueLabel }]} line={line} />
      {rows.length > 0 && (
        <details className="mt-4 text-sm">
          <summary className="cursor-pointer font-semibold text-forest">View chart data</summary>
          <Table columns={[axis, valueLabel]}>
            {rows.map((row) => (
              <tr key={row.label}>
                <td>{row.label}</td>
                <td>
                  {row.value}
                  {percent ? '%' : ''}
                </td>
              </tr>
            ))}
          </Table>
        </details>
      )}
    </Panel>
  );
}

export function AnalyticsPage() {
  const result = useLoad<Analytics>('/api/analytics');
  return (
    <>
      <Head
        title="Fleet analytics"
        description="Risk bands, regional inventory, and historical patterns in the synthetic dataset."
      />
      <Remote result={result}>
        {(data) => (
          <div className="grid gap-6 lg:grid-cols-2">
            <DataChart
              title="Loading trend"
              axis="Month"
              percent
              valueLabel="Average loading (%)"
              line
              rows={data.loading_trend.map((row) => ({ label: row.month, value: row.average_pct }))}
            />
            <DataChart
              title="Maintenance activity"
              axis="Month"
              valueLabel="Records"
              line
              rows={data.maintenance_trend.map((row) => ({ label: row.month, value: row.count }))}
            />
            <DataChart
              title="Maintenance categories"
              axis="Category"
              valueLabel="Records"
              rows={data.categories.map((row) => ({ label: row.name, value: row.count }))}
            />
            <DataChart
              title="Transformers by region"
              axis="Region"
              valueLabel="Transformers"
              rows={data.regions.map((row) => ({ label: row.name, value: row.count }))}
            />
            <DataChart
              title="Risk bands"
              axis="Band"
              valueLabel="Transformers"
              rows={bands.map((label) => ({ label, value: data.bands[label] }))}
            />
            <Panel title="Source snapshot">
              <p className="text-sm text-ink-muted">
                {data.model.model_version} · {data.model.as_of}
              </p>
            </Panel>
          </div>
        )}
      </Remote>
    </>
  );
}

const modelName = (name: string) =>
  name === 'logistic_regression' ? 'Logistic regression' : 'Prior-rate baseline';
const metric = (value: number | null) => (value === null ? 'Unavailable' : value.toFixed(4));

export function ModelPage() {
  const result = useLoad<{ items: ModelReport[] }>('/api/model-runs');
  return (
    <>
      <Head
        title="Model insights"
        description="Training snapshot, synthetic holdout metrics, and score interpretation."
      />
      <Remote result={result}>
        {(data) => {
          const run = data.items[0];
          if (!run) return <Empty>No model run is available.</Empty>;
          return (
            <div className="space-y-6">
              <Panel title={run.model_version}>
                <dl className="grid grid-cols-2 gap-3 text-sm">
                  <dt className="text-ink-muted">Selected model</dt>
                  <dd className="font-medium">{modelName(run.selected)}</dd>
                  <dt className="text-ink-muted">Feature cutoff</dt>
                  <dd className="font-medium">{run.as_of}</dd>
                  <dt className="text-ink-muted">Training transformers</dt>
                  <dd className="font-medium">{run.training_assets}</dd>
                  <dt className="text-ink-muted">Validation transformers</dt>
                  <dd className="font-medium">{run.validation_assets}</dd>
                </dl>
              </Panel>
              <Panel title="Synthetic validation metrics">
                <Table columns={['Model', 'Average precision', 'Precision at 20', 'Recall at 50', 'ROC AUC']}>
                  {Object.entries(run.comparison).map(([name, scores]) => (
                    <tr key={name}>
                      <td className="font-medium">{modelName(name)}</td>
                      <td>{metric(scores.average_precision)}</td>
                      <td>{metric(scores.precision_at_20)}</td>
                      <td>{metric(scores.recall_at_50)}</td>
                      <td>{metric(scores.roc_auc)}</td>
                    </tr>
                  ))}
                </Table>
              </Panel>
              <Panel title="Interpretation and limitations">
                <ul className="list-disc space-y-2 pl-5 text-sm text-ink-muted">
                  {run.limitations.map((limit) => (
                    <li key={limit}>{limit}</li>
                  ))}
                  <li>
                    High is the top 20% of ranks, Medium extends through the top 50%, and the remaining ranks
                    are Low. Boundaries round up.
                  </li>
                  <li>
                    Transformer explanations show observed evidence and, for logistic regression, the largest
                    positive feature contributions to the log-odds.
                  </li>
                </ul>
              </Panel>
            </div>
          );
        }}
      </Remote>
    </>
  );
}

export function SettingsPage() {
  const result = useLoad<Settings>('/api/settings');
  return (
    <>
      <Head
        title="Settings and exports"
        description="View workspace provenance and download complete synthetic datasets."
      />
      <Remote result={result}>
        {(data) => (
          <div className="grid gap-6 lg:grid-cols-2">
            <Panel title={data.title}>
              <dl className="space-y-3 text-sm">
                <div>
                  <dt className="font-semibold text-ink">Dataset</dt>
                  <dd className="text-ink-muted">
                    {data.data_label} · {data.asset_count} transformers
                  </dd>
                </div>
                <div>
                  <dt className="font-semibold text-ink">Model</dt>
                  <dd className="text-ink-muted">{data.model_version}</dd>
                </div>
                <div>
                  <dt className="font-semibold text-ink">Access</dt>
                  <dd className="text-ink-muted">{data.authentication}</dd>
                </div>
              </dl>
            </Panel>
            <Panel title="CSV exports">
              <div className="flex flex-wrap gap-2">
                {(Object.keys(exports) as ExportName[]).map((name) => (
                  <DownloadCsv key={name} name={name} />
                ))}
              </div>
            </Panel>
          </div>
        )}
      </Remote>
    </>
  );
}
