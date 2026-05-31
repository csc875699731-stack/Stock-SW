/**
 * 主仪表盘 — 明亮轻拟态毛玻璃风格。
 *
 * Section 最大化:
 *   - Header / AlertPanel / 全部快讯 固定不动
 *   - Top3 或 四大板块 各自可独立最大化到所在区域
 */
"use client";

import { useState, useEffect, useCallback } from "react";
import { usePolling } from "@/hooks/usePolling";
import TopSignals from "./TopSignals";
import SectorMatrix from "./SectorMatrix";
import AllNewsFeed from "./AllNewsFeed";
import AlertPanel from "./AlertPanel";
import FullscreenToggle from "./FullscreenToggle";

type MaximizedSection = "top3" | "matrix" | null;

export default function Dashboard() {
  const { news, alerts, sectorStats, loading, error, lastUpdated } = usePolling();
  const [isFull, setIsFull] = useState(false);
  const [maximized, setMaximized] = useState<MaximizedSection>(null);

  useEffect(() => {
    const handler = () => setIsFull(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange", handler);
    return () => document.removeEventListener("fullscreenchange", handler);
  }, []);

  const toggleMaximize = useCallback((section: MaximizedSection) => {
    setMaximized((prev) => (prev === section ? null : section));
  }, []);

  const sidePx = isFull ? "px-4" : "px-[10%]";
  const showTop3 = maximized === null || maximized === "top3";
  const showMatrix = maximized === null || maximized === "matrix";

  return (
    <div className="min-h-screen flex flex-col">
      {/* ═══ Header ═══ */}
      <header
        className={`flex items-center justify-between py-4 bg-white/60 backdrop-blur-xl border-b border-slate-200/60 shrink-0 ${sidePx}`}
      >
        <div className="flex items-center gap-4">
          <h1 className="text-3xl font-extrabold text-slate-800 tracking-tight">
            股票新闻工作台
          </h1>
          <span className="text-sm text-slate-400 font-medium hidden sm:inline">
            AI 驱动金融投研
          </span>
        </div>

        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2">
            {error ? (
              <span className="text-xs text-red-500">{error}</span>
            ) : (
              <>
                <span className={`inline-flex h-2 w-2 rounded-full ${loading ? "bg-amber-400 animate-pulse" : "bg-emerald-500"}`} />
                <span className="text-xs text-slate-400">
                  {lastUpdated ? `更新 ${lastUpdated.slice(-8)}` : "连接中..."}
                </span>
              </>
            )}
          </div>
          <FullscreenToggle />
        </div>
      </header>

      {/* ═══ 主体 ═══ */}
      <div className={`flex-1 flex py-4 gap-4 overflow-hidden ${sidePx}`}>
        {/* ── 左侧 ── */}
        <div className="flex-1 flex flex-col gap-4 overflow-hidden">
          {/* Top3 */}
          {showTop3 && (
            <div className={maximized === "top3" ? "flex-1 min-h-0" : "shrink-0"}>
              <TopSignals
                sectorStats={sectorStats}
                isMaximized={maximized === "top3"}
                onToggleMaximize={() => toggleMaximize("top3")}
              />
            </div>
          )}

          {/* 四大板块 */}
          {showMatrix && (
            <div className={maximized === "matrix" ? "flex-1 min-h-0" : "shrink-0"}>
              <SectorMatrix
                news={news}
                isMaximized={maximized === "matrix"}
                onToggleMaximize={() => toggleMaximize("matrix")}
              />
            </div>
          )}

          {/* 全部快讯 — 永远固定 */}
          {(maximized === null) && (
            <AllNewsFeed news={news} />
          )}
        </div>

        {/* ── 右侧警报 ── */}
        <div className="w-[340px] shrink-0">
          <AlertPanel alerts={alerts} />
        </div>
      </div>
    </div>
  );
}
