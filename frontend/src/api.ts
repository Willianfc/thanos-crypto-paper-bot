const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`);
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}

async function put<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}

async function post<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`, { method: "POST" });
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}

export interface Overview {
  bot_status: string;
  trading_mode: string;
  balance: string;
  equity: string;
  realized_pnl: string;
  unrealized_pnl: string;
  net_result: string;
  drawdown: string;
  margin_used: string;
  free_margin: string;
  exposure: string;
  open_entries: number;
  long_entries: number;
  short_entries: number;
  pending_orders: number;
  assets: string[];
  last_market_update: string | null;
}

export interface Entry {
  id: number;
  symbol: string;
  direction: string;
  qty_original: number;
  qty_remaining: number;
  entry_price: string;
  stop_loss: string | null;
  take_profit: string | null;
  status: string;
  opened_at: string;
  closed_at: string | null;
  close_price: string | null;
  close_reason: string | null;
  realized_pnl: string;
  margin_allocated: string;
  basket_id: number;
}

export interface Order {
  id: number;
  symbol: string;
  side: string;
  kind: string;
  status: string;
  trigger_price: string | null;
  size_contracts: number;
  fill_price: string | null;
  created_at: string;
  filled_at: string | null;
  reject_reason: string | null;
}

export interface Operations {
  pending_orders: Order[];
  open_entries: Entry[];
  history: Entry[];
}

export interface ScannerRow {
  symbol: string;
  ts: string;
  score: string;
  eligible: boolean;
  reasons: string[];
  metrics: Record<string, unknown>;
}

export interface EquityPoint {
  ts: string;
  balance: string;
  equity: string;
  margin_used: string;
  drawdown: string;
}

export interface AssetStats {
  symbol: string;
  trades: number;
  wins: number;
  losses: number;
  realized_pnl: string;
  costs: string;
  max_drawdown: string;
  max_margin: string;
  max_loss_streak: number;
  total_duration_s: number;
}

export interface Logs {
  logs: { id: number; ts: string; level: string; source: string; message: string; context: object }[];
  risk_events: { ts: string; kind: string; details: object }[];
}

export const api = {
  overview: () => get<Overview>("/api/overview"),
  operations: () => get<Operations>("/api/operations"),
  scanner: () => get<ScannerRow[]>("/api/scanner"),
  equity: () => get<EquityPoint[]>("/api/equity/history"),
  performance: () => get<AssetStats[]>("/api/performance"),
  config: () => get<{ version: number; params: Record<string, unknown> }>("/api/config"),
  saveConfig: (params: Record<string, unknown>, note?: string) =>
    put<{ version: number }>("/api/config", { params, note }),
  logs: () => get<Logs>("/api/logs"),
  control: (action: "start" | "pause" | "stop") =>
    post<{ status: string }>(`/api/control/${action}`),
};
