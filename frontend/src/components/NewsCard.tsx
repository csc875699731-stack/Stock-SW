/**
 * 单条快讯卡片 — 严格左对齐，灰度层级，微标签，分割线。
 */
"use client";

import { ExternalLink } from "lucide-react";
import type { NewsItem } from "@/lib/api";
import KlinePopover from "./KlinePopover";

interface Props {
  item: NewsItem;
}

export default function NewsCard({ item }: Props) {
  const isAlert = item.level === "alert";
  const sentiment = item.local_sentiment ?? "中性";

  const sentimentBadge =
    sentiment === "利好"
      ? "bg-red-100/60 text-red-700 border-red-200"
      : sentiment === "利空"
      ? "bg-emerald-100/60 text-emerald-700 border-emerald-200"
      : "bg-slate-100 text-slate-500 border-slate-200";

  const sentimentDot =
    sentiment === "利好" ? "bg-red-500" : sentiment === "利空" ? "bg-emerald-500" : "bg-slate-400";

  return (
    <div
      className={`px-4 py-3 border-b border-slate-100 last:border-b-0
                  transition-colors hover:bg-slate-50/40 ${
                    isAlert ? "border-l-2 border-l-amber-400" : ""
                  }`}
    >
      {/* === 行 1: 情绪 + 时间 + 板块 + 触发词 === */}
      <div className="flex items-center gap-1.5 mb-2 flex-wrap text-left">
        <span
          className={`inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-[3px]
                      border font-semibold leading-none shrink-0 ${sentimentBadge}`}
        >
          <span className={`inline-block w-1.5 h-1.5 rounded-full ${sentimentDot}`} />
          {sentiment}
        </span>

        <span className="text-[10px] text-[#999] font-mono shrink-0">
          {item.time?.slice(-8) || ""}
        </span>

        {item.matched_sectors.map((s) => (
          <span key={s} className="text-[10px] px-1.5 py-0.5 rounded-[3px] bg-blue-50 text-[#999] font-medium leading-none shrink-0">
            {s}
          </span>
        ))}
        {item.matched_triggers.map((t) => (
          <span key={t} className="text-[10px] px-1.5 py-0.5 rounded-[3px] bg-amber-50 text-amber-600 font-bold leading-none shrink-0">
            {t}
          </span>
        ))}
      </div>

      {/* === 行 2: 标题（加粗纯黑）=== */}
      <p className="text-[13px] text-[#333] font-bold leading-relaxed line-clamp-2 text-left">
        {item.title}
      </p>

      {/* === 行 3: 摘要（常规体）=== */}
      {item.summary && item.summary !== item.title && (
        <p className="text-xs text-slate-500 mt-1 line-clamp-1 text-left font-normal">
          {item.summary}
        </p>
      )}

      {/* === 行 4: 操作栏（原文链接 + 关联个股）=== */}
      <div className="flex items-center gap-2 mt-2 flex-wrap text-left">
        {item.url ? (
          <a
            href={item.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-0.5 text-[10px] text-[#999]
                       hover:text-blue-500 transition-colors shrink-0"
            title="查看原文"
          >
            <ExternalLink size={11} />
            <span className="hidden sm:inline">原文</span>
          </a>
        ) : null}

        {item.related_stocks?.length > 0 &&
          item.related_stocks.map((stock) => (
            <KlinePopover key={stock} symbol={extractCode(stock)} name={stock}>
              <span
                className="inline-block text-[10px] px-2.5 py-1 rounded-[3px]
                           bg-emerald-50 text-emerald-700 border border-emerald-200
                           font-medium cursor-pointer
                           hover:bg-emerald-100 transition-colors"
              >
                {stock}
              </span>
            </KlinePopover>
          ))}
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
