"""Convert a checked subtitle file to a cue sheet and an editable shot list."""
import argparse
import csv
import json
import math
import re
from pathlib import Path


def seconds(clock):
    if not re.fullmatch(r"(?:\d+:)?[0-5]?\d:[0-5]\d(?:[.,]\d+)?", clock):
        raise ValueError("无效时间码 " + clock)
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
        data = json.loads(text)
        if not isinstance(data, list) or any(not isinstance(row, dict) for row in data):
            raise ValueError("分镜必须为数组")
        for row in data:
            if not row.get("skip"):
                yield row.get("start", row.get("t")), row["end"], row["text"], row
        return
    for block in re.split(r"\n[ \t]*\n+", text):
        lines = block.splitlines()
        if lines[0].startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        idx = next((i for i, s in enumerate(lines) if "-->" in s), None)
        if idx is None:
            raise ValueError("缺少时间码 " + lines[0][:50])
        left, right = lines[idx].split("-->", 1)
        yield seconds(left.strip()), seconds((right.split() or [""])[0]), "\n".join(lines[idx+1:]), {}


def build(source, duration=None):
    result = []
    for i, (s, e, text, source_row) in enumerate(parse(source), 1):
        s, e = float(s), float(e)
        if not (math.isfinite(e) and 0 <= s < e and isinstance(text, str) and text.strip()):
            raise ValueError(f"第 {i} 句缺字或时间无效")
        if result and s < result[-1]["end"]:
            raise ValueError(f"第 {i} 句乱序或重叠，请先选定单轨字幕")
        if duration is not None and e > duration + 0.001:
            raise ValueError(f"第 {i} 句超过录音时长")
        hits = source_row.get("hits", [])
        if not isinstance(hits, list) or any(
                type(t) not in (int, float) or not s <= t < e or (j and t <= hits[j-1])
                for j, t in enumerate(hits)):
            raise ValueError(f"第 {i} 句落点越界、重复或乱序")
        item = dict(id=i, start=s, end=e, text=text.strip(), hits=hits)
        for key in ("focus", "action", "camera", "caption", "keep"):
            value = source_row.get(key, "")
            if not isinstance(value, str):
                raise ValueError(f"第 {i} 句 {key} 需要文字")
            item[key] = value
        result.append(item)
    if not result:
        raise ValueError("没有可用的时间码")
    return result


def retakes(cues, edits):
    """Translate notes to A time. Do not guess through gaps or changed wording."""
    result = []
    for n in edits["edits"]:
        if n.get("done") is True:
            continue
        side = n["version"]
        if side not in ("A", "B") or not isinstance(n["note"], str):
            raise ValueError("意见缺少版本或文字")
        t = float(n["seconds"]) - (float(n["offset"]) if side == "B" else 0)
        if not math.isfinite(t):
            raise ValueError("意见时间无效")
        t = round(t, 6)
        cue = next((c for c in cues if c["start"] <= t < c["end"]), None)
        item = {"source": side, "time_a": t, "note": n["note"], "keep": n.get("keep", "")}
        if not cue or (n.get("subtitle") and cue["text"] != n["subtitle"]):
            item["check"] = "时间或字幕不匹配，先确认是否使用同一剪辑"
        else:
            i = cue["id"]-1
            item.update(cue_id=cue["id"], text=cue["text"], action=cue["action"],
                        hits=cue["hits"], keep=cue["keep"] or item["keep"],
                        preview=[max(cue["start"]-1, cues[i-1]["start"] if i else 0),
                                 min(cue["end"]+1, cues[i+1]["end"] if i+1<len(cues) else cue["end"])])
            if n.get("keep") and cue["keep"] and cue["keep"] != n["keep"]:
                item["check"] = "保留要求已变，核对审片意见"
                item["review_keep"] = n["keep"]
        result.append(item)
    return result


def safe_csv(text):
    return ("'" if text.lstrip().startswith(("=", "+", "-", "@")) else "") + text


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--duration", type=float, help="audio length in seconds")
    ap.add_argument("--edits", type=Path, help="optional edits.json from review")
    args = ap.parse_args()
    if args.duration is not None and not 0 < args.duration < math.inf:
        ap.error("请核对片长")
    cues = build(args.source, args.duration)
    notes = retakes(cues, json.loads(args.edits.read_text("utf-8-sig"))) if args.edits else None
    updates = args.out / "retakes.json"
    args.out.mkdir(parents=True, exist_ok=True)
    js, sheet = args.out / "cues.json", args.out / "shots.csv"
    if js.exists() or sheet.exists() or (notes is not None and updates.exists()):
        raise ValueError("请换一个输出目录，已有分镜不会被覆盖")
    if notes is not None:
        updates.write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"待改 {len(notes)} 条，需核对 {sum('check' in r for r in notes)} 条 · {updates}")
    js.write_text(json.dumps(cues, ensure_ascii=False, indent=2), encoding="utf-8")
    with sheet.open("x", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["序号", "起点/s", "终点/s", "原文", "第一眼看哪里", "动作", "动作落点/s",
                    "镜头怎么走", "文字在哪", "接到下一镜", "不能丢的细节"])
        for cue in cues:
            w.writerow([cue["id"], cue["start"], cue["end"],
                        safe_csv(cue["text"]), safe_csv(cue["focus"]), safe_csv(cue["action"]),
                        ", ".join(map(str, cue["hits"])), safe_csv(cue["camera"]),
                        safe_csv(cue["caption"]), "", safe_csv(cue["keep"])])
    print(f"{len(cues)} 句 · {js} · {sheet}")


if __name__ == "__main__":
    try:
        main()
    except (AttributeError, KeyError, TypeError, ValueError, OSError) as exc:
        raise SystemExit(f"无法生成时间表 · {exc}")
