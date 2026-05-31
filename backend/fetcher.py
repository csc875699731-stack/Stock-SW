"""
数据抓取层 —— 封装 a-stock-data 底层 HTTP 调用。
直接提取 SKILL.md 实测代码，零中间依赖。

数据源:
  - 东财全球资讯 (np-weblist) → 7x24 快讯，替代已下线的财联社
  - 同花顺热点 (zx.10jqka)    → 当日强势股 + 题材归因

东财接口统一走 em_get() 节流（≥1s 间隔 + 随机抖动），同花顺零鉴权直连。
"""
import json
import time
import uuid
import random
import logging
from datetime import date as _date
from typing import Optional

import requests
import pandas as pd

from config import EM_MIN_INTERVAL, NEWS_PAGE_SIZE

logger = logging.getLogger("finance-workbench")

# ── 全局常量（提取自 SKILL.md）────────────────────────────

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36"
)

# ── 东财节流机制 ─────────────────────────────────────────
EM_SESSION = requests.Session()
EM_SESSION.headers.update({"User-Agent": UA})
_em_last_call = [0.0]


def em_get(url: str, params: dict | None = None, headers: dict | None = None,
           timeout: int = 15, **kwargs):
    """
    东财统一请求入口：自动节流 + 复用 session + 默认 UA。
    所有 eastmoney.com 接口都应通过它请求，避免高频被封 IP。
    提取自 a-stock-data SKILL.md V3.2。
    """
    wait = EM_MIN_INTERVAL - (time.time() - _em_last_call[0])
    if wait > 0:
        time.sleep(wait + random.uniform(0.1, 0.5))
    try:
        return EM_SESSION.get(url, params=params, headers=headers, timeout=timeout, **kwargs)
    finally:
        _em_last_call[0] = time.time()


# ── 数据抓取函数 ──────────────────────────────────────────

def fetch_global_news(page_size: int = NEWS_PAGE_SIZE) -> list[dict]:
    """
    东方财富全球财经资讯（7x24 滚动）。
    返回: [{title, summary, time}, ...]
    提取自 SKILL.md §5.3，实测可用（2026-05）。
    """
    url = "https://np-weblist.eastmoney.com/comm/web/getFastNewsList"
    params = {
        "client": "web",
        "biz": "web_724",
        "fastColumn": "102",
        "sortEnd": "",
        "pageSize": str(page_size),
        "req_trace": str(uuid.uuid4()),
    }
    headers = {
        "User-Agent": UA,
        "Referer": "https://kuaixun.eastmoney.com/",
    }
    try:
        r = em_get(url, params=params, headers=headers, timeout=10)
        d = r.json()
    except Exception as e:
        logger.error(f"[抓取] 东财全球资讯失败: {e}")
        return []

    rows = []
    for item in d.get("data", {}).get("fastNewsList", []):
        code = item.get("code", "")
        url = f"https://finance.eastmoney.com/a/{code}.html" if code else ""
        rows.append({
            "title": item.get("title", ""),
            "summary": item.get("summary", "")[:200],
            "time": item.get("showTime", ""),
            "url": url,
        })
    logger.info(f"[抓取] 东财全球资讯: {len(rows)} 条")
    return rows


def fetch_hot_signals(date: Optional[str] = None) -> pd.DataFrame:
    """
    同花顺当日强势股归因。
    date: 'YYYY-MM-DD' 格式，None=今天
    返回 DataFrame，含每只股票的题材标签 (reason)。

    实测: 73ms 拿到 ~125 只 + 完整字段
    提取自 SKILL.md §3.1，零鉴权。
    """
    if date is None:
        date = _date.today().strftime("%Y-%m-%d")

    url = (
        f"http://zx.10jqka.com.cn/event/api/getharden/"
        f"date/{date}/orderby/date/orderway/desc/charset/GBK/"
    )
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "Chrome/117.0.0.0 Safari/537.36"
        )
    }
    try:
        r = requests.get(url, headers=headers, timeout=10)
        data = r.json()
    except Exception as e:
        logger.error(f"[抓取] 同花顺热点失败: {e}")
        return pd.DataFrame()

    if data.get("errocode", 0) != 0:
        logger.error(f"[抓取] 同花顺热点错误: {data.get('errormsg', '')}")
        return pd.DataFrame()

    rows = data.get("data") or []
    df = pd.DataFrame(rows)
    if df.empty:
        return df

    # 字段重命名（中文友好）
    rename_map = {
        "name": "名称", "code": "代码", "reason": "题材归因",
        "close": "收盘价", "zhangdie": "涨跌额", "zhangfu": "涨幅%",
        "huanshou": "换手率%", "chengjiaoe": "成交额",
        "chengjiaoliang": "成交量", "ddejingliang": "大单净量",
        "market": "市场",
    }
    df = df.rename(columns=rename_map)
    logger.info(f"[抓取] 同花顺热点: {len(df)} 只强势股")
    return df
