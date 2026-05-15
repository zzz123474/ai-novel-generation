# -*- coding: utf-8 -*-
"""
小说蒸馏管线 — CLI 入口

用法:
    python run.py 1           # 处理第 1 章
    python run.py 1 2 3       # 处理多章
    python run.py --all       # 处理 input/ 下所有章节
    python run.py 1 --no-stream   # 第 1 章，正文生成不用流式
"""

import argparse
import glob
import os
import sys

# 确保能 import 同目录模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import ZHIPU_API_KEY, OUTPUT_DIR, INPUT_DIR
from pipeline import run_pipeline


def _discover_chapters() -> list[int]:
    """扫描 input/ 目录，自动发现所有章节号。"""
    chapter_nums = set()
    if os.path.isdir(INPUT_DIR):
        for f in os.listdir(INPUT_DIR):
            # 匹配 chapter_001_*, chapter_1_*, 细纲_1.*, 细纲_001.* 等
            for pattern_prefix in ("chapter_", "细纲_"):
                if f.startswith(pattern_prefix):
                    num_part = f[len(pattern_prefix):].split("_")[0].split(".")[0]
                    try:
                        chapter_nums.add(int(num_part))
                    except ValueError:
                        continue
    return sorted(chapter_nums)


def main():
    parser = argparse.ArgumentParser(
        description="小说蒸馏管线 — 从细纲到成章的自动生成流程"
    )
    parser.add_argument(
        "chapters",
        nargs="*",
        type=int,
        help="要处理的章节号，例如: 1 2 3",
    )
    parser.add_argument(
        "--all", "-a",
        action="store_true",
        help="处理 input/ 下发现的所有章节",
    )
    parser.add_argument(
        "--no-stream",
        action="store_true",
        help="正文生成使用普通模式（非流式）",
    )
    parser.add_argument(
        "--max-rewrite",
        type=int,
        default=2,
        help="最大重写轮数（默认 2）",
    )

    args = parser.parse_args()

    # ── 检查 API Key ──────────────────────────────────────
    if not ZHIPU_API_KEY:
        print("[错误] 未设置环境变量 ZHIPU_API_KEY")
        print("  请先执行: export ZHIPU_API_KEY='your_key_here'")
        sys.exit(1)

    # ── 确定要处理的章节 ──────────────────────────────────
    if args.all:
        chapter_list = _discover_chapters()
        if not chapter_list:
            print(f"[错误] 在 {INPUT_DIR}/ 下未发现任何章节文件")
            sys.exit(1)
        print(f"[信息] 发现章节: {chapter_list}")
    elif args.chapters:
        chapter_list = sorted(set(args.chapters))
    else:
        parser.print_help()
        sys.exit(0)

    # ── 依次处理每章 ──────────────────────────────────────
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    results = {}
    for ch in chapter_list:
        try:
            summary = run_pipeline(
                chapter_num=ch,
                use_stream=not args.no_stream,
                max_rewrite_rounds=args.max_rewrite,
            )
            results[ch] = "成功"
        except Exception as e:
            print(f"\n[错误] 第 {ch} 章处理失败: {e}")
            results[ch] = f"失败: {e}"

    # ── 汇总报告 ──────────────────────────────────────────
    print(f"\n{'='*60}")
    print("批量处理汇总")
    print(f"{'='*60}")
    for ch, status in results.items():
        print(f"  第 {ch} 章: {status}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
