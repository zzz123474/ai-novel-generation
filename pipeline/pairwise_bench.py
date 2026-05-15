# -*- coding: utf-8 -*-
"""
Pairwise Benchmark — 对比两版 prompt/模型生成的章节质量
用法: python pairwise_bench.py --baseline output/ch02_v1.md --candidate output/ch02_v2.md
     python pairwise_bench.py --batch --dir output/

核心逻辑：同一条细纲，跑旧版和新版，让评审器只回答"谁更好"，
而不是给绝对分数。比单篇打分更可信。
"""

import os
import sys
import json
import re
import argparse
from datetime import datetime

# 同一目录下直接导入
sys.path.insert(0, os.path.dirname(__file__))
from config import ZHIPU_API_KEY, ZHIPU_API_URL, MODEL_NAME, MAX_TOKENS
from api_client import call

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# ── 评审维度 ──────────────────────────────────────────────
DIMENSIONS = [
    "追更欲望：哪一版更让你想立刻点下一章？",
    "主角鲜活度：哪一版的顾长风更有趣、更像'懒得聪明'？",
    "误会自然度：哪一版的误会/幽默更自然、不刻意？",
    "去AI味：哪一版更不像AI拼装出来的？",
    "对话质量：哪一版的对话更有辨识度、更推进剧情？",
]


def build_judge_prompt(outline: str, baseline: str, candidate: str) -> tuple:
    """构建 pairwise 评审的 system + user prompt"""
    system = (
        "你是资深网文评审。你将看到同一条细纲下的两个版本的章节正文（A和B）。\n"
        "你的任务是逐维度判断哪个版本更好，并给出简短理由。\n\n"
        "规则：\n"
        "1. 每个维度只能选 A 或 B，不能打平\n"
        "2. 必须引用具体文本来支撑你的判断\n"
        "3. 最后给出综合结论：A 或 B\n"
        "4. 输出 JSON 格式\n"
    )

    user = (
        f"## 细纲\n{outline}\n\n"
        f"## 版本A\n{baseline}\n\n"
        f"## 版本B\n{candidate}\n\n"
        "请按以下格式输出评审结果：\n"
        "```json\n"
        "{\n"
        f'  "dimensions": [\n'
    )
    # 简化：直接拼完整 prompt
    user = (
        f"## 细纲\n{outline}\n\n"
        f"## 版本A\n{baseline}\n\n"
        f"## 版本B\n{candidate}\n\n"
        "请逐维度评审，输出以下JSON（不要输出其他内容）：\n"
        "{\n"
        '  "results": [\n'
    )
    for i, dim in enumerate(DIMENSIONS):
        user += f'    {{"dimension": "{dim}", "winner": "A或B", "reason": "简短理由+引用"}},\n'
    user += (
        "  ],\n"
        '  "overall_winner": "A或B",\n'
        '  "overall_reason": "综合理由",\n'
        '  "a_wins": 数字,\n'
        '  "b_wins": 数字\n'
        "}\n"
    )
    return system, user


def load_text(path: str) -> str:
    """读取文件内容"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def find_outline(chapter_index: int) -> str:
    """从 golden_outlines.json 查找对应细纲"""
    outlines_path = os.path.join(PROJECT_ROOT, "tests", "golden_outlines.json")
    if os.path.exists(outlines_path):
        with open(outlines_path, "r", encoding="utf-8") as f:
            outlines = json.load(f)
        for o in outlines:
            if o["chapter_index"] == chapter_index:
                return o["outline"]
    return ""


def judge_pair(outline: str, baseline: str, candidate: str) -> dict:
    """调用 LLM 进行 pairwise 评审"""
    system, user = build_judge_prompt(outline, baseline, candidate)
    resp = call(system_prompt=system, user_prompt=user)
    # 提取 JSON
    text = resp.strip()
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    elif "```" in text:
        text = text.split("```")[1].split("```")[0].strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"raw_response": resp, "parse_error": True}


def compare_files(baseline_path: str, candidate_path: str) -> dict:
    """对比两个文件"""
    baseline = load_text(baseline_path)
    candidate = load_text(candidate_path)

    # 尝试从文件名提取章节号
    match = re.search(r"ch(?:apter)?[_\-]?(\d+)", os.path.basename(baseline_path))
    chapter = int(match.group(1)) if match else 0

    outline = find_outline(chapter)

    result = judge_pair(outline, baseline, candidate)
    result["baseline_file"] = baseline_path
    result["candidate_file"] = candidate_path
    result["chapter"] = chapter
    result["timestamp"] = datetime.now().isoformat()
    return result


def batch_compare(directory: str):
    """批量对比：自动匹配 _v1 和 _v2 文件"""
    pairs = {}
    for f in os.listdir(directory):
        if f.endswith((".md", ".txt")):
            # 匹配 xxx_v1.md / xxx_v2.md 模式
            base = re.sub(r"_v\d+", "", os.path.splitext(f)[0])
            full = os.path.join(directory, f)
            if base not in pairs:
                pairs[base] = {}
            if "_v1" in f or "_v1" in base:
                pairs[base]["baseline"] = full
            elif "_v2" in f or "_v2" in base:
                pairs[base]["candidate"] = full

    results = []
    for base, files in pairs.items():
        if "baseline" in files and "candidate" in files:
            print(f"对比: {os.path.basename(files['baseline'])} vs {os.path.basename(files['candidate'])}")
            result = compare_files(files["baseline"], files["candidate"])
            results.append(result)
            # 打印简要结果
            if "overall_winner" in result:
                winner = result["overall_winner"]
                a = result.get("a_wins", "?")
                b = result.get("b_wins", "?")
                print(f"  结果: 版本{winner}胜出 (A赢{a}项 B赢{b}项)")
                print(f"  理由: {result.get('overall_reason', '')}")
            print()

    # 保存汇总
    report_path = os.path.join(directory, f"pairwise_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"报告已保存: {report_path}")
    return results


def main():
    parser = argparse.ArgumentParser(description="Pairwise Benchmark - 对比两版章节质量")
    parser.add_argument("--baseline", help="基线版本文件路径")
    parser.add_argument("--candidate", help="候选版本文件路径")
    parser.add_argument("--batch", action="store_true", help="批量对比模式")
    parser.add_argument("--dir", default="output", help="批量对比的目录")
    args = parser.parse_args()

    if args.batch:
        batch_compare(args.dir)
    elif args.baseline and args.candidate:
        result = compare_files(args.baseline, args.candidate)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
