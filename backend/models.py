"""
Pydantic 数据模型 —— 定义漏斗各阶段的数据结构。
从原始快讯到 LLM 研判输出，全程类型安全。
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ── 原始快讯（抓取层产出）─────────────────────────────────

class RawNewsItem(BaseModel):
    """东财全球资讯单条快讯"""
    title: str
    summary: str = ""
    time: str = ""                          # 原始时间字符串 "2026-05-31 14:30:00"
    url: str = ""                           # 原文链接 https://finance.eastmoney.com/a/{code}.html


# ── 第一级清洗产出 ───────────────────────────────────────

class CleanedNewsItem(BaseModel):
    """经过本地漏斗清洗后的快讯"""
    title: str
    summary: str
    time: str
    url: str = ""                           # 原文链接
    level: str = "info"                     # "info" | "alert"
    local_sentiment: str = "中性"           # 本地规则引擎情绪: "利好" | "利空" | "中性"
    matched_sectors: list[str] = Field(default_factory=list)
    matched_triggers: list[str] = Field(default_factory=list)
    related_stocks: list[str] = Field(default_factory=list)  # LLM 研判回落关联个股
    is_blacklisted: bool = False


# ── LLM 研判产出 ─────────────────────────────────────────

class LLMJudgment(BaseModel):
    """DeepSeek-V4-Flash 强制 JSON 输出结构（与 PRD §3.2 SysPrompt 一致）"""
    sentiment: str = "中性"                 # "利好" | "利空" | "中性"
    score: int = 0                          # 1-10，≥7 为核心异动
    advice: str = ""                        # 20 字内实战建议
    related_sectors: list[str] = Field(default_factory=list)
    related_stocks: list[str] = Field(default_factory=list)


class JudgedAlert(BaseModel):
    """LLM 研判后的完整告警（快讯 + 研判结果）"""
    title: str
    summary: str
    time: str
    url: str = ""                           # 原文链接
    matched_triggers: list[str] = Field(default_factory=list)
    judgment: LLMJudgment = Field(default_factory=LLMJudgment)
    is_fallback: bool = False               # True 表示 LLM 超时降级


# ── 热点信号（同花顺热点）─────────────────────────────────

class SignalItem(BaseModel):
    """同花顺当日强势股归因"""
    code: str = ""
    name: str = ""
    change_pct: float = 0.0
    reason: str = ""                        # 题材归因


class SectorSignal(BaseModel):
    """Top N 板块风口"""
    sector: str
    stocks: list[SignalItem] = Field(default_factory=list)
    rank: int = 0


# ── 板块热度统计（新 /api/stats/sectors）────────────────────

class SectorStat(BaseModel):
    """单个主线板块的聚合统计（基于清洗 + LLM 研判数据）"""
    sector: str                               # 板块名
    news_count: int = 0                       # 该板块清洗后的快讯数
    alert_count: int = 0                      # 命中触发词的快讯数
    avg_score: float = 0.0                    # LLM 平均打分（仅计算有研判的）
    heat: int = 0                             # 综合热度 0-100
    top_headlines: list[dict] = Field(default_factory=list)  # [{title, url}]
    related_stocks: list[str] = Field(default_factory=list)  # 聚合该板块关联个股


class SectorStatsResponse(BaseModel):
    """GET /api/stats/sectors 返回"""
    sectors: list[SectorStat] = Field(default_factory=list)
    updated_at: str = ""


# ── K 线数据 ──────────────────────────────────────────────

class KlinePoint(BaseModel):
    """单根日 K"""
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: float


class KlineResponse(BaseModel):
    """/api/kline 返回结构"""
    symbol: str
    name: str = ""
    klines: list[KlinePoint] = Field(default_factory=list)
    ma5: list[Optional[float]] = Field(default_factory=list)   # 与 klines 等长
    ma20: list[Optional[float]] = Field(default_factory=list)


# ── API 响应包装 ──────────────────────────────────────────

class NewsResponse(BaseModel):
    """GET /api/news 返回"""
    info_news: list[CleanedNewsItem] = Field(default_factory=list)
    total: int = 0
    updated_at: str = ""


class AlertResponse(BaseModel):
    """GET /api/alerts 返回"""
    alerts: list[JudgedAlert] = Field(default_factory=list)
    total: int = 0
    updated_at: str = ""


class SignalResponse(BaseModel):
    """GET /api/signals 返回"""
    top_sectors: list[SectorSignal] = Field(default_factory=list)
    updated_at: str = ""
