"""
K 线数据获取 —— 基于 mootdx 通达信 TCP 协议（不封 IP）。
按 SKILL.md 优先级指引：行情/K 线首选 mootdx，不封 IP 可高频调用。

返回最近 N 根日 K + 本地计算 MA5/MA20 均线。
支持名称→代码智能解析（如 "贵州茅台" → "600519"）。
"""
import logging
import re
from typing import Optional

import pandas as pd
from mootdx.quotes import Quotes

logger = logging.getLogger("finance-workbench")

# 全局客户端（TCP 连接复用）
_client: Optional[Quotes] = None

# 全局名称→代码映射（首次使用时从 mootdx 加载）
_name_to_code: Optional[dict[str, str]] = None


def _get_client() -> Quotes:
    """懒加载 mootdx 客户端（TCP 7709）"""
    global _client
    if _client is None:
        _client = Quotes.factory(market="std")
    return _client


def _load_name_map() -> dict[str, str]:
    """从 mootdx 加载全部 A 股名称→代码映射（懒加载，常驻内存）"""
    global _name_to_code
    if _name_to_code is not None:
        return _name_to_code

    logger.info("[K线] 正在加载 A 股名称→代码映射...")
    try:
        client = _get_client()
        df = client.stocks()
        # 过滤掉指数（9 开头 6 位）、B 股等，只保留 A 股
        df = df[df["code"].str.match(r"^(0|3|6)\d{5}$")]
        _name_to_code = dict(zip(df["name"], df["code"]))
        logger.info(f"[K线] 名称映射加载完成: {len(_name_to_code)} 只 A 股")
    except Exception as e:
        logger.error(f"[K线] 名称映射加载失败: {e}")
        _name_to_code = {}
    return _name_to_code


def resolve_symbol(raw: str) -> str:
    """
    智能解析股票标识 → 6 位代码。

    支持格式:
      - "600519"                → "600519"
      - "贵州茅台"              → "600519" (通过 mootdx 名称映射)
      - "贵州茅台(600519)"       → "600519"
      - "SH600519" / "sh600519" → "600519"
      - "AI应用" 等非股票名     → "" (无法解析)
    """
    if not raw or not raw.strip():
        return ""

    raw = raw.strip()

    # 1) 直接 6 位数字（最常见）
    if re.match(r"^\d{6}$", raw):
        return raw

    # 2) 名称(代码) 格式
    m = re.search(r"\((\d{6})\)", raw)
    if m:
        return m[1]

    # 3) SH/SZ 前缀 + 6 位
    m = re.search(r"[Ss][HhZz](\d{6})", raw)
    if m:
        return m[1]

    # 4) 通过 mootdx 名称映射查找
    name_map = _load_name_map()
    if raw in name_map:
        return name_map[raw]

    # 5) 模糊匹配（去掉括号内容、空格等）
    cleaned = re.sub(r"[\(（].*?[\)）]", "", raw).strip()
    if cleaned != raw and cleaned in name_map:
        return name_map[cleaned]

    # 6) 前缀/后缀模糊（如 "*ST美谷" → "ST美谷" → 查不到则逐字缩小）
    if len(cleaned) >= 3:
        for name, code in name_map.items():
            if cleaned in name or name in cleaned:
                logger.debug(f"[K线] 模糊匹配: '{raw}' → '{name}' ({code})")
                return code

    logger.warning(f"[K线] 无法解析股票标识: '{raw}'")
    return ""


def get_kline(symbol: str, count: int = 60) -> dict:
    """
    获取个股最近 N 根日 K 线 + MA5/MA20 均线。

    参数:
        symbol: 股票标识，支持:
                - 6 位代码 "600519"
                - 中文名 "贵州茅台"
                - 混合格式 "贵州茅台(600519)"
        count:  返回 K 线条数，默认 60

    返回:
        {
            "symbol": "600519",
            "name": "贵州茅台",
            "klines": [{date, open, close, high, low, volume}, ...],
            "ma5":  [float|None, ...],
            "ma20": [float|None, ...],
        }
    """
    # ── 智能解析名称 → 代码 ──
    code = resolve_symbol(symbol)
    resolved_name = symbol  # 保留原始输入作为展示名

    if not code:
        logger.warning(f"[K线] 无法解析 '{symbol}'，返回空")
        return {"symbol": symbol, "name": "", "klines": [], "ma5": [], "ma20": []}

    # 如果解析出了代码，尝试获取正式名称
    name_map = _load_name_map()
    for name, c in name_map.items():
        if c == code:
            resolved_name = name
            break

    try:
        client = _get_client()
        # category=4: 日线, offset=count: 最近 count 根
        df: pd.DataFrame = client.bars(symbol=code, category=4, offset=count)
    except Exception as e:
        logger.error(f"[K线] mootdx 获取失败 {symbol}({code}): {e}")
        return {"symbol": code, "name": resolved_name, "klines": [], "ma5": [], "ma20": []}

    if df is None or df.empty:
        logger.warning(f"[K线] {code}({resolved_name}) 无数据")
        return {"symbol": code, "name": resolved_name, "klines": [], "ma5": [], "ma20": []}

    # DataFrame → dict 列表
    klines = []
    closes = []
    for _, row in df.iterrows():
        klines.append({
            "date": str(row["datetime"]),
            "open": float(row["open"]),
            "close": float(row["close"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "volume": float(row["volume"]),
        })
        closes.append(float(row["close"]))

    # 本地计算 MA5 / MA20
    ma5 = _calc_ma(closes, 5)
    ma20 = _calc_ma(closes, 20)

    logger.info(f"[K线] {code}({resolved_name}): {len(klines)} 根日K")
    return {
        "symbol": code,
        "name": resolved_name,
        "klines": klines,
        "ma5": ma5,
        "ma20": ma20,
    }


def _calc_ma(values: list[float], window: int) -> list[Optional[float]]:
    """简单移动平均，前 window-1 个位置填充 None"""
    result: list[Optional[float]] = []
    for i in range(len(values)):
        if i < window - 1:
            result.append(None)
        else:
            avg = sum(values[i - window + 1 : i + 1]) / window
            result.append(round(avg, 2))
    return result
