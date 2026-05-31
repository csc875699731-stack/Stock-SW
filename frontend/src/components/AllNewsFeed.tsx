/**
 * 底部兜底区 — 全部快讯流（明亮毛玻璃风格）。
 */
"use client";

import type { NewsItem } from "@/lib/api";
import NewsCard from "./NewsCard";
import SectionCard from "./SectionCard";

interface Props {
  news: NewsItem[];
}

export default function AllNewsFeed({ news }: Props) {
  return (
    <SectionCard className="flex flex-col flex-1 min-h-[300px] overflow-hidden">
      {/* 标题栏 */}
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-slate-100 shrink-0">
        <h3 className="text-xl font-bold text-slate-500 uppercase tracking-wider">
          全部快讯
        </h3>
        <span className="text-[10px] text-slate-300 font-medium">
          {news.length} 条 · 30s 刷新
        </span>
      </div>

      {/* 可滚动列表 */}
      <div className="flex-1 overflow-y-auto scrollbar-thin">
        {news.length > 0 ? (
          news.map((item, i) => <NewsCard key={`${item.title}-${i}`} item={item} />)
        ) : (
          <div className="flex items-center justify-center h-32 text-xs text-slate-300">
            等待数据...
          </div>
        )}
      </div>
    </SectionCard>
  );
}
