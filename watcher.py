"""文件夹监听 — 有新照片自动触发处理"""

import time
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from config_loader import get_config
from models import PHOTO_EXTS


class PhotoHandler(FileSystemEventHandler):
    def __init__(self, on_trigger):
        self._pending = set()
        self._last_event = 0.0
        self._on_trigger = on_trigger

    def on_created(self, event):
        if event.is_directory:
            return
        if Path(event.src_path).suffix.lower() in PHOTO_EXTS:
            self._pending.add(event.src_path)
            self._last_event = time.time()
            print(f"[watcher] 检测到新照片: {Path(event.src_path).name}")

    def check_and_process(self):
        """检查是否满足触发条件"""
        if not self._pending:
            return

        stable_sec = get_config("watcher", "stable_seconds", default=30)
        min_photos = get_config("watcher", "min_photos", default=3)

        if time.time() - self._last_event < stable_sec:
            return

        if len(self._pending) < min_photos:
            print(f"[watcher] 照片数量不足 ({len(self._pending)}/{min_photos})，继续等待...")
            return

        count = len(self._pending)
        print(f"[watcher] {count} 张新照片已稳定，开始处理...")
        self._on_trigger(list(self._pending))
        self._pending.clear()


def start_watching(on_trigger):
    """启动文件夹监听"""
    input_dir = get_config("watcher", "input_dir", default="./input")
    Path(input_dir).mkdir(parents=True, exist_ok=True)

    handler = PhotoHandler(on_trigger)
    observer = Observer()
    observer.schedule(handler, input_dir, recursive=False)
    observer.start()

    print(f"[watcher] 正在监听 {input_dir} ...")
    print("[watcher] 把照片丢进去就行，Ctrl+C 退出")

    try:
        while True:
            time.sleep(5)
            handler.check_and_process()
    except KeyboardInterrupt:
        print("\n[watcher] 停止监听")
        observer.stop()
    observer.join()
