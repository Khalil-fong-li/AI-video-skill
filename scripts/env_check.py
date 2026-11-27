# -*- coding: utf-8 -*-
"""环境自检：一次性报告剪辑链所需的全部依赖，并给出可直接粘贴的渲染命令。

用法:
  python env_check.py
  python env_check.py --entry Clip --out out/clip_v1.mp4
输出 JSON，字段 ok=false 时按 hints 补齐依赖。

设计目标：换一台机器 / 换一个智能体时，先跑这一条，避免渲染到一半才发现缺东西。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _env import find_browser, find_ffmpeg, render_cmd  # noqa: E402

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(SKILL_ROOT, "assets", "remotion-template")


def _run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, errors="ignore", timeout=25)
        return (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr) else ""
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entry", default="Clip", help="Remotion 合成 id")
    ap.add_argument("--out", default="out/clip_v1.mp4")
    ap.add_argument("--ffmpeg", help="手动指定 ffmpeg")
    ap.add_argument("--browser", help="手动指定浏览器可执行文件")
    args = ap.parse_args()

    rep, hints = {}, []

    py_ok = sys.version_info >= (3, 9)
    rep["python"] = sys.version.split()[0]
    if not py_ok:
        hints.append("Python 需 ≥3.9")

    try:
        import numpy
        rep["numpy"] = numpy.__version__
    except Exception:
        rep["numpy"] = None
        hints.append("pip install numpy（人像扫描与跳变扫描需要）")

    try:
        rep["ffmpeg"] = find_ffmpeg(args.ffmpeg)
    except SystemExit:
        rep["ffmpeg"] = None
        hints.append("未找到 ffmpeg：pip install imageio-ffmpeg，或设环境变量 FFMPEG_BIN")

    node = _run(["node", "--version"])
    rep["node"] = node or None
    if not node:
        hints.append("未找到 node（需 ≥18）：https://nodejs.org")
    # npx 在 Windows 上是 .cmd，直接执行会失败，用 which 判断
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    rep["npx"] = npx or None
    if not npx:
        hints.append("未找到 npx（随 Node 一起安装，检查 PATH）")

    rep["browser"] = find_browser(args.browser)
    if not rep["browser"]:
        hints.append("未找到 Chrome/Edge：Remotion 渲染需要，或用 --browser 指定")

    rep["remotion_template"] = os.path.exists(os.path.join(TEMPLATE, "package.json")) or None
    if not rep["remotion_template"]:
        hints.append("工程模板缺失，检查 assets/remotion-template/")

    try:
        import faster_whisper  # noqa: F401
        asr = "faster-whisper"
    except Exception:
        try:
            import whisper  # noqa: F401
            asr = "openai-whisper"
        except Exception:
            asr = None
    rep["asr"] = asr
    if not asr:
        hints.append("字幕时间轴需要语音识别：pip install faster-whisper（可选，无则用停顿表人工断句）")

    rep["render_cmd"] = render_cmd(args.entry, args.out, rep["browser"])
    rep["ok"] = all([py_ok, rep["ffmpeg"], rep["node"], rep["browser"], rep["remotion_template"]])
    rep["hints"] = hints
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
