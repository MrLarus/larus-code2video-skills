"""Encode numbered PNG frames in cacheable chunks. Audio is added once."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile



def run(encoder, *args):
    subprocess.run([encoder, "-hide_banner", "-v", "error", "-xerror", "-nostdin",
                    "-n", *map(str, args)], check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("frames", type=Path, help="000000.png, 000001.png, ...")
    p.add_argument("output", type=Path)
    p.add_argument("--fps", type=int, required=True)
    p.add_argument("--count", type=int, required=True)
    p.add_argument("--chunk", type=int, default=150)
    p.add_argument("--audio", type=Path)
    p.add_argument("--encoder", default=os.environ.get("VIDEO_ENCODER"), help="local media executable")
    a = p.parse_args()
    if not a.encoder:
        p.error("请通过 --encoder 或 VIDEO_ENCODER 指定本机兼容的编码器路径")
    if min(a.chunk, a.fps, a.count) < 1 or a.output.suffix.lower() != ".mp4":
        p.error("帧数、块长和帧率须为正整数，输出须为 MP4")
    if a.output.exists():
        p.error("目标已存在，请换一个输出文件名")
    if a.audio and not a.audio.is_file():
        p.error("找不到音频")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    cache = a.frames / ".c2v-cache"
    cache.mkdir(exist_ok=True)
    clips, size = [], None
    with tempfile.TemporaryDirectory(dir=cache) as folder:
        temp = Path(folder)
        for start in range(0, a.count, a.chunk):
            end = min(start + a.chunk, a.count)
            digest = hashlib.sha256(f"c2v1-{a.fps}-{start}-{end}".encode())
            for i in range(start, end):
                frame = a.frames / f"{i:06}.png"
                data = frame.read_bytes()
                if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) < 24:
                    raise ValueError(f"损坏的 PNG · {frame}")
                size = size or data[16:24]
                if size != data[16:24] or size[3] % 2 or size[7] % 2:
                    raise ValueError(f"宽高须为统一的偶数 · {frame}")
                digest.update(hashlib.sha256(data).digest())
            part = cache / (digest.hexdigest()+".mp4")
            clips.append(part)
            if part.exists():
                print("复用", start, end)
                continue
            print("编码", start, end)
            tmp = temp / part.name
            run(a.encoder, "-framerate", a.fps, "-start_number", start, "-i", a.frames / "%06d.png",
                "-frames:v", end-start, "-c:v", "h264", "-crf", 17, "-pix_fmt", "yuv420p",
                "-video_track_timescale", a.fps * 1000, tmp)
            tmp.replace(part)
        listing = temp / "list.txt"
        listing.write_text("".join(f"file '../{v.name}'\n" for v in clips), encoding="ascii")
        more = ["-i", a.audio, "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k"] if a.audio else []
        # Never stretch or truncate a soundtrack to hide a timing error.
        run(a.encoder, "-f", "concat", "-safe", "0", "-i", listing, *more, "-c:v", "copy",
            "-movflags", "+faststart", a.output)
        report = temp / "progress"
        run(a.encoder, "-i", a.output, "-map", "0:v", "-map", "0:a?", "-progress", report,
            "-fps_mode", "passthrough", "-f", "null", "-")
        info = dict(s.split("=", 1) for s in report.read_text().splitlines() if "=" in s)
        if int(info["frame"]) != a.count:
            raise ValueError("解码帧数不符，请检查输出文件和缓存")
        print(json.dumps(dict(decoded=a.count, fps=a.fps, video_seconds=a.count/a.fps,
                              decoded_end=float(info["out_time_us"])/1e6), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"合成失败 · {exc}")
