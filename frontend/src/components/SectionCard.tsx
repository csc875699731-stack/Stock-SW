/**
 * 统一毛玻璃卡片外壳 — 全站 Section 的公共容器。
 *
 * 视觉语言：明亮轻拟态 (Glassmorphism)
 *   - 纯白/极浅透明白底 + backdrop-blur
 *   - 大圆角 2xl
 *   - 极柔弥散阴影
 *   - 微妙的白色边框模拟玻璃边缘
 */
import { type ReactNode } from "react";

interface Props {
  children: ReactNode;
  className?: string;
}

export default function SectionCard({ children, className = "" }: Props) {
  return (
    <div
      className={`bg-white/80 backdrop-blur-xl rounded-2xl
                  border border-white/60
                  shadow-[0_8px_30px_rgba(0,0,0,0.06)]
                  ${className}`}
    >
      {children}
    </div>
  );
}
