import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import App from './App';
import type { Analytics, Dashboard, Detail, ModelReport, RankedPlan, Settings, Transformer } from './api';

vi.mock('recharts', () => {
  const Chart = ({ children }: { children?: React.ReactNode }) => <div>{children}</div>;
  return {
    ResponsiveContainer: Chart,
    BarChart: Chart,
    LineChart: Chart,
    AreaChart: Chart,
    PieChart: Chart,
    Bar: Chart,
    Line: Chart,
    Area: Chart,
    Pie: Chart,
    Cell: Chart,
    CartesianGrid: Chart,
    Tooltip: Chart,
    XAxis: Chart,
    YAxis: Chart,
  };
});

const asset: Transformer = {
  transformer_id: 'DEMO-TX-0001',
  name: 'Demo transformer 0001',
  region: 'Coastal North',
  capacity_kva: 500,
  installation_year: 2005,
  condition: 'Fair',
  band: 'High',
  rank: 1,
  score: 0.87,
  data_quality: 'Available',
  factors: ['Observed: Peak loading 125%'],
};

const plan: RankedPlan = {
  transformer_id: asset.transformer_id,
  plan_id: 'DEMO-PLAN-0001',
  priority: 'High',
  action: 'Engineer inspection',
  reason: asset.factors[0],
  suggested_timeframe: 'Within 7 days',
  status: 'Pending',
  reviewed_by: '',
  updated_at: '2026-06-01',
  allowed_statuses: ['Approved', 'Deferred'],
  rank: 1,
  score: 0.87,
};

const model: ModelReport = {
  model_version: 'demo-csv-v1',
  as_of: '2026-06-01',
  selected: 'logistic_regression',
  training_assets: 112,
  validation_assets: 38,
  limitations: ['Synthetic labels and records are fictional'],
  comparison: {
    logistic_regression: { average_precision: 0.58, roc_auc: 0.65, precision_at_20: 0.35, recall_at_50: 1 },
  },
};

const settings: Settings = {
  title: 'GridGuard AI demo workspace',
  data_label: 'DEMO / SYNTHETIC DATA',
  asset_count: 150,
  model_version: model.model_version,
  regions: [asset.region],
  limitations: model.limitations,
  authentication: 'No login in local CSV demo',
};

const analytics: Analytics = {
  model,
  bands: { High: 30, Medium: 45, Low: 75 },
  categories: [{ name: 'Fault', count: 90 }],
  regions: [{ name: asset.region, count: 39 }],
  loading_trend: [{ month: '2026-05', average_pct: 92 }],
  maintenance_trend: [{ month: '2026-05', count: 25 }],
};

const dashboard: Dashboard = {
  total: 150,
  bands: { High: 30, Medium: 45, Low: 75 },
  pending: 150,
  plan_statuses: { Pending: 150 },
  maintenance_records: 640,
  average_latest_loading_pct: 92,
  top_risks: [asset],
  run: { version: model.model_version, as_of: model.as_of },
};

const response = (body: unknown, status = 200) => Promise.resolve(new Response(JSON.stringify(body), { status }));

function show(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('CSV application', () => {
  it('loads API overview directly without sending credentials', async () => {
    const fetch = vi.fn((input: string) => {
      if (input === '/health') return response({ status: 'ok' });
      if (input === '/api/analytics') return response(analytics);
      if (input.startsWith('/api/maintenance-plans')) {
        return response({ total: 1, page: 1, page_size: 4, items: [plan] });
      }
      return response(dashboard);
    });
    vi.stubGlobal('fetch', fetch);
    show('/');
    expect(await screen.findByRole('heading', { name: 'GridGuard AI' })).toBeTruthy();
    expect(await screen.findByText('92%')).toBeTruthy();
    expect(await screen.findByText('System Healthy')).toBeTruthy();
    expect(fetch.mock.calls.map(([url]) => url)).toContain('/api/dashboard');
  });

  it('requests inventory pagination, filters, and search, then opens real detail contract', async () => {
    const detail: Detail = { asset, plan, loading: [], maintenance: [], limitations: model.limitations };
    const fetch = vi.fn((input: string) => {
      if (input === '/health') return response({ status: 'ok' });
      if (input === '/api/dashboard') return response(dashboard);
      if (input === '/api/settings') return response(settings);
      if (input.endsWith('/' + asset.transformer_id)) return response(detail);
      const url = new URL(input, 'http://localhost');
      return response({ total: 31, page: Number(url.searchParams.get('page')), page_size: 20, items: [asset] });
    });
    vi.stubGlobal('fetch', fetch);
    show('/transformers');
    fireEvent.click(await screen.findByRole('button', { name: 'Next' }));
    await screen.findByText('Page 2 of 2 · 31 results');
    fireEvent.change(screen.getByLabelText('Risk band'), { target: { value: 'High' } });
    fireEvent.change(screen.getByLabelText('Region'), { target: { value: asset.region } });
    fireEvent.change(screen.getByLabelText('Search transformers'), { target: { value: '0001' } });
    await waitFor(() =>
      expect(fetch.mock.calls.map(([url]) => url)).toContain(
        '/api/transformers?search=0001&band=High&region=Coastal+North&sort=risk_desc&page=1&page_size=20',
      ),
    );
    fireEvent.click(await screen.findByRole('link', { name: asset.name }));
    expect(await screen.findByText(asset.factors[0], { selector: 'li' })).toBeTruthy();
    expect(screen.getByText('No maintenance records for this transformer.')).toBeTruthy();
  });

  it('updates maintenance with the expected status and reviewer, and refreshes the plan', async () => {
    let current = plan;
    const fetch = vi.fn((input: string, options?: RequestInit) => {
      if (input === '/health') return response({ status: 'ok' });
      if (input === '/api/dashboard') return response(dashboard);
      if (options?.method === 'PATCH') {
        expect(input).toBe('/api/maintenance-plans/' + plan.plan_id);
        expect(JSON.parse(options.body as string)).toEqual({
          status: 'Approved',
          expected_status: 'Pending',
          reviewed_by: 'Arohi Tyagi',
        });
        current = { ...plan, status: 'Approved', reviewed_by: 'Arohi Tyagi', allowed_statuses: ['Scheduled', 'Deferred'] };
        return response({ item: current });
      }
      return response({ total: 1, page: 1, page_size: 20, items: [current] });
    });
    vi.stubGlobal('fetch', fetch);
    show('/planner?search=DEMO-TX-0001');
    expect(screen.getByLabelText('Search transformers')).toHaveProperty('value', asset.transformer_id);
    const row = await screen.findByRole('row', { name: /Engineer inspection/ });
    fireEvent.change(screen.getByLabelText('Reviewer name'), { target: { value: 'Arohi Tyagi' } });
    fireEvent.change(within(row).getByRole('combobox'), { target: { value: 'Approved' } });
    fireEvent.click(within(row).getByRole('button', { name: 'Save status' }));
    expect(await screen.findByText('Approved', { selector: 'p' })).toBeTruthy();
    expect(screen.getByText('Saved status for DEMO-TX-0001.')).toBeTruthy();
  });

  it('opens rankings, analytics, model details, and all CSV exports', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) => {
        if (url === '/health') return response({ status: 'ok' });
        if (url === '/api/dashboard') return response(dashboard);
        if (url === '/api/settings') return response(settings);
        if (url === '/api/analytics') return response(analytics);
        if (url === '/api/model-runs') return response({ items: [model] });
        return response({ total: 1, page: 1, page_size: 20, items: [asset] });
      }),
    );
    show('/rankings');
    expect(await screen.findByRole('link', { name: asset.name })).toBeTruthy();
    fireEvent.click(screen.getByRole('link', { name: 'Analytics' }));
    expect(await screen.findByRole('heading', { name: 'Loading trend' })).toBeTruthy();
    fireEvent.click(screen.getByRole('link', { name: 'Model Insights' }));
    expect(await screen.findByText('0.5800')).toBeTruthy();
    fireEvent.click(screen.getByRole('link', { name: 'Settings' }));
    const csv = await screen.findAllByRole('link', { name: /CSV$/ });
    expect(csv.map((link) => link.getAttribute('href'))).toEqual([
      '/api/export/transformers',
      '/api/export/loading',
      '/api/export/maintenance',
      '/api/export/predictions',
      '/api/export/plans',
    ]);
  });

  it('shows API errors and allows retry', async () => {
    const fetch = vi.fn((url: string) => {
      if (url === '/health') return response({ status: 'ok' });
      if (url === '/api/dashboard') return response(dashboard);
      return response({ detail: 'Synthetic data unavailable' }, 503);
    });
    vi.stubGlobal('fetch', fetch);
    show('/settings');
    expect((await screen.findByRole('alert')).textContent).toBe('Synthetic data unavailable');
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) => {
        if (url === '/health') return response({ status: 'ok' });
        if (url === '/api/dashboard') return response(dashboard);
        return response(settings);
      }),
    );
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
    expect(await screen.findByRole('heading', { name: settings.title })).toBeTruthy();
  });
});
