# demo-video-director

> 分支：`skill/demo-video-director` ｜ 版本：v1.0.0 ｜ 状态：stable

把真实产品页面录屏剪成带红框箭头、鼠标轨迹、点击环、章节卡、克隆配音和烧录字幕的展示片。核心不是手剪，而是先把分镜、旁白、标注写成 `storyboard.json`，再让 ffmpeg 确定性渲染。

## 什么时候用

- 要做产品演示视频、项目答辩视频、复刻科技解说片。
- 手上有一份分镜 JSON，想让标注（框/箭头/点击环/鼠标轨迹）可复现、可改版。
- 已有页面录屏，想批量套字幕、章节卡和旁白。

## 什么时候不要用

- 纯素材剪辑、短视频混剪、字幕搬运。
- 没有分镜数据、只想手剪几条镜头。
- 需要浏览器录制但没有 Playwright 环境（可只用手写 `events` 标注 + 静帧）。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | `storyboard.json`、`raw/<shot>.webm` 或静帧、`voice/lines/<shot>.wav` |
| 输出 | `final/<name>.mp4`（1920x1080 / 30fps / H.264 CRF18）、`render-report.json`、`cards/`、`.work/` |

## 五步流程

```bash
python scripts/record_pages.py     --storyboard storyboard.json --base-url http://localhost:5173 --out capture-events.json
python scripts/build_cards.py      --storyboard storyboard.json --out cards
python scripts/synthesize_voice.py --storyboard storyboard.json --engine edge --voice zh-CN-YunxiNeural --out voice/lines
python scripts/composite.py        --storyboard storyboard.json --final
python scripts/qc.py               --storyboard storyboard.json --final final/demo-video.mp4 --require-voice
```

## 依赖

`ffmpeg`/`ffprobe`（带 libass）、Python 3.10+、`pillow`、`numpy`；录制需 `playwright`；配音二选一 `edge-tts`（轻量）或 F5-TTS（声线克隆，需 GPU）。

## 关键约束

- `storyboard.json` 是唯一事实来源，改旁白/时长/标注都改它，不要手剪成片。
- 每镜旁白一个 WAV，文件名等于镜头 id；镜头时长取 `max(target, 旁白 + 0.35)`。
- 交付前必须过 `qc.py`，并人工抽查每镜 early/click/mid/late 四帧。
- 演示、模拟、未接真机的内容必须保留标识。

完整说明见分支内 `SKILL.md`，案例拆解见 `references/pipeline.md`。