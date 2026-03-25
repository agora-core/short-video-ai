#!/usr/bin/env python3
"""
旅游照片 → 短视频 → 自动发布

用法:
  python main.py run ./my-photos          # 处理指定目录
  python main.py run ./my-photos --no-publish  # 只生成视频
  python main.py watch                    # 监听 input/ 文件夹
  python main.py login douyin             # 登录抖音（保存cookie）
  python main.py login xiaohongshu        # 登录小红书
"""

import argparse
import asyncio
import sys
from datetime import datetime
from pathlib import Path

from config_loader import get_config, load_config
from models import MediaFile, MediaGroup, VideoStyle, Script, VideoResult, PHOTO_EXTS


def collect_photos(directory: str) -> list[MediaFile]:
    """扫描目录，收集照片信息"""
    photos = []
    for p in sorted(Path(directory).iterdir()):
        if p.suffix.lower() not in PHOTO_EXTS:
            continue
        mf = MediaFile(path=p)
        # 尝试读取 EXIF 时间
        try:
            import piexif
            exif = piexif.load(str(p))
            date_str = exif.get("Exif", {}).get(piexif.ExifIFD.DateTimeOriginal)
            if date_str:
                mf.taken_at = datetime.strptime(
                    date_str.decode(), "%Y:%m:%d %H:%M:%S"
                )
        except Exception:
            pass
        photos.append(mf)
    return photos


def group_and_process(photos: list[MediaFile], no_publish: bool = False):
    """核心流程：分组 → 分析 → 文案 → 视频 → 发布"""
    from ai import analyze_photos, generate_script, group_photos
    from video import make_video
    from publish import publish_all, confirm_publish

    photo_paths = [str(p.path) for p in photos]
    photo_names = [p.path.name for p in photos]
    timestamps = [p.taken_at.isoformat() if p.taken_at else None for p in photos]

    # 1. AI 分组
    if len(photos) > 5:
        print(f"[main] {len(photos)} 张照片，AI 分组中...")
        name_groups = group_photos(photo_names, timestamps)
        name_to_path = {p.path.name: str(p.path) for p in photos}
        groups = [
            [name_to_path[n] for n in g if n in name_to_path]
            for g in name_groups
        ]
        groups = [g for g in groups if g]  # 过滤空组
    else:
        groups = [photo_paths]

    print(f"[main] 分为 {len(groups)} 组")

    # 2. 逐组处理
    output_dir = get_config("video", "output_dir", default="./output")
    results = []

    for i, group_paths in enumerate(groups):
        print(f"\n[main] ── 处理第 {i+1}/{len(groups)} 组 ({len(group_paths)} 张) ──")

        # AI 分析照片
        print("[main] AI 分析照片...")
        analysis = analyze_photos(group_paths)
        style = VideoStyle(
            bgm_genre=analysis.get("bgm_genre", "轻音乐"),
            use_tts=analysis.get("use_tts", False),
            transition_type=analysis.get("transition_type", "fade"),
        )
        print(f"[main] 场景: {analysis.get('scene', '未知')}, 风格: {style}")

        # 生成文案
        print("[main] 生成文案...")
        script_data = generate_script(
            analysis.get("scene", "旅行"),
            len(group_paths),
            analysis.get("mood", ""),
        )
        script = Script(**script_data)
        print(f"[main] 标题: {script.title}")

        # 合成视频
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(Path(output_dir) / f"video_{ts}_{i+1:02d}.mp4")
        print(f"[main] 合成视频...")
        make_video(group_paths, script, style, output_path)
        print(f"[main] 视频已保存: {output_path}")

        results.append(VideoResult(path=Path(output_path), script=script))

        # 发布
        if not no_publish:
            if confirm_publish(output_path, script):
                asyncio.run(publish_all(output_path, script))
            else:
                print("[main] 已跳过发布")

    return results


# ─── CLI ───


def cmd_run(args):
    """处理指定目录的照片"""
    load_config(args.config)
    photos = collect_photos(args.input_dir)
    if not photos:
        print(f"[main] {args.input_dir} 中没有找到照片")
        sys.exit(1)
    print(f"[main] 找到 {len(photos)} 张照片")
    group_and_process(photos, no_publish=args.no_publish)


def cmd_watch(args):
    """启动文件夹监听模式"""
    load_config(args.config)
    from watcher import start_watching

    def on_trigger(file_paths: list[str]):
        photos = [MediaFile(path=Path(p)) for p in file_paths]
        group_and_process(photos)

    start_watching(on_trigger)


def cmd_login(args):
    """手动登录平台，保存 cookie"""
    load_config(args.config)
    asyncio.run(_do_login(args.platform))


async def _do_login(platform: str):
    from playwright.async_api import async_playwright

    urls = {
        "douyin": "https://creator.douyin.com",
        "xiaohongshu": "https://creator.xiaohongshu.com",
    }
    if platform not in urls:
        print(f"不支持的平台: {platform}，可选: {', '.join(urls.keys())}")
        return

    cookie_file = get_config(
        "publish", "platforms", platform, "cookie_file",
        default=f"./cookies/{platform}.json",
    )

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        ctx = await browser.new_context()
        page = await ctx.new_page()
        await page.goto(urls[platform])

        print(f"[login] 请在浏览器中登录 {platform}...")
        print("[login] 登录完成后按 Enter 保存 cookie")
        input()

        cookies = await ctx.cookies()
        Path(cookie_file).parent.mkdir(parents=True, exist_ok=True)
        with open(cookie_file, "w", encoding="utf-8") as f:
            import json
            json.dump(cookies, f, ensure_ascii=False)
        print(f"[login] cookie 已保存到 {cookie_file}")
        await browser.close()


def main():
    parser = argparse.ArgumentParser(
        description="旅游照片 → 短视频 → 自动发布"
    )
    parser.add_argument(
        "--config", default="config.yaml", help="配置文件路径"
    )
    sub = parser.add_subparsers(dest="command", help="子命令")

    # run
    run_p = sub.add_parser("run", help="处理指定目录的照片")
    run_p.add_argument("input_dir", help="照片目录")
    run_p.add_argument("--no-publish", action="store_true", help="只生成视频不发布")

    # watch
    sub.add_parser("watch", help="监听文件夹，自动处理新照片")

    # login
    login_p = sub.add_parser("login", help="登录平台保存cookie")
    login_p.add_argument("platform", choices=["douyin", "xiaohongshu"])

    args = parser.parse_args()

    if args.command == "run":
        cmd_run(args)
    elif args.command == "watch":
        cmd_watch(args)
    elif args.command == "login":
        cmd_login(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
