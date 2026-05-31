/**
 * 悬浮 K 线 Popover — 近 30 日 K 线 + 成交量。
 * 亮色主题，防抖 300ms，Map 缓存，Hover 触发。
 */
"use client";

import { useRef, useState, useCallback, useEffect } from "react";
import { createPortal } from "react-dom";
import ReactECharts from "echarts-for-react";
import type { EChartsOption } from "echarts";
import { useKlineCache } from "@/hooks/useKlineCache";

// ── Types ──────────────────────────────────────────────

interface RawKline {
  date: string; open: number; close: number; high: number; low: number; volume: number;
}

// ── Props ──────────────────────────────────────────────

interface Props {
  symbol: string;
  name: string;
  children: React.ReactNode;
}

type LoadState = "idle" | "loading" | "data" | "empty" | "error";

// ── Component ──────────────────────────────────────────

export default function KlinePopover({ symbol, name, children }: Props) {
  const { getKline } = useKlineCache();
  const [klineData, setKlineData] = useState<RawKline[] | null>(null);
  const [loadState, setLoadState] = useState<LoadState>("idle");
  const [visible, setVisible] = useState(false);
  const [pos, setPos] = useState({ x: 0, y: 0 });
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      if (timer.current) clearTimeout(timer.current);
    };
  }, []);

  // ── 鼠标进入 ──────────────────────────────────────

  const onEnter = useCallback(
    (e: React.MouseEvent) => {
      if (timer.current) clearTimeout(timer.current);
      if (!symbol) return;

      setPos({ x: e.clientX, y: e.clientY });
      setLoadState("loading");
      setVisible(true);

      timer.current = setTimeout(async () => {
        try {
          const data = await getKline(symbol);
          if (!mounted.current) return;
          if (data?.klines?.length) {
            const recent = data.klines.slice(-30);
            setKlineData(recent);
            setLoadState("data");
          } else {
            setLoadState("empty");
          }
        } catch {
          if (mounted.current) setLoadState("error");
        }
      }, 300);
    },
    [symbol, getKline]
  );

  // ── 鼠标离开 ──────────────────────────────────────

  const onLeave = useCallback(() => {
    if (timer.current) clearTimeout(timer.current);
    setVisible(false);
    setKlineData(null);
    setLoadState("idle");
  }, []);

  // ── ECharts Option ─────────────────────────────────

  const option: EChartsOption | null =
    loadState === "data" && klineData
      ? buildOption(klineData)
      : null;

  // ── Render ─────────────────────────────────────────

  return (
    <span onMouseEnter={onEnter} onMouseLeave={onLeave} className="inline-block">
      {children}

      {visible &&
        typeof document !== "undefined" &&
        createPortal(
          <div
            className="fixed z-[9999] rounded-2xl border border-slate-200/60 bg-white/95
                       backdrop-blur-xl shadow-[0_12px_40px_rgba(0,0,0,0.12)] p-4"
            style={{
              left: Math.min(pos.x, window.innerWidth - 500),
              top: Math.min(pos.y + 10, window.innerHeight - 440),
              width: 480,
            }}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-semibold text-slate-700">
                {name} ({symbol})
              </span>
              {loadState === "data" && (
                <span className="text-[10px] text-slate-300">近 30 日</span>
              )}
            </div>

            {loadState === "loading" && (
              <div className="flex items-center justify-center h-[240px] text-xs text-slate-400">
                <span className="inline-block w-3 h-3 mr-2 border-2 border-slate-200 border-t-blue-400 rounded-full animate-spin" />
                加载中...
              </div>
            )}

            {(loadState === "empty" || loadState === "error") && (
              <div className="flex flex-col items-center justify-center h-[180px] text-xs text-slate-400 gap-2">
                <svg className="w-8 h-8 text-slate-200" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
                  <path strokeLinecap="round" strokeLinejoin="round"
                    d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
                </svg>
                <span>行情暂无</span>
              </div>
            )}

            {loadState === "data" && option && (
              <ReactECharts
                option={option}
                style={{ width: "100%", height: 300 }}
                opts={{ renderer: "canvas" }}
                notMerge
              />
            )}
          </div>,
          document.body
        )}
    </span>
  );
}

// ── ECharts Option Builder ────────────────────────────

function buildOption(klines: RawKline[]): EChartsOption {
  const dates = klines.map((k) => k.date.slice(5));
  const ohlc = klines.map((k) => [k.open, k.close, k.low, k.high]);

  // 单系列成交量，每个数据点携带独立颜色（涨红/跌绿，对齐K线）
  const volData = klines.map((k) => ({
    value: k.volume,
    itemStyle: {
      color: k.close >= k.open ? "#ef4444" : "#22c55e",
    },
  }));

  return {
    backgroundColor: "transparent",
    grid: [
      { left: 55, right: 10, top: 20, height: "60%" },
      { left: 55, right: 10, top: "82%", height: "16%" },
    ],
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "cross" },
      backgroundColor: "#fff",
      borderColor: "#e2e8f0",
      textStyle: { color: "#334155", fontSize: 11 },
    },
    xAxis: [
      {
        type: "category", data: dates, gridIndex: 0,
        axisLine: { lineStyle: { color: "#e2e8f0" } },
        axisLabel: { color: "#94a3b8", fontSize: 10 },
      },
      {
        type: "category", data: dates, gridIndex: 1,
        axisLine: { lineStyle: { color: "#e2e8f0" } },
        axisLabel: { show: false }, axisTick: { show: false },
      },
    ],
    yAxis: [
      {
        type: "value", scale: true, gridIndex: 0,
        axisLine: { lineStyle: { color: "#e2e8f0" } },
        axisLabel: { color: "#94a3b8", fontSize: 10 },
        splitLine: { lineStyle: { color: "#f1f5f9" } },
      },
      {
        type: "value", gridIndex: 1,
        axisLine: { show: false }, axisLabel: { show: false },
        axisTick: { show: false }, splitLine: { show: false },
      },
    ],
    series: [
      {
        name: "K线",
        type: "candlestick",
        data: ohlc,
        xAxisIndex: 0,
        yAxisIndex: 0,
        itemStyle: {
          color: "#ef4444",
          color0: "#22c55e",
          borderColor: "#ef4444",
          borderColor0: "#22c55e",
        },
      },
      {
        name: "成交量",
        type: "bar",
        data: volData,
        xAxisIndex: 1,
        yAxisIndex: 1,
        barCategoryGap: "20%",
      },
    ],
  };
}
