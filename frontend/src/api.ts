export type Band = 'High' | 'Medium' | 'Low';
export const bands: Band[] = ['High', 'Medium', 'Low'];
export type Status = 'Pending' | 'Approved' | 'Scheduled' | 'Completed' | 'Deferred';
export const statuses: Status[] = ['Pending', 'Approved', 'Scheduled', 'Completed', 'Deferred'];

export type Page<T> = { total: number; page: number; page_size: number; items: T[] };
export type Transformer = {
  transformer_id: string; name: string; region: string; installation_year: number;
  capacity_kva: number; condition: string; rank: number; band: Band; score: number;
  factors: string[]; data_quality: 'Available' | 'Limited';
};
export type Plan = {
  plan_id: string; transformer_id: string; priority: Band; action: string; reason: string;
  suggested_timeframe: string; status: Status; reviewed_by: string; updated_at: string;
  allowed_statuses: Status[];
};
export type RankedPlan = Plan & { rank: number; score: number };
export type LoadingRecord = {
  record_id: string; observed_on: string; loading_pct: number; peak_loading_pct: number;
};
export type MaintenanceRecord = {
  record_id: string; occurred_on: string; category: string; observation: string; status: string;
};
export type Detail = {
  asset: Transformer; loading: LoadingRecord[]; maintenance: MaintenanceRecord[];
  plan: Plan; limitations: string[];
};
export type Dashboard = {
  total: number; bands: Record<Band, number>; pending: number; plan_statuses: Partial<Record<Status, number>>;
  maintenance_records: number; average_latest_loading_pct: number | null;
  top_risks: Transformer[]; run: { version: string; as_of: string };
};
type Metrics = {
  average_precision: number; precision_at_20: number; recall_at_50: number; roc_auc: number | null;
};
export type ModelReport = {
  model_version: string; as_of: string; training_assets: number; validation_assets: number;
  comparison: Record<string, Metrics>; selected: string; limitations: string[];
};
export type Count = { name: string; count: number };
export type Analytics = {
  bands: Record<Band, number>; categories: Count[]; regions: Count[];
  loading_trend: { month: string; average_pct: number }[];
  maintenance_trend: { month: string; count: number }[]; model: ModelReport;
};
export type Settings = {
  title: string; data_label: string; asset_count: number; model_version: string;
  regions: string[]; limitations: string[]; authentication: string;
};

export const exports = {
  transformers: 'Transformer inventory', loading: 'Loading history',
  maintenance: 'Maintenance history', predictions: 'Risk predictions', plans: 'Maintenance plans',
} as const;
export type ExportName = keyof typeof exports;
export const exportUrl = (name: ExportName) => '/api/export/' + name;

export function query(path: string, params: Record<string, string | number>) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== '') search.set(key, String(value));
  });
  return path + '?' + search;
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, options);
  } catch (error) {
    if (options.signal?.aborted) throw error;
    throw new Error('Could not reach GridGuard. Check that the API server is running.');
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    if (typeof body.detail === 'string') throw new Error(body.detail);
    if (Array.isArray(body.detail)) {
      throw new Error(body.detail.map((issue: { loc: string[]; msg: string }) =>
        issue.loc.at(-1) + ': ' + issue.msg).join('. '));
    }
    throw new Error('Request failed (' + response.status + ').');
  }
  return response.json();
}
