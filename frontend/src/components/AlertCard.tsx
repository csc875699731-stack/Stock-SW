/**
 * 告警卡片 — 左对齐 + 灰度层级 + 浅绿标签 + 分割线。
 */
"use client";

import type { JudgedAlert } from "@/lib/api";
import { ExternalLink } from "lucide-react";
import KlinePopover from "./KlinePopover";

interface Props {
  alert: JudgedAlert;
}

export default function AlertCard({ alert }: Props) {
  const { judgment, is_fallback } = alert;
  const score = judgment.score ?? 0;
  const sentiment = judgment.sentiment ?? "中性";

  const scoreBg =
    score >= 7
      ? "bg-gradient-to-br from-red-500 to-rose-600 text-white shadow-red-200"
      : score >= 4
      ? "bg-gradient-to-br from-amber-400 to-orange-500 text-white shadow-amber-200"
      : "bg-slate-200 text-slate-500";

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
      className={`px-4 py-3 border-b border-slate-100 last:border-b-0 transition-colors hover:bg-slate-50/40
                  ${score >= 7 ? "bg-red-50/20" : ""}`}
    >
      {/* === 行 1: LLM 评分 + 情绪 Badge === */}
      <div className="flex items-center gap-2 mb-2 text-left">
        <span
          className={`inline-flex items-center justify-center w-7 h-7 rounded-full
                      text-[11px] font-extrabold shadow-sm shrink-0 ${scoreBg}`}
          title={`LLM 评分 ${score}/10`}
        >
          {is_fallback ? "?" : score}
        </span>

        <span
          className={`inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-[3px]
                      border font-semibold leading-none shrink-0 ${sentimentBadge}`}
        >
          <span className={`inline-block w-1.5 h-1.5 rounded-full ${sentimentDot}`} />
          {sentiment}
        </span>

        {is_fallback && (
          <span className="text-[10px] px-1.5 py-0.5 rounded-[3px] bg-slate-200 text-slate-500 shrink-0">
            降级
          </span>
        )}
        {score >= 7 && !is_fallback && (
          <span className="text-[10px] px-1.5 py-0.5 rounded-[3px] bg-red-100 text-red-600 font-bold shrink-0">
            核心异动
          </span>
        )}
      </div>

      {/* === 行 2: AI 建议 === */}
      {judgment.advice && (
        <p className="text-xs text-amber-600 mb-1.5 font-semibold text-left">
          {judgment.advice}
        </p>
      )}

      {/* === 行 3: 标题（加粗纯黑）=== */}
      <p className="text-[13px] text-[#333] font-bold leading-relaxed mb-2 text-left">
        {alert.title}
      </p>

      {/* === 行 4: 关联板块 === */}
      {judgment.related_sectors?.length > 0 && (
        <div className="flex flex-wrap gap-1 mb-1.5 text-left">
          {judgment.related_sectors.map((s) => (
            <span key={s} className="text-[10px] px-1.5 py-0.5 rounded-[3px] bg-blue-50 text-[#999]">
              {s}
            </span>
          ))}
        </div>
      )}

      {/* === 行 5: 关联股票（浅绿微标签）=== */}
      {judgment.related_stocks?.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-2 text-left">
          {judgment.related_stocks.map((stock) => (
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
      )}

      {/* === 行 6: 时间 + 原文 === */}
      <div className="flex items-center justify-between text-left">
        <span className="text-[10px] text-[#999] font-mono">{alert.time || ""}</span>
        {alert.url ? (
          <a
            href={alert.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-0.5 text-[10px] text-[#999]
                       hover:text-blue-500 transition-colors"
          >
            <ExternalLink size={11} />
            <span className="hidden sm:inline">原文</span>
          </a>
        ) : null}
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
