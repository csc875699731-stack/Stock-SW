/**
 * 前端 API 客户端 — 对接 FastAPI 后端四个端点。
 * 前端通过 Next.js rewrite 代理到 localhost:8000，避免 CORS 问题。
 */

const BASE = "/api/proxy"; // Next.js rewrites → localhost:8000

// ── 类型定义（对应 Pydantic 模型）──────────────────────────

export interface KlinePoint {
  date: string;
  open: number;
  close: number;
  high: number;
  low: number;
  volume: number;
}

export interface KlineData {
  symbol: string;
  name: string;
  klines: KlinePoint[];
  ma5: (number | null)[];
  ma20: (number | null)[];
}

export interface NewsItem {
  title: string;
  summary: string;
  time: string;
  url: string;
  level: "info" | "alert";
  local_sentiment: "利好" | "利空" | "中性";
  matched_sectors: string[];
  matched_triggers: string[];
  related_stocks: string[];
  is_blacklisted: boolean;
}

export interface LLMJudgment {
  sentiment: string;
  score: number;
  advice: string;
  related_sectors: string[];
  related_stocks: string[];
}

export interface JudgedAlert {
  title: string;
  summary: string;
  time: string;
  url: string;
  matched_triggers: string[];
  judgment: LLMJudgment;
  is_fallback: boolean;
}

export interface SignalStock {
  code: string;
  name: string;
  change_pct: number;
  reason: string;
}

export interface SectorSignal {
  sector: string;
  stocks: SignalStock[];
  rank: number;
}

export interface HeadlineItem {
  title: string;
  url: string;
  local_sentiment: "利好" | "利空" | "中性";
  related_stocks: string[];
}

/** 板块热度统计 — 对应 /api/stats/sectors 返回的单条 */
export interface SectorStat {
  sector: string;
  news_count: number;
  alert_count: number;
  avg_score: number;
  heat: number;
  top_headlines: HeadlineItem[];
  related_stocks: string[];
}

export interface NewsResponse {
  info_news: NewsItem[];
  total: number;
  updated_at: string;
}

export interface AlertResponse {
  alerts: JudgedAlert[];
  total: number;
  updated_at: string;
}

export interface SignalResponse {
  top_sectors: SectorSignal[];
  updated_at: string;
}

export interface SectorStatsResponse {
  sectors: SectorStat[];
  updated_at: string;
}

// ── API 调用函数 ──────────────────────────────────────────

async function fetchJSON<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new Error(`${path} → ${res.status}`);
  return res.json();
}

export function fetchNews(sector = ""): Promise<NewsResponse> {
  const params = sector ? `?sector=${encodeURIComponent(sector)}` : "";
  return fetchJSON<NewsResponse>(`/api/news${params}`);
}

export function fetchAlerts(limit = 20): Promise<AlertResponse> {
  return fetchJSON<AlertResponse>(`/api/alerts?limit=${limit}`);
}

export function fetchSignals(): Promise<SignalResponse> {
  return fetchJSON<SignalResponse>("/api/signals");
}

export function fetchSectorStats(): Promise<SectorStatsResponse> {
  return fetchJSON<SectorStatsResponse>("/api/stats/sectors");
}

export function fetchKline(symbol: string): Promise<KlineData> {
  return fetchJSON<KlineData>(`/api/kline?symbol=${encodeURIComponent(symbol)}`);
}
