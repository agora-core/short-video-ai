"""视频合成 — 照片 → 短视频"""

import random
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy import (
    ImageClip,
    AudioFileClip,
    CompositeVideoClip,
    CompositeAudioClip,
    vfx,
    afx,
)

from config_loader import get_config
from models import Script, VideoStyle


def make_video(
    photo_paths: list[str],
    script: Script,
    style: VideoStyle,
    output_path: str,
) -> str:
    """主函数：照片 + 文案 + 风格 → 视频文件"""
    w, h = get_config("video", "resolution", default=[1080, 1920])
    photo_dur = get_config("video", "photo_duration", default=3.5)
    trans_dur = get_config("video", "transition_duration", default=0.8)
    fps = get_config("video", "fps", default=30)

    # 1. 每张照片做成 clip
    clips = []
    for p in photo_paths:
        clip = _make_photo_clip(p, w, h, photo_dur)
        clips.append(clip)

    # 2. 加转场拼接
    video = _concat_with_transition(clips, trans_dur, style.transition_type)

    # 3. 叠加字幕
    if script.subtitles:
        subtitle_clips = _make_subtitle_clips(
            script.subtitles, w, h, photo_dur, trans_dur
        )
        video = CompositeVideoClip([video] + subtitle_clips)

    # 4. TTS 配音（如果需要）
    tts_audio = None
    if style.use_tts and script.tts_text:
        tts_path = _generate_tts(script.tts_text)
        if tts_path:
            tts_audio = AudioFileClip(tts_path)

    # 5. 背景音乐
    audio_tracks = []
    bgm_path = _pick_music()
    if bgm_path:
        bgm = AudioFileClip(bgm_path).subclipped(0, video.duration)
        bgm = bgm.with_effects([afx.AudioFadeOut(2)])
        # 有旁白时 BGM 音量降低
        volume = 0.2 if tts_audio else 0.5
        bgm = bgm.with_effects([afx.MultiplyVolume(volume)])
        audio_tracks.append(bgm)

    if tts_audio:
        audio_tracks.append(tts_audio)

    if audio_tracks:
        video = video.with_audio(CompositeAudioClip(audio_tracks))

    # 6. 输出
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    video.write_videofile(
        output_path,
        fps=fps,
        codec="libx264",
        audio_codec="aac",
        logger=None,
    )
    return output_path


# ─── 内部函数 ───


def _make_photo_clip(path: str, w: int, h: int, duration: float) -> ImageClip:
    """加载照片，缩放裁剪到目标分辨率"""
    img = Image.open(path).convert("RGB")
    img_w, img_h = img.size

    # 等比缩放使图片覆盖目标区域
    scale = max(w / img_w, h / img_h)
    new_w = int(img_w * scale)
    new_h = int(img_h * scale)
    img = img.resize((new_w, new_h), Image.LANCZOS)

    # 居中裁剪
    left = (new_w - w) // 2
    top = (new_h - h) // 2
    img = img.crop((left, top, left + w, top + h))

    arr = np.array(img)
    clip = ImageClip(arr, duration=duration)
    return clip


def _concat_with_transition(
    clips: list[ImageClip], trans_dur: float, trans_type: str
) -> CompositeVideoClip:
    """带转场效果拼接 clips"""
    if len(clips) == 1:
        return CompositeVideoClip([clips[0]], size=clips[0].size)

    # 用 crossfade 实现基础转场
    result = []
    for i, clip in enumerate(clips):
        start = max(0, i * (clip.duration - trans_dur))
        c = clip.with_start(start)
        if i > 0:
            c = c.with_effects([vfx.CrossFadeIn(trans_dur)])
        if i < len(clips) - 1:
            c = c.with_effects([vfx.CrossFadeOut(trans_dur)])
        result.append(c)

    total_dur = sum(c.duration for c in clips) - trans_dur * (len(clips) - 1)
    return CompositeVideoClip(result, size=clips[0].size).with_duration(total_dur)


def _make_subtitle_clips(
    subtitles: list[str], w: int, h: int, photo_dur: float, trans_dur: float
) -> list[ImageClip]:
    """为每张照片生成对应的字幕 clip"""
    font_path = get_config("video", "font_path", default="")
    font_size = get_config("video", "font_size", default=42)
    clips = []

    for i, text in enumerate(subtitles):
        if not text:
            continue
        frame = _render_text(text, w, font_path, font_size)
        start = max(0, i * (photo_dur - trans_dur))
        clip = (
            ImageClip(frame, duration=photo_dur, transparent=True)
            .with_start(start)
            .with_position(("center", h - 220))
            .with_effects([vfx.CrossFadeIn(0.3), vfx.CrossFadeOut(0.3)])
        )
        clips.append(clip)

    return clips


def _render_text(
    text: str, width: int, font_path: str, font_size: int
) -> np.ndarray:
    """用 Pillow 渲染带描边的中文字幕"""
    img = Image.new("RGBA", (width, font_size * 3), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
    except (OSError, IOError):
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (width - tw) // 2
    y = (img.height - th) // 2

    # 描边
    draw.text((x, y), text, font=font, fill="white", stroke_width=2, stroke_fill="black")
    return np.array(img)


def _generate_tts(text: str) -> str | None:
    """用 edge-tts 生成语音"""
    try:
        import asyncio
        import edge_tts

        voice = get_config("tts", "voice", default="zh-CN-XiaoxiaoNeural")
        speed = get_config("tts", "speed", default="+0%")
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
        output = tmp.name
        tmp.close()

        async def _gen():
            comm = edge_tts.Communicate(text, voice, rate=speed)
            await comm.save(output)

        # 兼容已有事件循环（watch 模式）
        try:
            loop = asyncio.get_running_loop()
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                loop.run_in_executor(pool, lambda: asyncio.run(_gen()))
        except RuntimeError:
            asyncio.run(_gen())

        return output
    except Exception as e:
        print(f"[tts] 生成失败: {e}")
        return None


def _pick_music() -> str | None:
    """从音乐目录随机选一首 BGM"""
    music_dir = get_config("video", "music_dir", default="./assets/music")
    files = list(Path(music_dir).glob("*.mp3")) + list(Path(music_dir).glob("*.m4a")) + list(Path(music_dir).glob("*.wav"))
    return str(random.choice(files)) if files else None
