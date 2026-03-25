# Travel Video Bot

旅游照片 → 短视频 → 自动发布到抖音/小红书

把旅游时拍的照片丢给程序，AI 自动分组、生成文案、合成视频、发布到平台。

## 快速开始

### 1. 安装依赖

```bash
# Python 3.11+
pip install -e .

# 安装浏览器（发布功能需要）
playwright install chromium
```

### 2. 配置

```bash
# 复制环境变量模板
cp .env.example .env
```

编辑 `.env`，填入你的 LLM API Key（根据你用的模型选一个填）：

```
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
ZHIPU_API_KEY=...
```

编辑 `config.yaml` 切换 LLM provider 和其他配置。

### 3. 准备素材

```bash
# 放几首 BGM（mp3/m4a）
cp ~/Music/some-bgm.mp3 assets/music/

# 放一个中文字体（推荐思源黑体，免费商用）
# 下载地址: https://github.com/adobe-fonts/source-han-sans/releases
cp NotoSansSC-Regular.ttf assets/fonts/
```

记得在 `config.yaml` 中更新字体路径：
```yaml
video:
  font_path: ./assets/fonts/NotoSansSC-Regular.ttf
```

### 4. 登录平台（首次）

```bash
# 会打开浏览器，扫码登录后按 Enter 保存 cookie
python main.py login douyin
python main.py login xiaohongshu
```

### 5. 使用

```bash
# 处理一个照片目录
python main.py run ./my-trip-photos

# 只生成视频，不发布
python main.py run ./my-trip-photos --no-publish

# 监听模式：把照片丢进 input/ 文件夹就自动处理
python main.py watch
```

## 工作流程

```
照片丢入 → AI 智能分组 → AI 分析场景/氛围 → AI 生成文案
    → 合成视频（转场+字幕+配乐+可选配音） → 发布到抖音/小红书
```

## 配置说明

所有配置在 `config.yaml` 中：

| 配置项 | 说明 |
|--------|------|
| `llm.provider` | LLM 提供商：openai / anthropic / zhipu / ollama |
| `video.resolution` | 视频分辨率，默认 [1080, 1920] 竖屏 |
| `video.photo_duration` | 每张照片展示秒数 |
| `publish.require_approval` | 发布前是否需要人工确认 |
| `watcher.stable_seconds` | 最后一张照片到达后等待多久再处理 |
| `watcher.min_photos` | 最少几张照片才触发处理 |

## 项目结构

```
main.py          # CLI 入口
ai.py            # LLM 调用（多 provider 可切换）
video.py         # 视频合成（MoviePy + FFmpeg + Pillow + edge-tts）
publish.py       # 平台发布（Playwright 自动化）
watcher.py       # 文件夹监听
models.py        # 数据模型
config_loader.py # 配置加载
config.yaml      # 配置文件
```
