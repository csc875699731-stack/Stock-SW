"""
词库引擎 —— 加载 dictionary.json，提供黑名单/板块/触发词三层匹配。
内存常驻，支持热重载（APScheduler 每日更新 sectors 后调用 reload）。
"""
import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger("finance-workbench")


class DictionaryLoader:
    """
    本地词库加载器。
    匹配逻辑：纯字符串包含（in 操作符），无正则，无第三方依赖。

    使用方式:
        d = DictionaryLoader("dictionary.json")
        d.is_blacklisted("晚间公告汇总：...")     # → True
        d.match_sectors("英伟达发布新GPU")        # → ["AI算力与硬件"]
        d.match_triggers("突发大消息：央行降息")   # → ["突发大消息", "央行宣布"]
    """

    def __init__(self, path: str | Path):
        self._path = Path(path)
        self._blacklist: list[str] = []
        self._triggers: list[str] = []
        self._sentiment_keywords: dict[str, list[str]] = {}  # {"利好": [...], "利空": [...]}
        self._sectors: dict[str, dict] = {}     # {sector_name: {keywords:[], last_active:""}}
        self.load()

    # ── 公开 API ──────────────────────────────────────────

    def load(self) -> None:
        """从 JSON 文件加载词库到内存"""
        with open(self._path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self._blacklist = data.get("blacklist", [])
        self._triggers = data.get("triggers", [])
        self._sentiment_keywords = data.get("sentiment_keywords", {})
        self._sectors = data.get("sectors", {})

        logger.info(
            f"[词库] 已加载: blacklist={len(self._blacklist)}条, "
            f"triggers={len(self._triggers)}条, "
            f"sentiment={sum(len(v) for v in self._sentiment_keywords.values())}个, "
            f"sectors={len(self._sectors)}个板块"
        )

    def reload(self) -> None:
        """热重载（APScheduler 更新 dictionary.json 后调用）"""
        logger.info("[词库] 热重载...")
        self.load()

    def is_blacklisted(self, text: str) -> bool:
        """
        检查文本是否命中黑名单。
        只要 text 中包含任一 blacklist 关键词，返回 True。
        """
        if not text:
            return False
        for kw in self._blacklist:
            if kw in text:
                return True
        return False

    def match_sectors(self, text: str) -> list[str]:
        """
        匹配板块关键词，返回命中的板块名列表。
        例: "英伟达发布新一代GPU" → ["AI算力与硬件"]
        一个文本可能命中多个板块。
        """
        if not text:
            return []
        matched: list[str] = []
        for sector_name, sector_cfg in self._sectors.items():
            keywords = sector_cfg.get("keywords", [])
            for kw in keywords:
                if kw in text:
                    matched.append(sector_name)
                    break   # 一个板块命中一个关键词即算，不重复
        return matched

    def match_triggers(self, text: str) -> list[str]:
        """
        匹配触发词，返回命中的触发词列表。
        例: "突发大消息：央行宣布降息" → ["突发大消息", "央行宣布"]
        """
        if not text:
            return []
        matched: list[str] = []
        for kw in self._triggers:
            if kw in text:
                matched.append(kw)
        return matched

    def local_sentiment(self, text: str) -> str:
        """
        本地规则引擎情绪判定（纯关键词匹配，零 API 开销）。
        利好关键词命中多 → "利好"，利空多 → "利空"，持平/无命中 → "中性"。

        优先级：利空词天然比利好词更紧急，同数量时倾向保利空。
        """
        if not text:
            return "中性"

        bullish = self._sentiment_keywords.get("利好", [])
        bearish = self._sentiment_keywords.get("利空", [])

        bull_count = sum(1 for kw in bullish if kw in text)
        bear_count = sum(1 for kw in bearish if kw in text)

        if bear_count > bull_count:
            return "利空"
        elif bull_count > bear_count:
            return "利好"
        else:
            return "中性"

    # ── 属性访问（供其他模块按需读取原始数据）─────────────

    @property
    def blacklist(self) -> list[str]:
        return list(self._blacklist)

    @property
    def triggers(self) -> list[str]:
        return list(self._triggers)

    @property
    def sectors(self) -> dict[str, dict]:
        return dict(self._sectors)

    @property
    def sector_names(self) -> list[str]:
        return list(self._sectors.keys())
