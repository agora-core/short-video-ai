"""数据模型 — 所有模块通过这些模型通信"""

from pydantic import BaseModel, Field
from pathlib import Path
from datetime import datetime
from typing import Optional

PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".heic", ".webp"}


class MediaFile(BaseModel):
    path: Path
    taken_at: Optional[datetime] = None
    gps: Optional[tuple[float, float]] = None
    description: Optional[str] = None


class VideoStyle(BaseModel):
    bgm_genre: str = "轻音乐"
    use_tts: bool = False
    transition_type: str = "fade"
    aspect_ratio: str = "9:16"


class Script(BaseModel):
    title: str
    caption: str
    hashtags: list[str] = Field(default_factory=list)
    tts_text: Optional[str] = None
    subtitles: list[str] = Field(default_factory=list)


class MediaGroup(BaseModel):
    files: list[MediaFile]
    theme: str = ""
    style: VideoStyle = Field(default_factory=VideoStyle)


class VideoResult(BaseModel):
    path: Path
    duration: float = 0.0
    script: Optional[Script] = None
