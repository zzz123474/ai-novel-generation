# -*- coding: utf-8 -*-
"""
智谱 GLM API 客户端
- 支持普通调用与流式（streaming）调用
- 内置重试逻辑
- 自动读取 config 中的 API key / 模型名
"""

import json
import time
import requests

from config import (
    ZHIPU_API_KEY,
    ZHIPU_API_URL,
    MODEL_NAME,
    MAX_TOKENS,
    TEMPERATURE,
    STREAM_CHUNK_SIZE,
    MAX_RETRIES,
    RETRY_DELAY,
)


def _build_headers() -> dict:
    """构造请求头，携带 Authorization。"""
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
    }


def _build_payload(
    system_prompt: str,
    user_prompt: str,
    model: str = MODEL_NAME,
    max_tokens: int = MAX_TOKENS,
    temperature: float = TEMPERATURE,
    stream: bool = False,
) -> dict:
    """构造请求体。"""
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": stream,
    }


def call(
    system_prompt: str,
    user_prompt: str,
    model: str = MODEL_NAME,
    max_tokens: int = MAX_TOKENS,
    temperature: float = TEMPERATURE,
) -> str:
    """
    普通（非流式）调用智谱 API，返回完整文本。

    参数:
        system_prompt: 系统提示词
        user_prompt:   用户输入
        model:         模型名（默认使用 config 中的值）
        max_tokens:    最大生成 token 数
        temperature:   采样温度

    返回:
        模型生成的文本字符串
    """
    headers = _build_headers()
    payload = _build_payload(
        system_prompt, user_prompt,
        model=model, max_tokens=max_tokens,
        temperature=temperature, stream=False,
    )

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.post(ZHIPU_API_URL, headers=headers, json=payload, timeout=120)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"[API 调用失败] 第 {attempt}/{MAX_RETRIES} 次重试，错误: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY)
            else:
                raise RuntimeError(f"API 调用最终失败: {e}") from e


def call_stream(
    system_prompt: str,
    user_prompt: str,
    model: str = MODEL_NAME,
    max_tokens: int = MAX_TOKENS,
    temperature: float = TEMPERATURE,
) -> str:
    """
    流式调用智谱 API，逐块拼接并实时打印，最终返回完整文本。

    参数同 call()。
    返回:
        模型生成的完整文本字符串
    """
    headers = _build_headers()
    payload = _build_payload(
        system_prompt, user_prompt,
        model=model, max_tokens=max_tokens,
        temperature=temperature, stream=True,
    )

    collected = []

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.post(
                ZHIPU_API_URL, headers=headers, json=payload,
                stream=True, timeout=180,
            )
            resp.raise_for_status()

            for line in resp.iter_lines(chunk_size=STREAM_CHUNK_SIZE, decode_unicode=True):
                if not line:
                    continue
                # SSE 格式: "data: {...}"
                if line.startswith("data:"):
                    data_str = line[len("data:"):].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                        delta = chunk["choices"][0]["delta"]
                        text = delta.get("content", "")
                        if text:
                            print(text, end="", flush=True)
                            collected.append(text)
                    except (json.JSONDecodeError, KeyError):
                        continue

            print()  # 换行
            return "".join(collected)

        except Exception as e:
            print(f"\n[API 流式调用失败] 第 {attempt}/{MAX_RETRIES} 次重试，错误: {e}")
            collected.clear()
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY)
            else:
                raise RuntimeError(f"API 流式调用最终失败: {e}") from e
