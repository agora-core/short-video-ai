"""平台发布 — 抖音 + 小红书"""

import json
from contextlib import asynccontextmanager
from pathlib import Path

from config_loader import get_config
from models import Script

_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


def confirm_publish(video_path: str, script: Script) -> bool:
    """同步函数：发布前人工确认"""
    require_approval = get_config("publish", "require_approval", default=True)
    if not require_approval:
        return True

    print(f"\n{'='*50}")
    print(f"即将发布视频: {video_path}")
    print(f"标题: {script.title}")
    print(f"文案: {script.caption}")
    print(f"话题: {' '.join(f'#{t}' for t in script.hashtags)}")
    print(f"{'='*50}")
    return input("确认发布? (y/n): ").strip().lower() == "y"


async def publish_all(video_path: str, script: Script):
    """发布到所有已启用的平台"""
    platforms = get_config("publish", "platforms", default={})

    tasks = []
    if platforms.get("douyin", {}).get("enabled"):
        tasks.append(("douyin", _publish_douyin(video_path, script)))
    if platforms.get("xiaohongshu", {}).get("enabled"):
        tasks.append(("xiaohongshu", _publish_xiaohongshu(video_path, script)))

    if not tasks:
        print("[publish] 没有启用的发布平台")
        return

    for name, coro in tasks:
        try:
            await coro
            print(f"[publish] {name} 发布成功")
        except Exception as e:
            print(f"[publish] {name} 发布失败: {e}")


# ─── 共享浏览器上下文 ───


@asynccontextmanager
async def _browser_context(cookie_file: str):
    """启动浏览器、加载cookie、yield (ctx, page)、保存cookie、关闭"""
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        ctx = await browser.new_context(user_agent=_USER_AGENT)

        if Path(cookie_file).exists():
            with open(cookie_file, encoding="utf-8") as f:
                await ctx.add_cookies(json.load(f))

        page = await ctx.new_page()
        try:
            yield ctx, page
        finally:
            cookies = await ctx.cookies()
            Path(cookie_file).parent.mkdir(parents=True, exist_ok=True)
            with open(cookie_file, "w", encoding="utf-8") as f:
                json.dump(cookies, f, ensure_ascii=False)
            await browser.close()


# ─── 抖音 ───


async def _publish_douyin(video_path: str, script: Script):
    """通过 Playwright 操作抖音创作者中心发布视频"""
    cookie_file = get_config("publish", "platforms", "douyin", "cookie_file",
                             default="./cookies/douyin.json")
    caption = script.caption + " " + " ".join(f"#{t}" for t in script.hashtags)

    async with _browser_context(cookie_file) as (ctx, page):
        await page.goto(
            "https://creator.douyin.com/creator-micro/content/upload",
            wait_until="networkidle",
        )

        if "login" in page.url.lower():
            print("[douyin] 需要登录，请在浏览器中扫码登录...")
            await page.wait_for_url("**/creator-micro/**", timeout=120000)
            print("[douyin] 登录成功")

        file_input = page.locator("input[type='file']").first
        await file_input.set_input_files(video_path)
        print("[douyin] 视频上传中...")

        await page.wait_for_timeout(3000)
        await page.wait_for_selector(
            ".upload-success, .progress-bar[style*='100']",
            timeout=180000,
        )
        print("[douyin] 上传完成")

        await page.wait_for_timeout(1000)
        editor = page.locator(
            ".notranslate[contenteditable='true'], "
            ".caption-editor [contenteditable='true']"
        ).first
        await editor.click()
        await editor.fill("")
        await page.keyboard.type(caption, delay=30)

        await page.wait_for_timeout(1000)
        publish_btn = page.locator("button:has-text('发布')").first
        await publish_btn.click()
        await page.wait_for_timeout(3000)


# ─── 小红书 ───


async def _publish_xiaohongshu(video_path: str, script: Script):
    """通过 Playwright 操作小红书创作者中心发布视频"""
    cookie_file = get_config("publish", "platforms", "xiaohongshu", "cookie_file",
                             default="./cookies/xiaohongshu.json")
    caption = script.caption + "\n" + " ".join(f"#{t}" for t in script.hashtags)

    async with _browser_context(cookie_file) as (ctx, page):
        await page.goto(
            "https://creator.xiaohongshu.com/publish/publish",
            wait_until="networkidle",
        )

        if "login" in page.url.lower():
            print("[xiaohongshu] 需要登录，请在浏览器中扫码登录...")
            await page.wait_for_url("**/publish/**", timeout=120000)
            print("[xiaohongshu] 登录成功")

        file_input = page.locator("input[type='file']").first
        await file_input.set_input_files(video_path)
        print("[xiaohongshu] 视频上传中...")
        await page.wait_for_timeout(3000)

        await page.wait_for_selector(
            ".upload-complete, .upload-success, [class*='success']",
            timeout=180000,
        )
        print("[xiaohongshu] 上传完成")

        await page.wait_for_timeout(1000)
        title_input = page.locator(
            "input[placeholder*='标题'], input[placeholder*='填写标题']"
        ).first
        await title_input.fill(script.title)

        editor = page.locator(
            "[contenteditable='true'], textarea[placeholder*='正文']"
        ).first
        await editor.click()
        await page.keyboard.type(caption, delay=20)

        await page.wait_for_timeout(1000)
        publish_btn = page.locator("button:has-text('发布')").first
        await publish_btn.click()
        await page.wait_for_timeout(3000)
