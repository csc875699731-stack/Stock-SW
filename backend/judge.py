"""
LLM 深度研判模块 —— 第二级清洗。
仅针对命中 triggers 的快讯，异步调用 DeepSeek-V4-Flash API。

约束:
  - 并发上限 5（asyncio.Semaphore）
  - 超时 3s / 条，超时自动降级
  - 强制 JSON 输出（response_format）
  - 降级数据: is_fallback=True, sentiment="中性", score=0
"""
import asyncio
import json
import logging
from typing import Optional

from openai import AsyncOpenAI

from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL,
    LLM_TIMEOUT,
    LLM_MAX_CONCURRENT,
)

logger = logging.getLogger("finance-workbench")

# ── DeepSeek 客户端（全局复用）───────────────────────────────
_client: Optional[AsyncOpenAI] = None

# 并发信号量（同秒最多 5 个并发请求）
_semaphore = asyncio.Semaphore(LLM_MAX_CONCURRENT)


def _get_client() -> AsyncOpenAI:
    """懒加载 DeepSeek AsyncOpenAI 客户端"""
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url=DEEPSEEK_BASE_URL,
        )
    return _client


# ── System Prompt（提取自 PRD §3.2）───────────────────────────

SYSTEM_PROMPT = """\
你是一个顶尖A股分析师。分析快讯，严禁废话，仅输出以下 JSON：
{
  "sentiment": "利好" | "利空" | "中性",
  "score": [1-10的整数，7分以上为核心异动],
  "advice": "[20字内实战建议]",
  "related_sectors": ["关联板块"],
  "related_stocks": ["关联A股名称"]
}

**极其重要**: related_stocks 中的每只股票必须严格使用 "名称(6位代码)" 格式，例如 "贵州茅台(600519)"、"宁德时代(300750)"。绝对禁止只写名称不写代码，代码必须是 6 位数字。"""

# ── 降级模板 ─────────────────────────────────────────────────

FALLBACK_JUDGMENT = {
    "sentiment": "中性",
    "score": 0,
    "advice": "研判降级，建议人工核验",
    "related_sectors": [],
    "related_stocks": [],
}


# ── 核心研判逻辑 ─────────────────────────────────────────────

async def judge_one(item: dict, idx: int = 0) -> dict:
    """
    对单条触发快讯进行 LLM 研判。

    参数:
        item: {"title", "summary", "time", "matched_triggers", ...}
        idx:  序号（仅用于日志）

    返回:
        JudgedAlert 字典（含 judgment + is_fallback）
    """
    # 构建用户消息
    user_text = f"快讯标题: {item.get('title', '')}\n快讯内容: {item.get('summary', '')}"

    async with _semaphore:
        try:
            client = _get_client()
            resp = await asyncio.wait_for(
                client.chat.completions.create(
                    model=DEEPSEEK_MODEL,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_text},
                    ],
                    temperature=0.1,          # 低温度，保证输出稳定
                    max_tokens=256,
                    response_format={"type": "json_object"},
                ),
                timeout=LLM_TIMEOUT,
            )

            raw_text = resp.choices[0].message.content or "{}"
            # DeepSeek 的 json_object 模式可能返回带 markdown 代码块的内容
            raw_text = _strip_code_fence(raw_text)

            try:
                judgment = json.loads(raw_text)
            except json.JSONDecodeError:
                logger.warning(f"[LLM] #{idx} JSON 解析失败，使用降级。原始: {raw_text[:120]}")
                judgment = FALLBACK_JUDGMENT

            # 字段兜底
            judgment.setdefault("sentiment", "中性")
            judgment.setdefault("score", 0)
            judgment.setdefault("advice", "")
            judgment.setdefault("related_sectors", [])
            judgment.setdefault("related_stocks", [])

            # score 钳位
            try:
                judgment["score"] = max(1, min(10, int(judgment["score"])))
            except (ValueError, TypeError):
                judgment["score"] = 0

            logger.info(
                f"[LLM] #{idx} 研判完成 | "
                f"{judgment.get('sentiment', '?')} | "
                f"score={judgment.get('score', 0)} | "
                f"\"{item.get('title', '')[:30]}...\""
            )

            return {
                "title": item.get("title", ""),
                "summary": item.get("summary", ""),
                "time": item.get("time", ""),
                "url": item.get("url", ""),
                "matched_triggers": item.get("matched_triggers", []),
                "judgment": judgment,
                "is_fallback": False,
            }

        except asyncio.TimeoutError:
            logger.warning(f"[LLM] #{idx} 超时降级 ({LLM_TIMEOUT}s) | {item.get('title', '')[:40]}")
            return _fallback_result(item)

        except Exception as e:
            logger.error(f"[LLM] #{idx} 异常降级: {e} | {item.get('title', '')[:40]}")
            return _fallback_result(item)


def _fallback_result(item: dict) -> dict:
    """构建降级告警（PRD §3.2 容错机制）"""
    return {
        "title": item.get("title", ""),
        "summary": item.get("summary", ""),
        "time": item.get("time", ""),
        "url": item.get("url", ""),
        "matched_triggers": item.get("matched_triggers", []),
        "judgment": dict(FALLBACK_JUDGMENT),
        "is_fallback": True,
    }


def _strip_code_fence(text: str) -> str:
    """去掉 LLM 可能输出的 ```json ... ``` 包裹"""
    t = text.strip()
    if t.startswith("```"):
        # 去掉首行 ```json 和尾行 ```
        lines = t.split("\n")
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        t = "\n".join(lines)
    return t


# ── 批量研判入口 ─────────────────────────────────────────────

async def judge_batch(triggered_items: list[dict]) -> list[dict]:
    """
    批量 LLM 研判：并发数受 Semaphore(5) 限制，单条超时 3s。

    参数:
        triggered_items: cleaner.clean_news() 返回的 triggered_news 列表

    返回:
        list[JudgedAlert dict]，包含正常研判和超时降级
    """
    if not triggered_items:
        logger.info("[LLM] 无触发词快讯，跳过研判")
        return []

    if not DEEPSEEK_API_KEY:
        logger.warning("[LLM] DEEPSEEK_API_KEY 未配置，全部降级")
        return [_fallback_result(item) for item in triggered_items]

    logger.info(f"[LLM] 开始研判 {len(triggered_items)} 条快讯 (并发上限 {LLM_MAX_CONCURRENT})")
    tasks = [judge_one(item, i) for i, item in enumerate(triggered_items, 1)]
    results = await asyncio.gather(*tasks)
    # asyncio.gather 不会因单个任务异常而取消其他任务，但我们的 judge_one 已捕获所有异常

    ok = sum(1 for r in results if not r.get("is_fallback"))
    logger.info(f"[LLM] 研判完成: {ok}/{len(results)} 成功")
    return results
