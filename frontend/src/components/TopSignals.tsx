/**
 * Top 实时风口 — 顶部横向三卡片（明亮毛玻璃风格）。
 */
"use client";

import { ExternalLink, Maximize2, Minimize2 } from "lucide-react";
import type { SectorStat } from "@/lib/api";
import KlinePopover from "./KlinePopover";
import SectionCard from "./SectionCard";

interface Props {
  sectorStats: SectorStat[];
  isMaximized?: boolean;
  onToggleMaximize?: () => void;
}

export default function TopSignals({ sectorStats, isMaximized, onToggleMaximize }: Props) {
  const top3 = sectorStats.slice(0, 3);

  const cardClass = isMaximized
    ? "flex flex-col min-h-0 overflow-hidden"
    : "flex flex-col min-h-[220px] max-h-[360px] overflow-hidden";

  return (
    <div className="relative h-full flex flex-col">
      {/* 最大化按钮（右下角，与 SectorMatrix 一致） */}
      {onToggleMaximize && (
        <button
          onClick={onToggleMaximize}
          className="absolute bottom-3 right-3 z-10 p-1.5 rounded-lg
                     bg-white/80 border border-slate-200 text-slate-400
                     hover:text-slate-600 hover:border-slate-300 hover:bg-white
                     transition-colors shadow-sm"
          title={isMaximized ? "还原" : "最大化"}
        >
          {isMaximized ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
        </button>
      )}

      <div className="grid grid-cols-3 gap-4 flex-1 min-h-0">
        {[0, 1, 2].map((i) => {
          const stat = top3[i];

          return (
            <SectionCard key={i} className={cardClass}>
              {stat ? (
                <>
                  {/* ═══ 标题栏 ═══ */}
                  <div className="flex items-center gap-2.5 px-4 py-3 border-b border-slate-100 shrink-0">
                    <span className="inline-flex items-center justify-center w-6 h-6 rounded-lg
                                   bg-gradient-to-br from-amber-400 to-orange-500
                                   text-white text-[11px] font-extrabold shadow-sm">
                      {i + 1}
                    </span>
                    <h3 className="text-xl font-bold text-slate-700 tracking-wide truncate">
                      {stat.sector}
                    </h3>
                    <span className="ml-auto text-sm font-extrabold text-orange-500 shrink-0 tabular-nums">
                      {stat.heat}°
                    </span>
                  </div>

                  {/* ═══ 热度条 ═══ */}
                  <div className="px-4 pt-2 pb-1 shrink-0">
                    <div className="h-1.5 w-full rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-yellow-400 via-orange-400 to-red-500
                                   transition-all duration-700"
                        style={{ width: `${Math.max(4, stat.heat)}%` }}
                      />
                    </div>
                  </div>

                  {/* ═══ 统计 ═══ */}
                  <div className="flex items-center gap-3 px-4 py-1 shrink-0 text-[11px] text-[#999]">
                    <span>快讯 <span className="text-slate-500 font-semibold">{stat.news_count}</span></span>
                    <span>告警 <span className={stat.alert_count > 0 ? "text-orange-500 font-semibold" : "text-slate-400"}>
                      {stat.alert_count}
                    </span></span>
                    {stat.avg_score > 0 && (
                      <span>LLM均分 <span className="text-blue-500 font-semibold">{stat.avg_score.toFixed(1)}</span></span>
                    )}
                  </div>

                  {/* ═══ 快讯摘要 ═══ */}
                  <div className="flex-1 overflow-y-auto scrollbar-thin">
                    {stat.top_headlines.length > 0 ? (
                      stat.top_headlines.map((h, j) => {
                        const s = h.local_sentiment ?? "中性";
                        const sBadge =
                          s === "利好"
                            ? "bg-red-100/60 text-red-700 border-red-200"
                            : s === "利空"
                            ? "bg-emerald-100/60 text-emerald-700 border-emerald-200"
                            : "bg-slate-100 text-slate-500 border-slate-200";
                        const sDot =
                          s === "利好" ? "bg-red-500" : s === "利空" ? "bg-emerald-500" : "bg-slate-400";

                        return (
                          <div key={j} className="px-4 py-2 border-b border-slate-50 last:border-b-0">
                            {/* 情绪 Badge + 原文链接 */}
                            <div className="flex items-center gap-1.5 mb-1 text-left">
                              <span
                                className={`inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-[3px]
                                            border font-semibold leading-none shrink-0 ${sBadge}`}
                              >
                                <span className={`inline-block w-1.5 h-1.5 rounded-full ${sDot}`} />
                                {s}
                              </span>
                              {h.url && (
                                <a
                                  href={h.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="inline-flex items-center gap-0.5 text-[10px] text-[#999]
                                             hover:text-blue-500 transition-colors"
                                >
                                  <ExternalLink size={10} />
                                  <span>原文</span>
                                </a>
                              )}
                            </div>

                            {/* 标题 */}
                            <a
                              href={h.url || "#"}
                              target="_blank"
                              rel="noopener noreferrer"
                              className={`inline text-[12px] leading-relaxed text-[#333] font-bold
                                         hover:text-slate-900 transition-colors ${!h.url ? "pointer-events-none" : ""}`}
                            >
                              <span className="line-clamp-2">{h.title}</span>
                            </a>

                            {/* 关联个股 */}
                            {h.related_stocks.length > 0 && (
                              <div className="flex flex-wrap gap-1.5 mt-2 text-left">
                                {h.related_stocks.map((stock) => (
                                  <KlinePopover key={stock} symbol={extractCode(stock)} name={stock}>
                                    <span className="inline-block text-[10px] px-2.5 py-1 rounded-[3px]
                                                   bg-emerald-50 text-emerald-700 border border-emerald-200
                                                   font-medium cursor-pointer
                                                   hover:bg-emerald-100 transition-colors">
                                      {stock}
                                    </span>
                                  </KlinePopover>
                                ))}
                              </div>
                            )}
                          </div>
                        );
                      })
                    ) : (
                      <div className="flex items-center justify-center h-full text-xs text-slate-300 py-4">
                        暂无快讯摘要
                      </div>
                    )}
                  </div>
                </>
              ) : (
                <div className="flex items-center justify-center flex-1 text-xs text-slate-300">
                  {i === 0 ? "等待数据..." : ""}
                </div>
              )}
            </SectionCard>
          );
        })}
      </div>
    </div>
  );
}

function extractCode(name: string): string {
  const m = name.match(/\((\d{6})\)/);
  if (m) return m[1];
  const digits = name.match(/\d{6}/);
  return digits ? digits[0] : name;
}
