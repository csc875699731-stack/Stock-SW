"""
全局配置 —— 所有模块的配置入口。
敏感信息（API Key）通过环境变量注入，不硬编码。
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件（如果存在）
load_dotenv(Path(__file__).parent / ".env")

# ── 项目路径 ──────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DICTIONARY_PATH = BASE_DIR / "dictionary.json"

# ── DeepSeek API（V4-Flash，唯一指定模型）─────────────────
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = "deepseek-chat"          # V4-Flash 的 API 模型名
LLM_TIMEOUT = 3.0                          # 超时秒数
LLM_MAX_CONCURRENT = 5                     # 同秒最大并发数

# ── 心跳配置 ──────────────────────────────────────────────
POLL_INTERVAL_SECONDS = 30                 # 抓取间隔
NEWS_PAGE_SIZE = 50                        # 每次抓取快讯条数

# ── 东财节流配置（内嵌自 a-stock-data SKILL.md）───────────
EM_MIN_INTERVAL = 1.0                      # 两次东财请求最小间隔(秒)

# ── 服务配置 ──────────────────────────────────────────────
HOST = "0.0.0.0"
PORT = 8000
CORS_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
