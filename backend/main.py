"""
智能金融舆情工作台 — FastAPI 入口
Phase 1: 后端数据流转引擎（30s 心跳 + 本地漏斗 + LLM 研判）

三阶管线:
  抓取(fetcher) → 一级清洗(cleaner) → 二级研判(judge)
       │                  │                    │
  东财全球资讯        dictionary.json      DeepSeek-V4-Flash
  同花顺热点          blacklist/sectors     并发限制 5
  mootdx K线          /triggers             超时 3s 降级
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from config import CORS_ORIGINS, HOST, PORT, POLL_INTERVAL_SECONDS
from fetcher import fetch_global_news, fetch_hot_signals
from cleaner import clean_news
from judge import judge_batch
from kline import get_kline as _kline_get

# ── 日志 ──────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("finance-workbench")

# ── 模块级缓存（心跳写入，API 端点读取）─────────────────
news_cache: dict = {"info_news": [], "total": 0, "updated_at": ""}
alerts_cache: dict = {"alerts": [], "total": 0, "updated_at": ""}
signals_cache: dict = {"top_sectors": [], "updated_at": ""}
sector_stats_cache: dict = {"sectors": [], "updated_at": ""}


# ── 后台心跳任务 ──────────────────────────────────────────
async def heartbeat_loop():
    """
    每 30 秒执行一次完整的三阶管线:
      抓取 → 一级清洗 → 二级研判 → 更新内存缓存
    """
    logger.info(f"[心跳] 已启动，间隔 {POLL_INTERVAL_SECONDS}s")
    # 首 tick 延迟 2s，给 uvicorn 启动留时间
    await asyncio.sleep(2)

    while True:
        tick_start = datetime.now()
        now_str = tick_start.strftime("%Y-%m-%d %H:%M:%S")
        logger.info(f"[心跳] ────── 滴 {now_str} ──────")

        try:
            # ═══ 节点 3: 抓取全量快讯 ═══
            raw_items = fetch_global_news()
            if not raw_items:
                logger.warning("[心跳] 抓取为空，跳过本轮")
            else:
                # ═══ 节点 4: 一级清洗（本地漏斗） ═══
                info_news, triggered_news = clean_news(raw_items)

                # 更新常规快讯缓存
                news_cache["info_news"] = info_news
                news_cache["total"] = len(info_news)
                news_cache["updated_at"] = now_str

                # ═══ 节点 5: 二级研判（LLM 深度分析） ═══
                if triggered_news:
                    judged = await judge_batch(triggered_news)

                    # 回写 LLM related_stocks 到 news_cache（供 /api/news 使用）
                    judged_map = {j["title"] + j["time"]: j for j in judged}
                    for item in info_news:
                        key = item["title"] + item.get("time", "")
                        match = judged_map.get(key)
                        if match and not match.get("is_fallback"):
                            item["related_stocks"] = match.get("judgment", {}).get("related_stocks", [])

                    # 合并历史告警，FIFO 保留最新 100 条（前端展示 20 条）
                    merged = {a["title"] + a["time"]: a for a in alerts_cache.get("alerts", [])}
                    for j in judged:
                        key = j["title"] + j["time"]
                        merged[key] = j  # 覆盖旧条或追加新条

                    all_alerts = sorted(
                        merged.values(),
                        key=lambda x: x.get("time", ""),
                        reverse=True,
                    )
                    # 去重后保留 100 条（防内存膨胀）
                    alerts_cache["alerts"] = all_alerts[:100]
                    alerts_cache["total"] = len(all_alerts[:100])
                else:
                    alerts_cache["total"] = len(alerts_cache.get("alerts", []))

                alerts_cache["updated_at"] = now_str

            # ═══ 节点 6: 板块热度统计 ═══
            try:
                sector_stats_cache["sectors"] = _compute_sector_stats()
                sector_stats_cache["updated_at"] = now_str
            except Exception as se:
                logger.error(f"[心跳] 板块统计异常: {se}")

        except Exception as e:
            logger.error(f"[心跳] 管线异常: {e}", exc_info=True)

        elapsed = (datetime.now() - tick_start).total_seconds()
        sleep_time = max(0, POLL_INTERVAL_SECONDS - elapsed)
        logger.info(f"[心跳] 本轮耗时 {elapsed:.1f}s，休眠 {sleep_time:.0f}s")
        await asyncio.sleep(sleep_time)


def _compute_sector_stats() -> list[dict]:
    """
    基于 news_cache + alerts_cache 计算四大主线板块的聚合热度。
    热度算法:
      heat = min(100, news_count × 5 + alert_count × 15 + avg_score × 8)
    返回按 heat 降序排列的板块统计列表。
    """
    from config import DICTIONARY_PATH
    from dictionary import DictionaryLoader

    # 读取四大主线板块名称
    d = DictionaryLoader(DICTIONARY_PATH)
    sector_names = d.sector_names

    info_news = news_cache.get("info_news", [])
    alerts = alerts_cache.get("alerts", [])

    # 按板块分组新闻
    sector_news: dict[str, list[dict]] = {s: [] for s in sector_names}
    for item in info_news:
        for s in item.get("matched_sectors", []):
            if s in sector_news:
                sector_news[s].append(item)

    # 按板块分组告警
    sector_alerts: dict[str, list[dict]] = {s: [] for s in sector_names}
    for a in alerts:
        # 通过标题匹配板块（告警本身不含 matched_sectors）
        text = f"{a.get('title', '')} {a.get('summary', '')}"
        for s in sector_names:
            if s in sector_news:  # 通过新闻池关联板块
                # 直接用快讯库中同标题的板块归属
                pass
        # 简单策略：找同名新闻的板块归属
        for ni in info_news:
            if ni.get("title") == a.get("title"):
                for s in ni.get("matched_sectors", []):
                    if s in sector_alerts:
                        sector_alerts[s].append(a)
                break

    results: list[dict] = []
    for sector in sector_names:
        news_items = sector_news[sector]
        alert_items = sector_alerts[sector]

        news_count = len(news_items)
        alert_count = len(alert_items)

        # 计算该板块告警的平均 LLM 打分
        scores = [
            a.get("judgment", {}).get("score", 0)
            for a in alert_items
            if not a.get("is_fallback")
        ]
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0

        # 综合热度 0-100
        heat = min(100, int(news_count * 5 + alert_count * 15 + avg_score * 8))

        # Top 3 代表性快讯（含 URL + 情绪 + 关联个股，取最新 3 条）
        top_headlines = [
            {
                "title": ni["title"],
                "url": ni.get("url", ""),
                "local_sentiment": ni.get("local_sentiment", "中性"),
                "related_stocks": ni.get("related_stocks", []),
            }
            for ni in news_items[-3:]
        ][::-1]

        # 聚合该板块关联个股（去重，供参考但不强制前端展示）
        stocks_set: set[str] = set()
        for ni in news_items:
            for stock in ni.get("related_stocks", []):
                stocks_set.add(stock)

        results.append({
            "sector": sector,
            "news_count": news_count,
            "alert_count": alert_count,
            "avg_score": avg_score,
            "heat": heat,
            "top_headlines": top_headlines,
            "related_stocks": sorted(stocks_set),
        })

    # 按热度降序排列
    results.sort(key=lambda x: x["heat"], reverse=True)
    logger.info(
        f"[板块统计] "
        + " | ".join(f"{r['sector'][:6]}:{r['heat']}" for r in results)
    )
    return results


def _safe_float(val) -> float:
    """安全转 float，异常返回 0.0"""
    try:
        return float(val)
    except (ValueError, TypeError):
        return 0.0


# ── 应用生命周期 ──────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时：拉起后台心跳任务 | 关闭时：清理资源"""
    logger.info("*** 智融舆情工作台启动 ***")
    heartbeat_task = asyncio.create_task(heartbeat_loop())
    yield
    logger.info("*** 智融舆情工作台关闭 ***")
    heartbeat_task.cancel()
    try:
        await heartbeat_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="智融舆情工作台 API",
    version="0.1.0",
    description="30s 心跳抓取 → 本地漏斗 → LLM 深度研判 三阶管线",
    lifespan=lifespan,
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── API 端点 ──────────────────────────────────────────────

@app.get("/api/health")
async def health():
    """健康检查"""
    return {
        "status": "ok",
        "version": "0.1.0",
        "pipeline": {
            "news_cached": len(news_cache.get("info_news", [])),
            "alerts_cached": len(alerts_cache.get("alerts", [])),
            "signals_updated": signals_cache.get("updated_at", ""),
        },
    }


@app.get("/api/news")
async def get_news(sector: str = Query(default="", description="按板块筛选，空=全部")):
    """
    常规快讯流 — 所有通过一级清洗（blacklist 过滤 + sectors 打标）的资讯。
    前端落区：底部兜底区（全量） + 中部 2x2 矩阵（按 sector 过滤）
    """
    items = news_cache.get("info_news", [])
    if sector:
        items = [n for n in items if sector in n.get("matched_sectors", [])]
    return {"info_news": items, "total": len(items), "updated_at": news_cache.get("updated_at", "")}


@app.get("/api/signals")
async def get_signals():
    """
    热点风口 — 同花顺个股强势股归因（保留供未来使用）。
    """
    return {
        "top_sectors": signals_cache.get("top_sectors", []),
        "updated_at": signals_cache.get("updated_at", ""),
    }


@app.get("/api/stats/sectors")
async def get_sector_stats():
    """
    板块热度统计 — 四大主线板块的聚合得分（基于清洗 + LLM 研判数据）。
    前端落区：顶部 Top 3 风口卡片
    """
    return {
        "sectors": sector_stats_cache.get("sectors", []),
        "updated_at": sector_stats_cache.get("updated_at", ""),
    }


@app.get("/api/alerts")
async def get_alerts(limit: int = Query(default=20, ge=1, le=20, description="最大返回条数")):
    """
    重要情报 — LLM 打分 ≥7 分的突发研判数据（FIFO 20 条）。
    前端落区：右侧纵向告警栏
    """
    alerts = alerts_cache.get("alerts", [])
    return {"alerts": alerts[:limit], "total": len(alerts), "updated_at": alerts_cache.get("updated_at", "")}


@app.get("/api/kline")
async def get_kline(symbol: str = Query(..., description="股票代码，如 600519")):
    """
    个股 K 线 — 最近 60 日日线 + MA5/MA20 均线。
    前端落区：悬浮 Popover 气泡
    """
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _kline_get, symbol, 60)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=True)
