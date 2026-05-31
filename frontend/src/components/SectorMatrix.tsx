/**
 * 中部矩阵区 — 2x2 固定主线监控（明亮毛玻璃风格）。
 */
"use client";

import { Maximize2, Minimize2 } from "lucide-react";
import type { NewsItem } from "@/lib/api";
import NewsCard from "./NewsCard";
import SectionCard from "./SectionCard";

interface Props {
  news: NewsItem[];
  isMaximized?: boolean;
  onToggleMaximize?: () => void;
}

const MAIN_SECTORS = [
  "AI算力与硬件",
  "半导体芯链",
  "新能源与电力防御",
  "前沿应用与航天",
];

export default function SectorMatrix({ news, isMaximized, onToggleMaximize }: Props) {
  const grouped = new Map<string, NewsItem[]>();
  for (const name of MAIN_SECTORS) grouped.set(name, []);
  for (const item of news) {
    for (const sector of item.matched_sectors) {
      const bucket = grouped.get(sector);
      if (bucket) bucket.push(item);
    }
  }

  return (
    <div className="relative h-full flex flex-col">
      {/* 最大化按钮（右下角） */}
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

      <div className="grid grid-cols-2 gap-4 flex-1 min-h-0">
        {MAIN_SECTORS.map((sector) => {
          const items = grouped.get(sector) || [];
          return (
            <SectionCard
              key={sector}
              className={
                isMaximized
                  ? "flex flex-col min-h-0 overflow-hidden"
                  : "flex flex-col min-h-[220px] max-h-[340px] overflow-hidden"
              }
            >
              {/* 标题栏 */}
              <div className="flex items-center justify-between px-4 py-2.5 border-b border-slate-100 shrink-0">
                <h3 className="text-xl font-bold text-slate-500 uppercase tracking-wider">
                  {sector}
                </h3>
                <span className="text-[10px] text-slate-300 font-medium">{items.length} 条</span>
              </div>

              {/* 新闻列表 */}
              <div className="flex-1 overflow-y-auto scrollbar-thin">
                {items.length > 0 ? (
                  items.map((item, i) => <NewsCard key={`${item.title}-${i}`} item={item} />)
                ) : (
                  <div className="flex items-center justify-center h-full text-xs text-slate-300 py-8">
                    暂无相关快讯
                  </div>
                )}
              </div>
            </SectionCard>
          );
        })}
      </div>
    </div>
  );
}
