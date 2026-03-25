#!/usr/bin/env python3
"""端到端测试 — mock AI 调用，跑通视频合成流程"""

import sys
from pathlib import Path
from unittest.mock import patch
from datetime import datetime

# 确保项目根目录在 path 中
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from config_loader import load_config
from models import MediaFile, VideoStyle, Script
from video import make_video


def main():
    load_config(str(ROOT / "config.yaml"))

    # 收集测试照片
    photo_dir = ROOT / "test_photos"
    photos = sorted(photo_dir.glob("*.jpg"))
    if not photos:
        print("没有找到测试照片，先运行 test_photos/gen_test_photos.py")
        sys.exit(1)

    photo_paths = [str(p) for p in photos]
    print(f"[test] 找到 {len(photos)} 张测试照片")

    # Mock 的 AI 分析结果
    style = VideoStyle(
        bgm_genre="轻音乐",
        use_tts=True,
        transition_type="fade",
    )

    # Mock 的文案
    script = Script(
        title="一场说走就走的旅行",
        caption="生活不止眼前的代码，还有诗和远方 🌊",
        hashtags=["旅行", "风景", "治愈系", "旅游vlog", "说走就走"],
        tts_text="一场说走就走的旅行，遇见最美的风景",
        subtitles=[
            "海边的日落，美得不像话",
            "古镇的小巷，藏着旧时光",
            "山间云海，仿佛仙境",
            "夜市的烟火气，最抚凡人心",
            "樱花树下，春天的味道",
        ],
    )

    # 合成视频
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = str(ROOT / "output" / f"test_{ts}.mp4")
    print(f"[test] 开始合成视频...")
    print(f"[test] 照片: {[p.name for p in photos]}")
    print(f"[test] 输出: {output_path}")

    try:
        make_video(photo_paths, script, style, output_path)
        print(f"\n[test] 视频合成成功: {output_path}")

        # 检查输出文件
        out = Path(output_path)
        size_mb = out.stat().st_size / 1024 / 1024
        print(f"[test] 文件大小: {size_mb:.1f} MB")
    except Exception as e:
        print(f"\n[test] 视频合成失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
