"""LLM 调用层 — 可配置多 provider，业务级 AI 函数"""

import json
import os
import base64
from pathlib import Path

from config_loader import get_config


# ─── 底层 LLM 调用 ───


def ask_llm(prompt: str, system: str = "", images: list[str] | None = None) -> str:
    """统一入口，根据配置路由到不同 provider"""
    provider = get_config("llm", "provider", default="openai")
    if provider == "openai":
        return _call_openai(prompt, system, images)
    elif provider == "anthropic":
        return _call_anthropic(prompt, system, images)
    elif provider == "zhipu":
        return _call_zhipu(prompt, system, images)
    elif provider == "ollama":
        return _call_ollama(prompt, system)
    raise ValueError(f"未知的 LLM provider: {provider}")


def _get_api_key(env_var: str) -> str:
    key = os.environ.get(env_var, "") or get_config("llm", "api_key", default="")
    if not key:
        raise ValueError(f"请设置 {env_var} 环境变量或在 config.yaml 中配置 api_key")
    return key


def _build_openai_messages(prompt: str, system: str, images: list[str] | None) -> list[dict]:
    """构建 OpenAI 兼容格式的消息列表（OpenAI/智谱共用）"""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    if images:
        content = [{"type": "text", "text": prompt}]
        for img_path in images:
            b64 = _image_to_base64(img_path)
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
            })
        messages.append({"role": "user", "content": content})
    else:
        messages.append({"role": "user", "content": prompt})
    return messages


def _call_openai(prompt: str, system: str, images: list[str] | None) -> str:
    from openai import OpenAI

    client = OpenAI(
        api_key=_get_api_key("OPENAI_API_KEY"),
        base_url=get_config("llm", "base_url") or None,
    )
    messages = _build_openai_messages(prompt, system, images)
    resp = client.chat.completions.create(
        model=get_config("llm", "model", default="gpt-4o-mini"),
        messages=messages,
        max_tokens=2048,
    )
    return resp.choices[0].message.content


def _call_anthropic(prompt: str, system: str, images: list[str] | None) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=_get_api_key("ANTHROPIC_API_KEY"))
    content = []
    if images:
        for img_path in images:
            b64 = _image_to_base64(img_path)
            content.append({
                "type": "image",
                "source": {"type": "base64", "media_type": "image/jpeg", "data": b64},
            })
    content.append({"type": "text", "text": prompt})

    kwargs = {
        "model": get_config("llm", "model", default="claude-sonnet-4-20250514"),
        "max_tokens": 2048,
        "messages": [{"role": "user", "content": content}],
    }
    if system:
        kwargs["system"] = system

    resp = client.messages.create(**kwargs)
    return resp.content[0].text


def _call_zhipu(prompt: str, system: str, images: list[str] | None) -> str:
    from zhipuai import ZhipuAI

    client = ZhipuAI(api_key=_get_api_key("ZHIPU_API_KEY"))
    messages = _build_openai_messages(prompt, system, images)
    resp = client.chat.completions.create(
        model=get_config("llm", "model", default="glm-4v"),
        messages=messages,
    )
    return resp.choices[0].message.content


def _call_ollama(prompt: str, system: str) -> str:
    import httpx

    base = get_config("llm", "base_url", default="http://localhost:11434")
    payload = {
        "model": get_config("llm", "model", default="llama3"),
        "prompt": prompt,
        "stream": False,
    }
    if system:
        payload["system"] = system
    resp = httpx.post(f"{base}/api/generate", json=payload, timeout=120)
    resp.raise_for_status()
    return resp.json()["response"]


def _image_to_base64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def _parse_json(raw: str) -> dict:
    """从 LLM 输出中提取 JSON"""
    text = raw.strip()
    if "```" in text:
        parts = text.split("```")
        for part in parts[1:]:
            cleaned = part.lstrip("json").strip()
            if cleaned.startswith("{") or cleaned.startswith("["):
                text = cleaned
                break
    return json.loads(text)


# ─── 业务级 AI 函数 ───


SYSTEM_PROMPT = """你是一个专业的旅游短视频内容创作专家。
你擅长为抖音和小红书平台创作吸引人的旅游视频文案。
你的文案风格轻松活泼，善于用简短有力的文字打动观众。"""


def analyze_photos(image_paths: list[str]) -> dict:
    """分析照片内容，返回场景描述和建议的视频风格"""
    prompt = """分析这些旅游照片，返回JSON：
{
  "scene": "场景描述（如：海边日落、古镇漫步）",
  "mood": "氛围（如：浪漫、热闹、宁静）",
  "use_tts": true/false,
  "bgm_genre": "推荐BGM风格（如：轻音乐、电子、民谣）",
  "transition_type": "推荐转场（fade/wipeleft/dissolve）"
}
只返回JSON。"""
    raw = ask_llm(prompt, system=SYSTEM_PROMPT, images=image_paths[:5])
    return _parse_json(raw)


def generate_script(scene_desc: str, photo_count: int, mood: str = "") -> dict:
    """生成视频文案脚本"""
    prompt = f"""为以下旅游场景生成短视频文案：
场景：{scene_desc}
氛围：{mood}
照片数量：{photo_count}

返回JSON：
{{
  "title": "视频标题（15字以内，吸引眼球）",
  "caption": "发布文案（100-150字，含emoji，适合小红书/抖音）",
  "hashtags": ["话题1", "话题2", "话题3", "话题4", "话题5"],
  "tts_text": "旁白文字（30字以内，可为null表示不需要旁白）",
  "subtitles": ["字幕1", "字幕2", "字幕3"]
}}
字幕数量应等于照片数量({photo_count})，每条字幕对应一张照片。
只返回JSON。"""
    raw = ask_llm(prompt, system=SYSTEM_PROMPT)
    return _parse_json(raw)


def group_photos(photo_names: list[str], timestamps: list[str | None]) -> list[list[str]]:
    """AI 智能分组照片"""
    info = []
    for name, ts in zip(photo_names, timestamps):
        entry = name
        if ts:
            entry += f" (拍摄于 {ts})"
        info.append(entry)

    prompt = f"""将以下旅游照片按场景/时间分组，每组3-12张，适合剪成一个短视频。
照片列表：
{chr(10).join(info)}

返回JSON：
{{"groups": [["photo1.jpg", "photo2.jpg"], ["photo3.jpg", ...]]}}
只返回JSON。"""
    raw = ask_llm(prompt, system=SYSTEM_PROMPT)
    return _parse_json(raw)["groups"]
