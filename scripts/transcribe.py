# -*- coding: utf-8 -*-
"""语音转写：给字幕提供句级时间戳（宿主机没有内置转写能力时用这个补位）。

用法:
  python transcribe.py --src video.mp4
  python transcribe.py --src seg_a.mp4 --out seg_a.json --srt seg_a.srt
  python transcribe.py --src full.wav --model medium --offset 298.1

说明:
  - 后端自动选择：faster-whisper（推荐，CPU 也快）> openai-whisper。
    安装：pip install faster-whisper
  - 先把音轨抽成 16k 单声道 wav，任何容器都能读，避免直接解码视频出错。
  - --offset 给"从长片切出来的片段"用：输出的 start/end 会加上该偏移，
    直接得到源片时间轴（这是最容易踩的坑，见 references/methodology.md 坑 1）。
  - 时间戳是"句级"，句内分行仍需配合 silencedetect 停顿表，不要靠字数估算。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _env import find_ffmpeg  # noqa: E402


def to_wav(src, ffmpeg):
    tmp = os.path.join(tempfile.gettempdir(), "asr_%d.wav" % os.getpid())
    cmd = [ffmpeg, "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000", tmp]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
    if r.returncode != 0 or not os.path.exists(tmp):
        raise SystemExit("抽取音轨失败：\n" + (r.stderr or "")[-800:])
    return tmp


def run_faster(wav, model_size, lang, device, vad):
    from faster_whisper import WhisperModel
    compute = "int8" if (device in ("auto", "cpu")) else "float16"
    model = WhisperModel(model_size, device=device, compute_type=compute)
    segments, info = model.transcribe(
        wav, language=lang, beam_size=5, vad_filter=vad,
        vad_parameters={"min_silence_duration_ms": 400} if vad else None,
    )
    out = []
    for s in segments:
        text = (s.text or "").strip()
        if text:
            out.append({"start": round(s.start, 3), "end": round(s.end, 3), "text": text})
    return out, getattr(info, "language", lang), getattr(info, "duration", None)


def run_whisper(wav, model_size, lang, device, vad):
    import whisper
    model = whisper.load_model(model_size, device=None if device == "auto" else device)
    r = model.transcribe(wav, language=lang, fp16=(device != "cpu"))
    out = [{"start": round(s["start"], 3), "end": round(s["end"], 3), "text": s["text"].strip()}
           for s in r.get("segments", []) if s.get("text", "").strip()]
    return out, r.get("language", lang), None


def to_srt(segments, offset=0.0):
    def ts(t):
        h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
        return ("%02d:%02d:%06.3f" % (h, m, s)).replace(".", ",")

    lines = []
    for i, seg in enumerate(segments, 1):
        lines.append(str(i))
        lines.append("%s --> %s" % (ts(seg["start"] + offset), ts(seg["end"] + offset)))
        lines.append(seg["text"])
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--model", default="small", help="tiny/base/small/medium/large-v3")
    ap.add_argument("--lang", default="zh")
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    ap.add_argument("--offset", type=float, default=0.0, help="加到时间戳上的偏移（秒）")
    ap.add_argument("--out", help="JSON 输出路径（默认 stdout）")
    ap.add_argument("--srt", help="同时输出 SRT 字幕文件")
    ap.add_argument("--no-vad", action="store_true", help="关闭 VAD 过滤")
    ap.add_argument("--ffmpeg", help="手动指定 ffmpeg")
    args = ap.parse_args()

    ffmpeg = find_ffmpeg(args.ffmpeg)
    wav = to_wav(args.src, ffmpeg)
    vad = not args.no_vad
    try:
        segs, language, dur = run_faster(wav, args.model, args.lang, args.device, vad)
        backend = "faster-whisper"
    except ImportError:
        try:
            segs, language, dur = run_whisper(wav, args.model, args.lang, args.device, vad)
            backend = "openai-whisper"
        except ImportError:
            raise SystemExit(
                "未安装语音识别后端。任选其一：\n"
                "  pip install faster-whisper    # 推荐，CPU 可用\n"
                "  pip install openai-whisper"
            )
    finally:
        try:
            os.remove(wav)
        except OSError:
            pass

    for s in segs:
        s["start"] = round(s["start"] + args.offset, 3)
        s["end"] = round(s["end"] + args.offset, 3)

    report = {
        "src": args.src, "backend": backend, "model": args.model,
        "language": language, "duration": dur, "offset": args.offset,
        "segments": segs,
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print("OK -> %s  (%d segments)" % (args.out, len(segs)))
    else:
        print(text)

    if args.srt:
        with open(args.srt, "w", encoding="utf-8") as f:
            f.write(to_srt(segs))
        print("OK -> %s" % args.srt)


if __name__ == "__main__":
    main()
