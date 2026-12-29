"""Run with Python 3.10+ and FFmpeg. Only temporary, synthetic inputs."""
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
FF = os.environ.get("FFMPEG", "ffmpeg")


def run(*args, ok=True):
    r = subprocess.run(list(map(str, args)), capture_output=True, encoding="utf-8",
                       errors="replace", env={**os.environ, "PYTHONUTF8": "1"})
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
