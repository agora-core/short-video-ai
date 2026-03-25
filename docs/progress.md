# 开发进度

## v0.1.0 — 项目骨架（当前）

完成日期：2026-03-17

### 已完成

- [x] 项目初始化 (git init, 目录结构, pyproject.toml)
- [x] 数据模型定义 (models.py — MediaFile, VideoStyle, Script, VideoResult)
- [x] 配置系统 (config_loader.py + config.yaml，支持环境变量)
- [x] LLM 调用层 (ai.py — OpenAI/Claude/智谱/Ollama 四个 provider)
- [x] AI 业务函数 (照片分析 analyze_photos, 文案生成 generate_script, 智能分组 group_photos)
- [x] 视频合成引擎 (video.py — 图片裁剪、crossfade 转场、Pillow 字幕、edge-tts、BGM 混音)
- [x] 平台发布 (publish.py — 抖音 + 小红书 Playwright 自动化)
- [x] 文件夹监听 (watcher.py — watchdog 监听 input/ 目录)
- [x] CLI 入口 (main.py — run/watch/login 三个子命令)
- [x] 代码审查 + bug 修复（asyncio 嵌套、类型一致性、DRY 重构）

### 代码审查修复记录

- 提取 `_build_openai_messages()` 消除 OpenAI/智谱重复消息构建
- 提取 `_browser_context()` 上下文管理器消除发布模块重复的浏览器/cookie 逻辑
- `PHOTO_EXTS` 统一到 models.py
- 修复 `_concat_with_transition` 单张照片返回类型不一致
- 修复 `tempfile.mktemp` 废弃 API → `NamedTemporaryFile`
- 修复 `publish_all` 中 `input()` 阻塞事件循环 → 拆为同步 `confirm_publish()`
- 修复 Anthropic provider 硬编码默认 system prompt
- 清理未使用的 import

---

## 待开发 — 按优先级排列

### P0 — 核心功能完善（进行中）

- [x] 端到端测试：mock AI 跑通视频合成完整流程（照片→转场→字幕→BGM→TTS→输出 mp4）
- [x] Python venv 环境搭建 + 依赖安装（moviepy 2.x, Pillow, edge-tts 等）
- [x] 测试照片生成脚本 (test_photos/gen_test_photos.py)
- [x] BGM 音频混入验证（自动裁剪 + 淡出 + 有旁白时降音量）
- [x] edge-tts 中文语音合成验证
- [x] video.py 修复：`_pick_music` 支持 .wav 格式
- [ ] 视频画质升级（Ken Burns 动效、多种转场、字幕美化、片头片尾、调色）
- [ ] 接入真实 LLM（推荐智谱 GLM-4V，待准备账号）
- [ ] 用真实照片跑通完整流程（含 AI 分析 + 文案生成）
- [ ] 抖音/小红书发布器的选择器适配（网页结构可能已变化，需要实际登录后调试）
- [ ] 错误重试机制（LLM 调用、视频合成、发布各环节的失败重试）

### P1 — 体验优化

- [ ] EXIF GPS 读取 → 自动识别地点名称（辅助 AI 生成更精准的文案）
- [ ] 视觉模型识图：用多模态 LLM 描述每张照片内容（当前只传文件名给分组 AI）
- [ ] BGM 智能选择：根据 AI 分析的氛围自动匹配 BGM

### P2 — 平台扩展

- [ ] B 站发布支持
- [ ] 视频号发布支持
- [ ] YouTube / TikTok 海外平台支持
- [ ] 各平台视频规格自动适配（分辨率、时长限制、封面要求）

### P3 — 高级功能

- [ ] AI 视频生成接入（Runway / Kling / 可灵）— 架构已预留扩展点
- [ ] Web 前端界面（手机上传照片、预览视频、管理发布）
- [ ] 发布数据回收（阅读量、点赞数）→ 反馈给 AI 优化文案风格
- [ ] 多账号管理
- [ ] 定时发布（指定发布时间）
- [ ] playwright-stealth 集成（降低自动化检测风险）

---

## 技术债务

- [ ] config_loader 全局单例无法在测试中重置 → 加 `reset_config()` 或改用 lru_cache
- [ ] video.py 的 `_generate_tts` 中 asyncio 兼容方案（ThreadPoolExecutor）需要在 watch 模式下实测验证
- [ ] publish.py 的网页选择器是基于调研推测的，需要实际登录后校准
