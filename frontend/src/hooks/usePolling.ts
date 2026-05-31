/**
 * 30 秒轮询 Hook — 每 30s 静默拉取四路数据，不触发全局闪烁。
 */
"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import type { NewsItem, JudgedAlert, SectorStat } from "@/lib/api";
import { fetchNews, fetchAlerts, fetchSectorStats } from "@/lib/api";

interface PollingState {
  news: NewsItem[];
  newsTotal: number;
  alerts: JudgedAlert[];
  alertsTotal: number;
  sectorStats: SectorStat[];
  loading: boolean;
  error: string | null;
  lastUpdated: string;
}

const INTERVAL = 30_000; // 30 秒

export function usePolling() {
  const [state, setState] = useState<PollingState>({
    news: [],
    newsTotal: 0,
    alerts: [],
    alertsTotal: 0,
    sectorStats: [],
    loading: true,
    error: null,
    lastUpdated: "",
  });

  const mountedRef = useRef(true);

  const tick = useCallback(async () => {
    try {
      const [newsRes, alertsRes, statsRes] = await Promise.all([
        fetchNews(),
        fetchAlerts(),
        fetchSectorStats(),
      ]);

      if (!mountedRef.current) return;

      setState({
        news: newsRes.info_news,
        newsTotal: newsRes.total,
        alerts: alertsRes.alerts,
        alertsTotal: alertsRes.total,
        sectorStats: statsRes.sectors,
        loading: false,
        error: null,
        lastUpdated: statsRes.updated_at || newsRes.updated_at || "",
      });
    } catch (err) {
      if (!mountedRef.current) return;
      setState((prev) => ({
        ...prev,
        loading: false,
        error: err instanceof Error ? err.message : "获取数据失败",
      }));
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    tick();
    const timer = setInterval(tick, INTERVAL);
    return () => {
      mountedRef.current = false;
      clearInterval(timer);
    };
  }, [tick]);

  return state;
}
