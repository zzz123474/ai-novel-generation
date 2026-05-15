# -*- coding: utf-8 -*-
"""
小说蒸馏管线 — 全局配置
所有路径常量、API 参数、模型名集中在此文件。
"""

import os

# ── 智谱 API ──────────────────────────────────────────────
ZHIPU_API_KEY = os.environ.get("ZHIPU_API_KEY", "")
ZHIPU_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
MODEL_NAME = "glm-4-flash"          # 便宜，多跑
MAX_TOKENS = 4096                   # 单次生成上限
TEMPERATURE = 0.7                   # 创造性温度
STREAM_CHUNK_SIZE = 1024            # 流式读取块大小

# ── 目录结构 ──────────────────────────────────────────────
# 项目根目录 = pipeline 的上级目录
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 输入目录
INPUT_DIR = os.path.join(PROJECT_ROOT, "input")

# 输出目录（所有中间产物 + 最终章节都落在这里）
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")

# System Prompt 存放目录（项目根下的 prompt/ 文件夹，.md 文件）
PROMPT_DIR = os.path.join(PROJECT_ROOT, "prompt")

# ── Prompt 文件映射 ──────────────────────────────────────
# 每个管线步骤对应一个 .md 文件，key = 步骤名，value = 文件名
PROMPT_FILES = {
    "parse_outline": "01_细纲解析.md",
    "mind_orchestrate": "02_心智编排.md",
    "generate_text": "03_正文生成.md",
    "review": "04_审校.md",
}

# ── 重试 / 容错 ──────────────────────────────────────────
MAX_RETRIES = 3                     # API 调用最大重试次数
RETRY_DELAY = 5                     # 重试间隔（秒）
REWRITE_THRESHOLD = 0.6             # 审校一致性得分低于此值时触发重写

# ── 确保输出目录存在 ──────────────────────────────────────
os.makedirs(OUTPUT_DIR, exist_ok=True)
