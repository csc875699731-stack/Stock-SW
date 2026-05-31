"""
本地漏斗清洗模块 —— 第一级过滤。
负责将原始快讯过 dictionary.json 三层匹配：
  blacklist → 直接抛弃
  sectors   → 打板块 Tag
  triggers  → 标记为 alert，送入二级 LLM 研判

纯 CPU 运算，无 IO，无异步。
"""
import logging
from typing import Optional

from config import DICTIONARY_PATH
from dictionary import DictionaryLoader

logger = logging.getLogger("finance-workbench")

# 全局单例词库（模块首次导入时加载一次）
_dict: Optional[DictionaryLoader] = None


def _get_dict() -> DictionaryLoader:
    """懒加载词库单例"""
    global _dict
    if _dict is None:
        _dict = DictionaryLoader(DICTIONARY_PATH)
    return _dict


def clean_news(raw_items: list[dict]) -> tuple[list[dict], list[dict]]:
    """
    一级清洗：把抓取层产出的原始快讯过三关。

    参数:
        raw_items: [{"title", "summary", "time"}, ...]  来自 fetcher.fetch_global_news()

    返回:
        (info_news, triggered_news)
          - info_news: 所有通过黑名单过滤的快讯（含板块 Tag），落左侧信息流
          - triggered_news: 命中 triggers 的快讯（是 info_news 的子集），送二级 LLM 研判
    """
    d = _get_dict()

    info_news: list[dict] = []
    triggered_news: list[dict] = []

    for raw in raw_items:
        # 合并 title + summary 做关键词匹配（PRD §3.1 第二步）
        text = f"{raw.get('title', '')} {raw.get('summary', '')}"

        # ── 第1关：黑名单过滤 ──
        if d.is_blacklisted(text):
            logger.debug(f"[清洗] 黑名单丢弃: {raw.get('title', '')[:40]}")
            continue

        # ── 第2关：板块匹配 ──
        matched_sectors = d.match_sectors(text)

        # ── 第3关：触发词匹配 ──
        matched_triggers = d.match_triggers(text)

        level = "alert" if matched_triggers else "info"
        sentiment = d.local_sentiment(text)

        cleaned = {
            "title": raw.get("title", ""),
            "summary": raw.get("summary", ""),
            "time": raw.get("time", ""),
            "url": raw.get("url", ""),
            "level": level,
            "local_sentiment": sentiment,
            "matched_sectors": matched_sectors,
            "matched_triggers": matched_triggers,
            "is_blacklisted": False,
        }

        info_news.append(cleaned)

        if matched_triggers:
            triggered_news.append(cleaned)

    logger.info(
        f"[清洗] 输入 {len(raw_items)} → 通过 {len(info_news)} 条"
        f"（命中 triggers: {len(triggered_news)}）"
    )
    return info_news, triggered_news


def reload_dictionary() -> None:
    """热重载词库（APScheduler 每日更新 sectors 后调用）"""
    d = _get_dict()
    d.reload()
