#!/usr/bin/env python3
"""从电脑摄像头取一张照片，交给 Agent 做多模态视觉分析。

依赖：ffmpeg（Windows 用 DirectShow，macOS 用 avfoundation，Linux 用 v4l2）。
本脚本**只在被调用时**才开摄像头，不会后台录像、不联网、不上传。

用法：
    python capture_webcam.py --list                 # 列出可用摄像头（不拍照）
    python capture_webcam.py                        # 用默认摄像头拍一张
    python capture_webcam.py --device "Integrated Camera"
    python capture_webcam.py --out D:/tmp/shot.jpg
    python capture_webcam.py --frames 15            # 多抓几帧取最后一帧（更稳）

输出：打印图片绝对路径，供 Agent 用多模态能力直接读这张图。
"""
import argparse
import os
import platform
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

DEFAULT_OUT = Path("<PROJECTS>/HTLB-Lab/out/webcam")
DEV_RE = re.compile(r'"([^"]+)"\s+\((video|audio)\)')

# 常见外形 Precedence：内置摄像头优先于虚拟摄像头
VIRTUAL_HINTS = ("obs", "virtual", "snap camera", "manycam", "xsplit")


def _run(args: list, timeout: int = 20) -> subprocess.CompletedProcess:
    """运行 ffmpeg 并隐藏 Windows 控制台窗口。"""
    si = None
    if platform.system() == "Windows":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0  # SW_HIDE
    return subprocess.run(
        args,
        capture_output=True,
        timeout=timeout,
        startupinfo=si,
    )


def _decode(blob: bytes) -> str:
    for enc in ("utf-8", "gbk", "latin-1"):
        try:
            return blob.decode(enc)
        except UnicodeDecodeError:
            continue
    return blob.decode("utf-8", errors="replace")


def ffmpeg() -> str:
    exe = "ffmpeg.exe" if platform.system() == "Windows" else "ffmpeg"
    found = os.environ.get("FFMPEG_BIN")
    if found and Path(found).is_file():
        return found
    return exe


def list_devices() -> list:
    sysname = platform.system()
    if sysname == "Windows":
        args = [ffmpeg(), "-hide_banner", "-f", "dshow", "-list_devices", "true", "-i", "dummy"]
    elif sysname == "Darwin":
        args = [ffmpeg(), "-hide_banner", "-f", "avfoundation", "-list_devices", "true", "-i", ""]
    else:
        args = [ffmpeg(), "-hide_banner", "-devices"]
    r = _run(args)
    text = _decode(r.stdout + r.stderr)
    return [m.group(1) for m in DEV_RE.finditer(text) if m.group(2) == "video"]


def pick(devices: list, want: str = None) -> str:
    if not devices:
        return ""
    if want:
        low = want.lower()
        for d in devices:
            if low in d.lower():
                return d
        return want  # 用户指定的原样传给 ffmpeg，由它报错
    real = [d for d in devices if not any(h in d.lower() for h in VIRTUAL_HINTS)]
    return (real or devices)[0]


def capture(device: str, out: Path, frames: int = 10, timeout: int = 30) -> Path:
    sysname = platform.system()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmpdir = Path(tempfile.mkdtemp(prefix="webcam_"))
    pattern = tmpdir / "f%04d.jpg"

    if sysname == "Windows":
        inp = ["-f", "dshow", "-video_size", "1280x720", "-i", f"video={device}"]
    elif sysname == "Darwin":
        inp = ["-f", "avfoundation", "-framerate", "30", "-i", device or "0"]
    else:
        inp = ["-f", "v4l2", "-video_size", "1280x720", "-i", device or "/dev/video0"]

    # 摄像头刚打开的前几帧常是黑的/没曝好，多抓几帧取最后一帧
    cmd = [ffmpeg(), "-hide_banner", "-loglevel", "error"] + inp + [
        "-frames:v", str(frames), "-y", str(pattern),
    ]
    r = _run(cmd, timeout=timeout)
    shots = sorted(tmpdir.glob("f*.jpg"))
    if not shots:
        raise RuntimeError(_decode(r.stderr).strip()[-500:] or "ffmpeg 没有产出任何帧")

    good = shots[-1]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(good.read_bytes())
    for p in shots:
        p.unlink(missing_ok=True)
    tmpdir.rmdir()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", help="列出摄像头设备（不拍照）")
    ap.add_argument("--device", help="设备名，支持子串匹配；不填则自动选（优先内置摄像头）")
    ap.add_argument("--out", help="输出图片路径")
    ap.add_argument("--frames", type=int, default=10, help="连抓几帧取最后一帧（默认 10）")
    ap.add_argument("--timeout", type=int, default=30)
    a = ap.parse_args()

    try:
        devices = list_devices()
    except FileNotFoundError:
        print("没找到 ffmpeg。Windows 可用 choco/winget 安装，或设置环境变量 FFMPEG_BIN 指向 ffmpeg.exe", file=sys.stderr)
        return 2
    except subprocess.TimeoutExpired:
        print("枚举设备超时，摄像头可能被其他程序独占。", file=sys.stderr)
        return 3

    if a.list:
        if not devices:
            print("没检测到视频输入设备。")
            return 1
        print("可用视频设备：")
        for d in devices:
            tag = "（虚拟设备）" if any(h in d.lower() for h in VIRTUAL_HINTS) else ""
            print(f"  - {d}{tag}")
        return 0

    device = pick(devices, a.device)
    if not device:
        print("没检测到摄像头。若是笔记本，检查 Windows 设置 → 隐私 → 相机 是否允许应用访问。", file=sys.stderr)
        return 1

    out = Path(a.out) if a.out else DEFAULT_OUT / f"{datetime.now():%Y%m%d-%H%M%S}.jpg"
    try:
        final = capture(device, out, frames=a.frames, timeout=a.timeout)
    except subprocess.TimeoutExpired:
        print(f"拍照超时（{a.timeout}s）。摄像头可能被腾讯会议/Zoom/OBS 等占用，关掉再试。", file=sys.stderr)
        return 3
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        hint = ""
        if "I/O error" in msg or "Error opening input" in msg:
            hint = "\n可能原因：摄像头被占用、Windows 隐私权限未开、设备名不对。先看 ffmpeg 原始报错。"
        print(f"拍照失败：{msg}{hint}", file=sys.stderr)
        return 4

    print(f"已拍照（设备：{device}）")
    print(f"图片路径：{final}")
    print(f"大小：{final.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
