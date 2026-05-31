import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // API 代理 → FastAPI 后端（localhost:8000）
  async rewrites() {
    return [
      {
        source: "/api/proxy/:path*",
        destination: "http://localhost:8000/:path*",
      },
    ];
  },
};

export default nextConfig;
