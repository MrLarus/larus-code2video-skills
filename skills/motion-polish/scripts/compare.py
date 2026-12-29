"""Build a synchronized split-screen from 2, 3 or 4 local video clips."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("videos", nargs="+", type=Path)
    p.add_argument("-o", "--out", type=Path, required=True)
    p.add_argument("--starts", nargs="+", type=float, help="seconds in each source")
    p.add_argument("--seconds", type=float, required=True)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--font", type=Path, help="optional local TTF/OTF for labels")
    p.add_argument("--labels", nargs="+", help="one per tile, use with --font")
    p.add_argument("--note", help="fourth tile with 3 sources, use with --font")
    p.add_argument("--audio", action="store_true", help="keep audio from the first source")
    p.add_argument("--encoder", default=os.environ.get("VIDEO_ENCODER"), help="local media executable")
    a = p.parse_args()
    if not a.encoder:
        p.error("请通过 --encoder 或 VIDEO_ENCODER 指定本机兼容的编码器路径")
    n = len(a.videos)
    starts = a.starts or [0]*n
    if n not in (2, 3, 4) or n != len(starts) or min(starts) < 0 or not (a.seconds > 0 and a.fps > 0):
        p.error("请给 2 至 4 条视频，每条对应一个非负起点，片长与帧率为正")
    if not all(v.is_file() for v in a.videos) or a.out.suffix.lower() != ".mp4" or a.out.exists():
        p.error("检查输入文件，输出请使用新的 MP4 文件名")
    if (a.labels and len(a.labels) != n) or (a.note and n != 3):
        p.error("每格一个标签，说明格仅适用于三条视频")
    if a.labels or a.note:
        if not a.font or not a.font.is_file():
            p.error("文字需要 --font 指向本地字体")
    ff = a.encoder
    if os.path.isfile(ff):
        ff = str(Path(ff).resolve())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ff, "-hide_banner", "-v", "error", "-xerror", "-n", "-nostdin"]
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        if a.font:
            (tmp / "label.ttf").write_bytes(a.font.read_bytes())

        def label(i, text, style):
            (tmp / f"{i}.txt").write_text(text, encoding="utf-8")
            return f"drawtext=fontfile=label.ttf:textfile={i}.txt:expansion=none:{style}"

        graph = []
        for i, (path, start) in enumerate(zip(a.videos, starts)):
            cmd += ["-ss", str(start), "-t", str(a.seconds), "-i", str(path.resolve())]
            expr = (f"[{i}:v]setpts=PTS-STARTPTS,fps={a.fps},"
                    "scale=956:536:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                    "pad=960:540:(ow-iw)/2:(oh-ih)/2:color=0x0a1020,setsar=1,format=yuv420p")
            if a.labels:
                expr += ","+label(i, a.labels[i], "fontsize=28:fontcolor=white:x=28:y=22:box=1:boxcolor=black@0.7:boxborderw=10")
            graph.append(f"{expr}[v{i}]")
        if n == 3:
            if a.note:
                graph.append(f"color=c=0x111e33:s=960x540:r={a.fps}:d={a.seconds}," +
                             label(3, a.note.replace("\\n", "\n"),
                                   "fontsize=38:fontcolor=0xffda7a:x=(w-text_w)/2:y=(h-text_h)/2:line_spacing=20")+"[v3]")
            else:
                # Without fonts, use the fourth tile for a center crop of the last source.
                graph[-1] = graph[-1].replace("[v2]", ",split=2[v2][detail]")
                graph.append("[detail]crop=480:270,scale=960:540[v3]")
        if n == 2:
            graph.append("[v0][v1]hstack=shortest=1[grid]")
        else:
            graph.append("[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|960_0|0_540|960_540:shortest=1[grid]")
        cmd += ["-filter_complex", ";".join(graph), "-map", "[grid]"]
        if a.audio:
            cmd += ["-map", "0:a:0?", "-c:a", "aac", "-b:a", "160k"]
        subprocess.run(cmd + ["-c:v", "h264", "-crf", "18", "-pix_fmt", "yuv420p",
                              "-t", str(a.seconds), "-shortest", "-movflags", "+faststart",
                              str(a.out.resolve())], check=True, cwd=folder)


if __name__ == "__main__":
    main()
