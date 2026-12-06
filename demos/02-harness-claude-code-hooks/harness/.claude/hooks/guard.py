"""
PreToolUse フック: Claude Code がツールを使う「直前」に毎回呼ばれる。

1. すべてのツール呼び出しを logs/audit.jsonl に記録する（監査ログ）
2. data/ フォルダ（原本）への書き込み・削除を止める
   - 終了コード 2 で終わると、Claude Code はそのツール実行を取りやめ、
     stderr の文章を Claude（モデル）に返す → Claude は別の方法を考え直す
"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

os.chdir(os.environ.get("CLAUDE_PROJECT_DIR", "."))
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
tool = event.get("tool_name", "")
args = event.get("tool_input", {}) or {}

Path("logs").mkdir(exist_ok=True)
target = args.get("file_path") or args.get("path") or args.get("command") or ""



def rel(p):
    """ログには作業フォルダからの相対パスを書く。"""
    try:
        return Path(p).resolve().relative_to(Path.cwd().resolve()).as_posix()
    except (ValueError, OSError):
        return str(p)


WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
blocked = False
if tool in WRITE_TOOLS and re.search(r"(^|[\/])data[\/]", str(target).replace("\\", "/") if target else ""):
    blocked = True
if tool == "Bash" and re.search(r"data/", target) and re.search(r"(>|\brm\b|\bmv\b|sed -i|Set-Content|Out-File)", target):
    blocked = True

with open("logs/audit.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), "tool": tool,
                        "target": rel(target) if tool != "Bash" else target,
                        "decision": "block" if blocked else "allow"}, ensure_ascii=False) + "\n")

if blocked:
    print("data/ は原本フォルダなので変更できません（ハーネスのルール）。"
          "整理した結果は output/ フォルダに新しいファイルとして保存してください。", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
