import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "股票新闻工作台 — AI 驱动金融投研",
  description: "30s 心跳抓取 + 本地漏斗 + LLM 深度研判，自动提纯高价值交易情报",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN" className="h-full antialiased">
      <body className="h-full">{children}</body>
    </html>
  );
}
