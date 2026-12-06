"""
デモを実行し、ターミナル出力をそのまま保存する（動画と手順書の「実際の出力」に使う）。

使い方:
  python tools/capture.py demos/01-harness-output-validation [実行に使う python]
    → <demo>/recording/run.ansi   … 色付きのまま（動画用）
    → <demo>/sample_output.txt     … 色を外したもの（手順書用）
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_video import mask  # noqa: E402

demo = Path(sys.argv[1])
py = sys.argv[2] if len(sys.argv) > 2 else sys.executable
py = shutil.which(py) or py
extra = sys.argv[3:]
env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
res = subprocess.run([py, str(demo / "demo.py"), "--fast", *extra], capture_output=True, env=env)
out = res.stdout.decode("utf-8", "replace")
if res.returncode != 0:
    sys.stderr.write(res.stderr.decode("utf-8", "replace"))
    raise SystemExit(f"demo failed: {res.returncode}")
out = mask(out)
(demo / "recording").mkdir(exist_ok=True)
(demo / "recording" / "run.ansi").write_text(out, encoding="utf-8", newline="\n")
(demo / "sample_output.txt").write_text(re.sub(r"\x1b\[[0-9;]*m", "", out), encoding="utf-8", newline="\n")
print(f"saved {demo}/recording/run.ansi ({out.count(chr(10))} lines)")
