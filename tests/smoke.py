"""Run offline. Set VIDEO_ENCODER to include the optional video tests."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "skills"
DIRECTOR = ROOT / "code2video-director/scripts"
MOTION = ROOT / "motion-polish/scripts"
FF = os.environ.get("VIDEO_ENCODER")


def run(*args, ok=True):
    if args[0] == sys.executable:
        args = (args[0], "-X", "utf8", *args[1:])
    r = subprocess.run(list(map(str, args)), capture_output=True, encoding="utf-8",
                       errors="replace")
    if (r.returncode == 0) != ok:
        raise AssertionError(r.stderr)
    return r.stdout


class Smoke(unittest.TestCase):
    def test_timing(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            source = ROOT.parent / "examples/keys.srt"
            timeline = DIRECTOR / "timeline.py"
            run(sys.executable, timeline, source, root, "--duration", 4)
            sheet = json.loads((root / "cues.json").read_text("utf8"))
            self.assertEqual(sheet[2]["start"], 1.8)
            run(sys.executable, timeline, source, root, ok=False)
            sheet[2]["start"] = 1.7
            bad = root / "bad.json"
            bad.write_text(json.dumps(sheet), encoding="utf8")
            run(sys.executable, timeline, bad, root / "reject", ok=False)

    def test_revision(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            source = ROOT.parent / "examples/shots.json"
            timeline = DIRECTOR / "timeline.py"
            item = {"version": "B", "seconds": 1.9, "offset": .1, "note": "保留原字"}
            notes = root / "edits.json"
            notes.write_text(json.dumps({"edits": [
                item, dict(item, done=True), dict(item, subtitle="错版"), dict(item, seconds=8)
            ]}), encoding="utf8")
            run(sys.executable, timeline, source, root, "--edits", notes)
            out = json.loads((root / "retakes.json").read_text("utf8"))
            self.assertEqual(len(out), 3)
            self.assertEqual(out[0]["time_a"], 1.8)
            self.assertEqual(out[0]["cue_id"], 3)
            self.assertTrue(all("check" in x and "cue_id" not in x for x in out[1:]))
            self.assertEqual(out[0]["hits"], [2.133])
            rows = json.loads(source.read_text("utf8"))
            for hits in ([1.6, 1.6], [1.7, 1.6], [1.8], [-2]):
                rows[1]["hits"] = hits
                bad = root / "bad.json"
                bad.write_text(json.dumps(rows), encoding="utf8")
                run(sys.executable, timeline, bad, root / "bad", ok=False)

    def test_offline_pages(self):
        parsers = []
        for file in sorted(ROOT.glob("*/assets/*.html")):
            page = file.read_text("utf8")
            self.assertNotIn("https://", page)
            self.assertNotIn("http://", page)
            self.assertNotIn("localStorage", page)
            if file.name in ("board.html", "review.html", "impact.html"):
                i = page.index("function parseTime")
                parsers.append(page[i:page.index("function save", i)])
        self.assertEqual(len(parsers), 3)
        self.assertEqual(len(set(parsers)), 1)

    @unittest.skipUnless(FF, "Set VIDEO_ENCODER for the media test")
    def test_media(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            a = root / "a.mp4"
            b = root / "b.mp4"
            run(FF, "-v", "error", "-f", "lavfi", "-i", "color=navy:s=160x90:r=10:d=2",
                "-start_number", 0, root / "%06d.png")
            pack = [sys.executable, DIRECTOR / "pack.py", root, "--fps", 10, "--chunk", 10]
            run(*pack, "--count", 21, root / "missing.mp4", ok=False)
            run(*pack, "--count", 20, a)
            run(FF, "-y", "-v", "error", "-f", "lavfi", "-i", "color=red:s=160x90",
                "-frames:v", 1, root / "000014.png")
            result = run(*pack, "--count", 20, b)
            self.assertIn("复用 0 10", result)
            self.assertIn("编码 10 20", result)
            quiet = json.loads(run(sys.executable, MOTION / "motion.py", a))
            self.assertEqual(quiet["check_seconds"], [[0, 1.75]])
            for n in (2, 3, 4):
                out = root / f"{n}.mp4"
                run(sys.executable, MOTION / "compare.py", *[a, b, a, b][:n],
                    "--seconds", .5, "--fps", 10, "-o", out)
                run(FF, "-v", "error", "-xerror", "-i", out, "-f", "null", "-")


if __name__ == "__main__":
    unittest.main()
