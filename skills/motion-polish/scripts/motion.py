"""Find quiet spans for human review. The score includes edits, text and light."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def scan(encoder, path, hz, threshold, seconds):
    # Crop the outer edges, then compare grayscale samples with a fixed noise gate.
    cmd = [encoder, "-v", "error", "-xerror", "-nostdin",
           "-i", str(path), "-an", "-vf", f"fps={hz},crop=iw*0.90:ih*0.90,scale=96:54,format=gray",
           "-f", "rawvideo", "pipe:1"]
    quiet, start, prev, n, total = [], None, None, 0, 0
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while True:
            frame = proc.stdout.read(96*54)
            if not frame:
                break
            if len(frame) != 96*54:
                proc.kill()
                raise ValueError("画面解码不完整")
            if prev is not None:
                score = sum(abs(a-b) >= 16 for a, b in zip(prev, frame)) / len(frame)
                total += score
                if score < threshold:
                    if start is None:
                        start = n-1
                elif start is not None:
                    if (n-1-start)/hz >= seconds:
                        quiet.append([start/hz, (n-1)/hz])
                    start = None
            n += 1
            prev = frame
        if proc.wait() or n < 2:
            raise ValueError("视频太短或无法读取")
    if start is not None and (n-1-start)/hz >= seconds:
        quiet.append([start/hz, (n-1)/hz])
    return {"sample_hz": hz, "threshold": threshold, "mean_changed_fraction": round(total/(n-1), 4),
            "check_seconds": quiet, "note": "仅提示画面变化较小的时段，请回看原片判断是否有意留白。"}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video", type=Path)
    ap.add_argument("--hz", type=int, default=4)
    ap.add_argument("--threshold", type=float, default=.04)
    ap.add_argument("--seconds", type=float, default=1.5)
    ap.add_argument("--encoder", default=os.environ.get("VIDEO_ENCODER"), help="local media executable")
    a = ap.parse_args()
    if not a.encoder:
        ap.error("请通过 --encoder 或 VIDEO_ENCODER 指定本机兼容的编码器路径")
    if not (0 < a.threshold <= 1 and 1 <= a.hz <= 60 and a.seconds > 0):
        ap.error("请检查采样频率、阈值和时长")
    print(json.dumps(scan(a.encoder, a.video, a.hz, a.threshold, a.seconds), indent=2, ensure_ascii=False))
