# demo-video-director

> 分支：`skill/demo-video-director` ｜ 版本：v1.0.0 ｜ 状态：stable ｜ 更新：2026-12-16

把真实产品页面录屏剪成带**红框、箭头、鼠标轨迹、点击环、章节卡、克隆配音、烧录字幕**的展示片。

核心不是手剪，而是先把分镜、旁白、标注写成 `storyboard.json`，再让 ffmpeg 确定性渲染。改一版片子只改 JSON，不碰时间线。

---

## 能力边界

| 能做 | 不做 |
| --- | --- |
| 真实页面录屏 + 标注 + 字幕 + 配音的展示片 | 纯素材剪辑、混剪、卡点 |
| 分镜驱动，改 JSON 重渲染 | 手写时间线、逐帧精修 |
| 章节卡、卖点标签、点击环 | 三维包装、特效合成 |
| 克隆声线 / edge-tts 配音 | 多角色对白剧 |
| 机器质检 + 人工抽帧验收 | 自动听懂画面内容并改词 |

---

## 目录

```text
skills/demo-video-director/
├── SKILL.md                      # 做法：分镜字段、五步命令、视觉规范、常见故障
├── README.md                     # 本文件：定位、边界、进化记录
├── CHANGELOG.md                  # 版本与迁移
├── scripts/
│   ├── record_pages.py           # Playwright 录制真实页面，产出 webm + 事件时间线
│   ├── build_cards.py            # 生成深色科技风章节卡 PNG
│   ├── synthesize_voice.py       # edge-tts / F5-TTS 配音，按镜头切 WAV
│   ├── composite.py              # 合成器：标注、字幕、卡片、音频、分段编码
│   └── qc.py                     # 质检：时长、响度、缺旁白、抽帧报告
├── references/
│   └── pipeline.md               # 46 镜 / 13 章 / 8 分钟案例拆解
├── assets/
│   └── storyboard.example.json   # 分镜模板（字段齐全）
└── .gitignore
```

---

## 五步流程

```bash
# 1. 录制真实页面（首次登录加 --headed --login-wait 60）
python scripts/record_pages.py --storyboard storyboard.json \
  --base-url http://localhost:5173 --out capture-events.json --storage-state auth.json

# 2. 生成章节卡
python scripts/build_cards.py --storyboard storyboard.json --out cards

# 3. 配音（无 GPU 用 edge，有 GPU 用 f5 克隆）
python scripts/synthesize_voice.py --storyboard storyboard.json \
  --engine edge --voice zh-CN-YunxiNeural --out voice/lines

# 4. 合成
python scripts/composite.py --storyboard storyboard.json --final

# 5. 验收
python scripts/qc.py --storyboard storyboard.json --final final/demo-video.mp4 --require-voice
```

工作目录结构（脚本按 `storyboard.json` 所在目录解析）：

```text
<work>/
├── storyboard.json          # 唯一事实来源
├── capture-events.json      # 鼠标/点击/框选/箭头时间线
├── raw/<shot>.webm
├── voice/lines/<shot>.wav
├── cards/<shot>.png
├── final/<name>.mp4
└── .work/                   # 分段、字幕、抽帧、报告
```

---

## 分镜字段速查

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `id` | 是 | 镜头号，同时是 WAV / 卡片 / 录屏文件名 |
| `chapter` | 是 | 左上角章节名 |
| `target` | 是 | 目标秒数；有旁白时实际取 `max(target, 旁白 + 0.35)` |
| `text` | 是 | 底部字幕原文，45–85 字 |
| `spoken` | 否 | TTS 读法，英文缩写拆字母（`B M 二十五`） |
| `overlay` | 否 | 左上角卖点，≤24 字 |
| `route` | 否 | 有 `route` 走录屏，无 `route` 走章节卡 |
| `visual` | 否 | 章节卡的一句话画面说明 |
| `card_title` / `card_points` | 否 | 章节卡标题与要点 |
| `actions` | 否 | 录制动作：click/type/press/hover/move/scroll/wait/box/arrow |
| `events` | 否 | 手写标注，可与录制事件合并 |
| `image` | 否 | 用静帧代替录屏 |

---

## 视觉规范

| 元素 | 参数 |
| --- | --- |
| 画布 | 1920x1080，30fps，H.264 high@4.1，CRF 18，yuv420p |
| 主色 | 红 `#EE3E46`，深色底 `#0B1020`，正文白 `#E2E8F0` |
| 红框 | 圆角 8，双层描边（黑 11px + 红 5px），内填充红 6% |
| 箭头 | 8px 红线 + 16px 黑影，三角箭头，起点圆点 |
| 鼠标 | 64px 白色指针 + 深色描边，smoothstep 缓动 0.35–0.6s |
| 点击环 | 直径 28→160，0.72s 扩散 |
| 字幕 | 48px 粗体，≤30 字/行，自动避让标注区 |
| 音频 | 48kHz 立体声，loudnorm I=-16 / TP=-1.5 / LRA=11 |

---

## 已知坑

| 现象 | 处理 |
| --- | --- |
| `ass` 滤镜不存在 | 换带 libass 的 ffmpeg 构建 |
| 字幕盖住红框 | 缩短字幕或调标注位置，`subtitle_y()` 会自动避让 |
| 点击位置偏 | 录制 viewport 必须 1920x1080，`device_scale_factor=1` |
| 录像开头多等待 | 调 `--offset-bias`（默认 -0.3） |
| 配音电音 | `--speed` 降到 1.1 或拆短句，`atempo` 不要超 1.6 |
| 某镜比旁白短 | 合成器会自动延长；仍紧就改 `target` 或删字 |

---

## 进化记录

| 日期 | 版本 | 变更 | 原因 |
| --- | --- | --- | --- |
| 2026-12-16 | v1.0.0 | 首个稳定版入库：分镜驱动 + 5 脚本 + 案例拆解 | 从 46 镜 / 13 章 / 8 分钟国赛展示片实践中沉淀 |

下一版候选（未实现，仅登记）：
- 多语言字幕轨道（中英双语烧录 / 软字幕）
- 章节卡模板可配置（当前固定深色科技风）
- 录制阶段自动检测骨架屏与弹窗，减少手工重录

---

## 来源

技能原始包：`E:/Skills/demo-video-director.zip`（2025-11-18）。案例来源见 `references/pipeline.md`。