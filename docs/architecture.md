# 开发文档

## 架构设计

### 设计原则

- 精简务实：7 个核心 Python 文件，不过度抽象
- 函数优先：能用函数解决的不用类
- 配置驱动：所有可变参数集中在 config.yaml
- 数据模型：用 Pydantic 保证模块间数据流清晰

### 核心数据流

```
用户输入照片
    │
    ├─ main.py run (CLI 手动触发)
    ├─ main.py watch (watcher.py 文件夹监听自动触发)
    │
    ▼
collect_photos()          # 扫描目录，读 EXIF
    │
    ▼
ai.group_photos()         # AI 按场景/时间智能分组（>5张时）
    │
    ▼  对每组照片：
ai.analyze_photos()       # AI 分析场景、氛围，决定视频风格（BGM/转场/是否配音）
    │
    ▼
ai.generate_script()      # AI 生成标题、文案、hashtag、字幕、旁白
    │
    ▼
video.make_video()        # 合成视频：图片裁剪→转场拼接→字幕叠加→TTS→配乐混音→输出mp4
    │
    ▼
publish.confirm_publish() # 人工确认（可配置跳过）
    │
    ▼
publish.publish_all()     # Playwright 自动发布到抖音/小红书
```

### 模块职责

| 文件 | 职责 | 关键依赖 |
|------|------|----------|
| `main.py` | CLI 入口 + 主流程编排 | argparse |
| `ai.py` | LLM 调用层，多 provider 路由 + 业务 AI 函数 | openai, anthropic, zhipuai, httpx |
| `video.py` | 视频合成：图片处理、转场、字幕、TTS、配乐 | moviepy, Pillow, edge-tts, numpy |
| `publish.py` | 平台发布：浏览器自动化操作创作者中心 | playwright |
| `watcher.py` | 文件夹监听，新照片稳定后触发处理 | watchdog |
| `models.py` | Pydantic 数据模型 + 常量 | pydantic |
| `config_loader.py` | YAML 配置加载，支持环境变量替换 | pyyaml |
| `config.yaml` | 所有运行时配置 | — |

### LLM 适配

`ai.py` 中通过 `ask_llm()` 统一入口，内部按 `config.yaml` 的 `llm.provider` 路由：

- `openai` — OpenAI GPT 系列（也兼容 OpenAI 格式的第三方 API）
- `anthropic` — Claude 系列
- `zhipu` — 智谱 GLM 系列
- `ollama` — 本地模型

OpenAI 和智谱共用 `_build_openai_messages()` 构建消息，Anthropic 单独处理（消息格式不同）。

支持多模态：`ask_llm(prompt, images=[...])` 可传入图片路径，自动 base64 编码。

### 发布方案

两个平台都通过 Playwright 操作网页版创作者中心（非官方 API）：

- 抖音：`creator.douyin.com`
- 小红书：`creator.xiaohongshu.com`

共享 `_browser_context()` 上下文管理器处理浏览器启动、cookie 加载/保存。

首次需要 `python main.py login <platform>` 手动扫码登录保存 cookie。

### 关键设计决策

1. **为什么不用抽象类/接口？** 个人工具项目，两个平台的发布流程差异大，强行抽象只增加间接层。
2. **为什么 TTS 用 edge-tts？** 免费、质量好、支持中文多音色，够用。
3. **为什么发布用 Playwright 而不是官方 API？** 抖音/小红书的内容发布 API 都需要企业资质，个人开发者拿不到权限。
4. **为什么 confirm_publish 是同步函数？** 避免在 async 事件循环中调用阻塞的 `input()`。
