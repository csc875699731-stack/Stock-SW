/**
 * 右侧纵向告警栏 — 明亮毛玻璃风格。
 */
"use client";

import type { JudgedAlert } from "@/lib/api";
import AlertCard from "./AlertCard";
import SectionCard from "./SectionCard";

interface Props {
  alerts: JudgedAlert[];
}

export default function AlertPanel({ alerts }: Props) {
  const highPriority = alerts.filter((a) => (a.judgment?.score ?? 0) >= 7);
  const fallbacks = alerts.filter((a) => a.is_fallback && (a.judgment?.score ?? 0) < 7);
  const display = [...highPriority, ...fallbacks].slice(0, 20);

  return (
    <SectionCard className="flex flex-col h-full overflow-hidden sticky top-4">
      {/* 标题栏 */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100 shrink-0">
        <div className="flex items-center gap-2">
          <span className="relative flex h-2.5 w-2.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-red-500" />
          </span>
          <h3 className="text-xl font-bold text-red-500 uppercase tracking-wider">
            重要情报监控
          </h3>
        </div>
        <span className="text-[10px] text-slate-300 font-medium">
          {display.length} 条
        </span>
      </div>

      {/* 告警列表 */}
      <div className="flex-1 overflow-y-auto scrollbar-thin">
        {display.length > 0 ? (
          display.map((alert, i) => (
            <AlertCard key={`${alert.title}-${alert.time}-${i}`} alert={alert} />
          ))
        ) : (
          <div className="flex flex-col items-center justify-center h-full text-center px-4 py-8">
            <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center mb-2">
              <svg className="w-5 h-5 text-slate-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                  d="M9 12.75L11.25 15 15 9.75m-3-7.036A11.959 11.959 0 013.598 6 11.99 11.99 0 003 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285z" />
              </svg>
            </div>
            <p className="text-xs text-slate-400">暂无高价值告警</p>
          </div>
        )}
      </div>
    </SectionCard>
  );
}
