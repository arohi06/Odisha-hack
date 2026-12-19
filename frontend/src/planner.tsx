import { useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api, bands, query, statuses, type Page, type RankedPlan } from './api';
import { AssetLink, BandTag, DownloadCsv, Empty, Head, Pager, Remote, Search, Select, Table, useLoad } from './ui';

function PlanEditor({ plan, reviewer, onSaved }: { plan: RankedPlan; reviewer: string; onSaved: () => void }) {
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const name = reviewer.trim();

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!status || name.length < 2 || busy) return;
    setBusy(true);
    setError('');
    try {
      await api('/api/maintenance-plans/' + encodeURIComponent(plan.plan_id), {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status, expected_status: plan.status, reviewed_by: name }),
      });
      onSaved();
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (!plan.allowed_statuses.length) return <span className="text-xs text-ink-muted">Workflow complete</span>;
  return (
    <form className="min-w-44 space-y-2" onSubmit={save}>
      <Select
        label={'Next status for ' + plan.transformer_id}
        value={status}
        options={[['', 'Choose status'], ...plan.allowed_statuses]}
        onChange={setStatus}
      />
      <button className="btn-primary w-full" type="submit" disabled={busy || !status || name.length < 2}>
        {busy ? 'Saving…' : 'Save status'}
      </button>
      {error && (
        <p className="text-xs text-danger" role="alert">
          {error}
        </p>
      )}
    </form>
  );
}

export function Planner() {
  const [params, setParams] = useSearchParams();
  const search = params.get('search') ?? '';
  const [filters, setFilters] = useState({ status: '', priority: '', page: 1, page_size: 20 });
  const [reviewer, setReviewer] = useState('');
  const [notice, setNotice] = useState('');
  const result = useLoad<Page<RankedPlan>>(query('/api/maintenance-plans', { ...filters, search: search.trim() }));

  const filter = (values: Partial<typeof filters>) => {
    setNotice('');
    setFilters((current) => ({ ...current, page: 1, ...values }));
  };

  return (
    <>
      <Head
        title="Maintenance planner"
        description="Review suggested work and update the status of synthetic maintenance plans."
        action={<DownloadCsv name="plans" />}
      />
      <div className="card mb-5 grid items-end gap-4 p-4 sm:grid-cols-2 xl:grid-cols-5">
        <Search
          value={search}
          onChange={(value) => {
            setParams(value ? { search: value } : {}, { replace: true });
            filter({});
          }}
        />
        <Select
          label="Status"
          value={filters.status}
          options={[['', 'All statuses'], ...statuses]}
          onChange={(value) => filter({ status: value })}
        />
        <Select
          label="Priority"
          value={filters.priority}
          options={[['', 'All priorities'], ...bands]}
          onChange={(value) => filter({ priority: value })}
        />
        <Select
          label="Rows per page"
          value={String(filters.page_size)}
          options={['10', '20', '50']}
          onChange={(value) => filter({ page_size: Number(value) })}
        />
        <label className="block min-w-0 text-xs font-semibold text-ink-muted">
          Reviewer name
          <input
            className="input mt-1.5"
            maxLength={80}
            value={reviewer}
            onChange={(event) => setReviewer(event.target.value)}
            placeholder="Required to save"
          />
        </label>
      </div>
      {notice && (
        <p role="status" className="mb-4 rounded-xl border border-sage bg-sage-muted p-3 text-sm font-semibold text-forest">
          {notice}
        </p>
      )}
      <Remote result={result}>
        {(data) => (
          <div className="card overflow-hidden">
            {data.items.length ? (
              <Table columns={['Transformer', 'Suggested work', 'Priority', 'Current status', 'Update']}>
                {data.items.map((plan) => (
                  <tr key={plan.plan_id}>
                    <td>
                      <AssetLink id={plan.transformer_id} />
                      <p className="mt-1 text-xs text-ink-muted">Fleet rank #{plan.rank}</p>
                    </td>
                    <td>
                      <p className="font-semibold">{plan.action}</p>
                      <p className="mt-1 text-xs text-ink-muted">{plan.reason}</p>
                      <p className="mt-1 text-xs text-ink-muted">{plan.suggested_timeframe}</p>
                    </td>
                    <td>
                      <BandTag value={plan.priority} />
                    </td>
                    <td>
                      <p className="font-semibold">{plan.status}</p>
                      {plan.reviewed_by && (
                        <p className="mt-1 text-xs text-ink-muted">
                          {plan.reviewed_by} · {plan.updated_at}
                        </p>
                      )}
                    </td>
                    <td>
                      <PlanEditor
                        plan={plan}
                        reviewer={reviewer}
                        onSaved={() => {
                          setNotice('Saved status for ' + plan.transformer_id + '.');
                          if (filters.status && data.items.length === 1 && filters.page > 1) {
                            setFilters((current) => ({ ...current, page: current.page - 1 }));
                          }
                          result.reload();
                        }}
                      />
                    </td>
                  </tr>
                ))}
              </Table>
            ) : (
              <Empty>No maintenance plans match these filters.</Empty>
            )}
            <Pager data={data} select={(page) => filter({ page })} />
          </div>
        )}
      </Remote>
    </>
  );
}
