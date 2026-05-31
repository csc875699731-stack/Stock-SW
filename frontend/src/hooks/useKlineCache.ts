/**
 * K 线前端缓存 Hook — 基于 Map 的会话级缓存。
 * 同一只股票今天只需请求一次，后续悬浮直接读缓存。
 */
"use client";

import { useRef, useCallback } from "react";
import type { KlineData } from "@/lib/api";
import { fetchKline } from "@/lib/api";

interface CacheEntry {
  data: KlineData;
  timestamp: number;
}

export function useKlineCache() {
  const cache = useRef<Map<string, CacheEntry>>(new Map());

  const getKline = useCallback(async (symbol: string): Promise<KlineData | null> => {
    if (!symbol) return null;

    // 命中缓存（同一天内有效）
    const entry = cache.current.get(symbol);
    if (entry) {
      const age = Date.now() - entry.timestamp;
      const fiveMinutes = 5 * 60 * 1000;
      if (age < fiveMinutes) {
        return entry.data;
      }
      // 超过 5 分钟，后台刷新
    }

    // 拉取新数据
    try {
      const data = await fetchKline(symbol);
      if (data && data.klines?.length > 0) {
        cache.current.set(symbol, { data, timestamp: Date.now() });
      }
      return data;
    } catch {
      // 如果有过期缓存，降级返回
      return entry?.data ?? null;
    }
  }, []);

  return { getKline };
}
