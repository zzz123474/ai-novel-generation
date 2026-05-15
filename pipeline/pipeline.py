# -*- coding: utf-8 -*-
"""
小说蒸馏 — 主管线
四步顺序执行：细纲解析 → 心智编排 → 正文生成 → 审校
每步读取对应的 system prompt (.md)，调用 API，保存中间产物。
"""

import json
import os
import re

from config import (
    PROMPT_DIR,
    PROMPT_FILES,
    OUTPUT_DIR,
    REWRITE_THRESHOLD,
    MAX_RETRIES,
)
from api_client import call, call_stream


# ── 工具函数 ──────────────────────────────────────────────

def _load_prompt(step_name: str) -> str:
    """
    从 prompt/ 目录读取指定步骤的 system prompt (.md)。
    如果文件不存在，返回空字符串并给出警告。
    """
    filename = PROMPT_FILES.get(step_name, "")
    filepath = os.path.join(PROMPT_DIR, filename)
    if os.path.isfile(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read().strip()
    print(f"[警告] Prompt 文件不存在: {filepath}，将使用空 system prompt")
    return ""


def _save_json(data: dict, filename: str) -> str:
    """将 dict 保存为 JSON 文件到 output/ 目录，返回文件路径。"""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[保存] {filepath}")
    return filepath


def _save_text(text: str, filename: str) -> str:
    """将纯文本保存到 output/ 目录，返回文件路径。"""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"[保存] {filepath}")
    return filepath


def _extract_json(text: str) -> dict:
    """
    从模型输出中提取 JSON。
    尝试直接解析；若失败则用正则提取 ```json ... ``` 块。
    """
    # 先尝试直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 尝试提取 markdown 代码块中的 JSON
    pattern = r"```(?:json)?\s*\n?(.*?)\n?\s*```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    raise ValueError(f"无法从模型输出中提取有效 JSON:\n{text[:500]}")


def _load_outline(chapter_num: int) -> str:
    """
    读取细纲文件。
    查找 input/chapter_{num}_outline.md 或 input/细纲_{num}.md
    """
    candidates = [
        os.path.join("input", f"chapter_{chapter_num}_outline.md"),
        os.path.join("input", f"细纲_{chapter_num}.md"),
        os.path.join("input", f"chapter_{chapter_num:03d}_outline.md"),
        os.path.join("input", f"细纲_{chapter_num:03d}.md"),
    ]
    for path in candidates:
        full = os.path.join(os.path.dirname(__file__), "..", path)
        if os.path.isfile(full):
            with open(full, "r", encoding="utf-8") as f:
                return f.read().strip()
    raise FileNotFoundError(
        f"找不到第 {chapter_num} 章的细纲文件，已搜索: {candidates}"
    )


# ── 管线步骤 ──────────────────────────────────────────────

def step_parse_outline(chapter_num: int, outline_text: str) -> dict:
    """
    第 1 步：细纲解析
    输入：章节细纲（纯文本）
    输出 JSON：
      - scenes: 场景列表
      - character_whitelist: 人物白名单
      - conflict_goals: 冲突目标
      - mind_model_selection: 心智模型选择
    """
    print(f"\n{'='*60}")
    print(f"第 1 步：细纲解析（第 {chapter_num} 章）")
    print(f"{'='*60}")

    system_prompt = _load_prompt("parse_outline")
    user_prompt = f"以下是第 {chapter_num} 章的细纲，请解析为结构化 JSON：\n\n{outline_text}"

    result_text = call(system_prompt, user_prompt)
    result = _extract_json(result_text)

    # 补充元信息
    result["chapter"] = chapter_num
    result["step"] = "parse_outline"

    _save_json(result, f"chapter_{chapter_num:03d}_01_parsed.json")
    return result


def step_mind_orchestrate(chapter_num: int, parsed: dict) -> dict:
    """
    第 2 步：心智编排
    输入：细纲解析的 JSON
    输出 JSON：
      - primary_model: 主心智模型
      - secondary_model: 副心智模型
      - scene_beats: 场景节拍列表（每个场景的情绪/节奏/重点）
      - required_text_evidence: 必须出现的文本证据
    """
    print(f"\n{'='*60}")
    print(f"第 2 步：心智编排（第 {chapter_num} 章）")
    print(f"{'='*60}")

    system_prompt = _load_prompt("mind_orchestrate")
    user_prompt = (
        f"以下是第 {chapter_num} 章细纲解析结果，请进行心智编排，"
        f"输出 JSON（含 primary_model、secondary_model、scene_beats、required_text_evidence）：\n\n"
        f"```json\n{json.dumps(parsed, ensure_ascii=False, indent=2)}\n```"
    )

    result_text = call(system_prompt, user_prompt)
    result = _extract_json(result_text)

    result["chapter"] = chapter_num
    result["step"] = "mind_orchestrate"

    _save_json(result, f"chapter_{chapter_num:03d}_02_orchestrated.json")
    return result


def step_generate_text(chapter_num: int, parsed: dict, orchestrated: dict, use_stream: bool = True) -> str:
    """
    第 3 步：正文生成
    输入：细纲解析 + 心智编排
    输出：纯文本章节
    """
    print(f"\n{'='*60}")
    print(f"第 3 步：正文生成（第 {chapter_num} 章）{'[流式]' if use_stream else '[普通]'}")
    print(f"{'='*60}")

    system_prompt = _load_prompt("generate_text")
    user_prompt = (
        f"请根据以下结构化信息撰写第 {chapter_num} 章正文。\n\n"
        f"【细纲解析】\n```json\n{json.dumps(parsed, ensure_ascii=False, indent=2)}\n```\n\n"
        f"【心智编排】\n```json\n{json.dumps(orchestrated, ensure_ascii=False, indent=2)}\n```"
    )

    if use_stream:
        text = call_stream(system_prompt, user_prompt)
    else:
        text = call(system_prompt, user_prompt)

    _save_text(text, f"chapter_{chapter_num:03d}_03_text.md")
    return text


def step_review(chapter_num: int, chapter_text: str, parsed: dict, orchestrated: dict) -> dict:
    """
    第 4 步：审校
    输入：正文 + 细纲解析 + 心智编排
    输出 JSON 结构化报告：
      - consistency_score: 一致性得分 (0~1)
      - violations: 违规项列表
      - needs_rewrite: 是否需要重写 (bool)
      - suggestions: 修改建议
    """
    print(f"\n{'='*60}")
    print(f"第 4 步：审校（第 {chapter_num} 章）")
    print(f"{'='*60}")

    system_prompt = _load_prompt("review")
    user_prompt = (
        f"请审校以下章节正文，输出结构化 JSON 报告"
        f"（consistency_score、violations、needs_rewrite、suggestions）。\n\n"
        f"【细纲解析】\n```json\n{json.dumps(parsed, ensure_ascii=False, indent=2)}\n```\n\n"
        f"【心智编排】\n```json\n{json.dumps(orchestrated, ensure_ascii=False, indent=2)}\n```\n\n"
        f"【章节正文】\n{chapter_text}"
    )

    result_text = call(system_prompt, user_prompt)
    result = _extract_json(result_text)

    # 确保 needs_rewrite 是布尔值
    score = float(result.get("consistency_score", 0))
    result["consistency_score"] = score
    result["needs_rewrite"] = bool(result.get("needs_rewrite", score < REWRITE_THRESHOLD))

    result["chapter"] = chapter_num
    result["step"] = "review"

    _save_json(result, f"chapter_{chapter_num:03d}_04_review.json")

    if result["needs_rewrite"]:
        print(f"[审校] 一致性得分 {score:.2f} < {REWRITE_THRESHOLD}，建议重写")
    else:
        print(f"[审校] 一致性得分 {score:.2f}，通过")

    return result


# ── 主管线入口 ────────────────────────────────────────────

def run_pipeline(
    chapter_num: int,
    use_stream: bool = True,
    max_rewrite_rounds: int = 2,
) -> dict:
    """
    执行完整管线。

    参数:
        chapter_num:        章节号
        use_stream:         正文生成是否使用流式
        max_rewrite_rounds: 最大重写轮数

    返回:
        包含所有中间结果的 dict
    """
    print(f"\n{'#'*60}")
    print(f"# 开始处理第 {chapter_num} 章")
    print(f"{'#'*60}")

    # 读取细纲
    outline_text = _load_outline(chapter_num)

    # 第 1 步：细纲解析
    parsed = step_parse_outline(chapter_num, outline_text)

    # 第 2 步：心智编排
    orchestrated = step_mind_orchestrate(chapter_num, parsed)

    # 第 3 步 + 第 4 步：正文生成 → 审校（可能循环重写）
    round_idx = 0
    review_result = {}
    for round_idx in range(max_rewrite_rounds + 1):
        if round_idx > 0:
            print(f"\n--- 第 {round_idx} 轮重写 ---")

        chapter_text = step_generate_text(
            chapter_num, parsed, orchestrated, use_stream=use_stream
        )
        review_result = step_review(chapter_num, chapter_text, parsed, orchestrated)

        if not review_result["needs_rewrite"]:
            break

        if round_idx == max_rewrite_rounds:
            print(f"[警告] 已达最大重写轮数 ({max_rewrite_rounds})，停止重写")

    # 汇总
    summary = {
        "chapter": chapter_num,
        "parsed": parsed,
        "orchestrated": orchestrated,
        "text_file": f"chapter_{chapter_num:03d}_03_text.md",
        "review": review_result,
        "rewrite_rounds": round_idx,
    }

    _save_json(summary, f"chapter_{chapter_num:03d}_00_summary.json")

    print(f"\n{'#'*60}")
    print(f"# 第 {chapter_num} 章处理完成")
    print(f"# 一致性得分: {review_result['consistency_score']:.2f}")
    print(f"# 重写轮数: {round_idx}")
    print(f"{'#'*60}")

    return summary
