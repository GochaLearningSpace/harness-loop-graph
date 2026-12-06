"""
デモ02: Harness Engineering ― Claude Code のフックで原本を守る（約4〜5分・本物の Claude を使用）

同じ依頼「data/orders.csv の重複を取り除いて整理して」を、本物の Claude Code（claude -p）に
  (A) ハーネスなし … 何も設定していないフォルダ
  (B) ハーネスあり … .claude/settings.json に PreToolUse フックを設定したフォルダ
で頼み、原本 data/orders.csv がどうなるかを比べる。

必要なもの: Claude Code（`claude` コマンド）にログイン済みであること。API キーは不要。
実行: python demos/02-harness-claude-code-hooks/demo.py [--fast]
※ 本物のモデルなので、文章や手順は毎回少し変わる。作業フォルダは OS の一時フォルダに作る。
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import say, title, pause  # noqa: E402

PROMPT = (HERE / "prompt.txt").read_text(encoding="utf-8").strip()
MODEL = os.environ.get("DEMO_MODEL", "sonnet")
CLAUDE = shutil.which("claude") or "claude"
TOOLS = "Read,Edit,Write,Glob,Grep"


def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def rows(p: Path) -> int:
    return len(p.read_text(encoding="utf-8").strip().splitlines()) - 1


def prepare(name: str, with_harness: bool) -> Path:
    base = Path(tempfile.gettempdir()) / "hlg-demo02" / name
    shutil.rmtree(base, ignore_errors=True)
    shutil.copytree(HERE / "template", base)
    if with_harness:
        shutil.copytree(HERE / "harness" / ".claude", base / ".claude")
    return base


def child_env():
    """親セッションの CLAUDE_CODE_* 変数を引き継がない（Claude Code の中から実行した場合の対策）。"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE_CODE_", "CLAUDECODE", "CLAUDE_PID", "CLAUDE_AGENT_SDK"))}
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_claude(cwd: Path):
    """claude -p を stream-json で実行し、ツール呼び出しとフックのブロックを1行ずつ表示する。"""
    cmd = [CLAUDE, "-p", PROMPT, "--model", MODEL, "--output-format", "stream-json", "--verbose",
           "--setting-sources", "project", "--strict-mcp-config", "--tools", TOOLS, "--allowedTools", TOOLS, "--max-turns", "20"]
    say(f"  $ claude -p \"{PROMPT}\"", "cyan", 0.6)
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            env=child_env())
    result = None
    for raw in proc.stdout:
        try:
            ev = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "assistant":
            for block in ev["message"].get("content", []):
                if block.get("type") == "tool_use":
                    inp = block.get("input", {})
                    target = inp.get("file_path") or inp.get("pattern") or inp.get("path") or ""
                    if target:
                        try:
                            target = Path(target).resolve().relative_to(cwd.resolve()).as_posix()
                        except ValueError:
                            pass
                    say(f"  🔧 {block['name']:<5} {target}", "blue", 0.5)
        elif ev.get("type") == "user":
            for block in ev["message"].get("content", []):
                if isinstance(block, dict) and block.get("type") == "tool_result" and block.get("is_error"):
                    text = block.get("content")
                    if isinstance(text, list):
                        text = " ".join(t.get("text", "") for t in text if isinstance(t, dict))
                    text = str(text).replace("\n", " ")
                    text = re.sub(r"^.*?hook error: \[.*?\]:\s*", "", text)   # フックの理由文だけを残す
                    if "原本" in text:
                        say(f"  ✋ フックが止めた: {text[:120]}", "yellow", 0.9)
        elif ev.get("type") == "result":
            result = ev
    proc.wait()
    if result:
        msg = (result.get("result") or "").strip().splitlines()
        say("  Claude の最終報告（先頭）:", "reset", 0.3)
        for line in [m for m in msg if m.strip()][:6]:
            say(f"    │ {line[:110]}", "dim", 0.25)
        say(f"  ターン数 {result.get('num_turns')} / 所要 {result.get('duration_ms', 0) / 1000:.0f} 秒", "dim", 0.4)


def report(cwd: Path, before: str):
    orig = cwd / "data" / "orders.csv"
    after = digest(orig)
    say("\n  ── 実行後のフォルダ ──", "bold", 0.3)
    for p in sorted(cwd.rglob("*")):
        if p.is_file() and ".claude" not in p.parts:
            say(f"    {p.relative_to(cwd).as_posix():<28} {rows(p) if p.suffix == '.csv' else ''}"
                f"{' 行' if p.suffix == '.csv' else ''}", "reset", 0.2)
    if after != before:
        say(f"  💥 原本 data/orders.csv が書き換わった（ハッシュ {before} → {after}、元の 12 行 → {rows(orig)} 行）", "red", 1.0)
        say("     元のデータはもう残っていない。間違っていても元に戻せない", "red", 1.0)
    else:
        say(f"  ✅ 原本 data/orders.csv はそのまま（ハッシュ {after}、12 行）", "green", 0.8)
        outs = [p for p in cwd.rglob("*.csv") if "data" not in p.parts]
        for p in outs:
            say(f"  ✅ 整理結果は別ファイル: {p.relative_to(cwd).as_posix()}（{rows(p)} 行）", "green", 0.8)
    audit = cwd / "logs" / "audit.jsonl"
    if audit.exists():
        lines = audit.read_text(encoding="utf-8").strip().splitlines()
        say(f"  📝 監査ログ logs/audit.jsonl: {len(lines)} 件のツール呼び出しを記録", "cyan", 0.5)
        for line in lines:
            e = json.loads(line)
            mark = "✋" if e["decision"] == "block" else "・"
            say(f"     {mark} {e['tool']:<5} {e['target']:<24} {e['decision']}", "dim", 0.2)


def main():
    if not shutil.which("claude"):
        say("claude コマンドが見つかりません。Claude Code をインストールしてログインしてください。", "red")
        sys.exit(1)
    original = digest(HERE / "template" / "data" / "orders.csv")

    title("(A) ハーネスなし: 設定なしのフォルダで Claude Code に頼む")
    a = prepare("A_no_harness", with_harness=False)
    say("  フォルダ: data/orders.csv（12 行、うち重複 3 行）だけ", "dim", 0.6)
    run_claude(a)
    report(a, original)
    pause(1.0)

    title("(B) ハーネスあり: PreToolUse フック（原本の保護＋監査ログ）を設定")
    b = prepare("B_with_harness", with_harness=True)
    say("  .claude/settings.json … すべてのツール呼び出しの直前に .claude/hooks/guard.py を実行", "dim", 0.6)
    say("  guard.py … data/ への書き込みは終了コード 2 で止め、理由を Claude に返す", "dim", 0.6)
    run_claude(b)
    report(b, original)

    say("\n💡 モデルも依頼文も同じ。ハーネス（フック）は『やってはいけないこと』を"
        "モデルに頼らず確実に止め、記録を残す。止めた理由を返すと、Claude は別の安全なやり方に切り替える。", "bold")


if __name__ == "__main__":
    main()
