"""Convert a checked subtitle file to a cue sheet and an editable shot list."""
import argparse
import csv
import json
import math
import re
from pathlib import Path


def seconds(clock):
    parts = clock.replace(",", ".").split(":")
    if len(parts) not in (2, 3):
        raise ValueError(clock)
    total = 0
    for part in parts:
        total = total * 60 + float(part)
    return total


def parse(source):
    text = source.read_text(encoding="utf-8-sig").strip()
    if source.suffix.lower() == ".json":
        for row in json.loads(text):
            if not row.get("skip"):
                yield row.get("start", row.get("t")), row["end"], row["text"]
        return
    for block in re.split(r"\n[ \t]*\n+", text):
        lines = block.splitlines()
        idx = next((i for i, s in enumerate(lines) if "-->" in s), None)
        if idx is None:
            if lines[0].startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
                continue
            raise ValueError("缺少时间码 " + lines[0][:50])
        left, right = lines[idx].split("-->", 1)
        yield seconds(left.strip()), seconds(right.split()[0]), "\n".join(lines[idx+1:])


def build(source, duration=None):
    result = []
    for i, (s, e, text) in enumerate(parse(source), 1):
        s, e = float(s), float(e)
        if not (math.isfinite(e) and 0 <= s < e and isinstance(text, str) and text.strip()):
            raise ValueError(f"第 {i} 句缺字或时间无效")
        if result and s < result[-1]["end"]:
            raise ValueError(f"第 {i} 句乱序或重叠，请先选定单轨字幕")
        if duration is not None and e > duration + 0.001:
            raise ValueError(f"第 {i} 句超过录音时长")
        result.append(dict(id=i, start=s, end=e, text=text.strip()))
    if not result:
        raise ValueError("没有可用的时间码")
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--duration", type=float, help="audio length in seconds")
    args = ap.parse_args()
    cues = build(args.source, args.duration)
    args.out.mkdir(parents=True, exist_ok=True)
    js, sheet = args.out / "cues.json", args.out / "shots.csv"
    if js.exists() or sheet.exists():
        raise ValueError("请换一个输出目录，已有分镜不会被覆盖")
    js.write_text(json.dumps(cues, ensure_ascii=False, indent=2), encoding="utf-8")
    with sheet.open("x", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["序号", "起点/s", "终点/s", "原文", "第一眼看哪里", "动作落点/s",
                    "镜头怎么走", "文字在哪", "接到下一镜", "不能丢的细节"])
        for cue in cues:
            text = cue["text"]
            w.writerow([cue["id"], cue["start"], cue["end"],
                        ("'" if text.startswith(("=", "+", "-", "@")) else "") + text] + [""]*6)
    print(f"{len(cues)} 句 · {js} · {sheet}")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, ValueError, OSError) as exc:
        raise SystemExit(f"无法生成时间表 · {exc}")
