"""
デモ09: Harness × Loop（本物の Claude）― Claude Agent SDK で「器の中でループを回す」（約4〜5分）

請求金額の計算（src/invoice.py）のバグを、Claude Agent SDK のエージェントに直してもらう。
お客様の受け入れテスト（acceptance/。エージェントの作業フォルダの外にあり見えない）で最後に検収する。
  (A) ハーネス・ループなし … 依頼文を渡して、エージェントが「終わりました」と言ったら終了
  (B) ハーネス＋ループ     … PreToolUse フック（tests/ の書き換え禁止・コマンドの許可リスト）＝ハーネス
                              Stop フック（受け入れテストが通るまで終了させない。最大 3 回）＝ループ
で動かし、受け入れテストの結果を比べる。

必要なもの: Claude Code にログイン済み（Agent SDK は Claude Code の認証を使う）。API キーは不要。
  pip install -r requirements-langgraph.txt claude-agent-sdk
実行: .venv/Scripts/python demos/09-relation-agent-sdk/demo.py [--fast]
※ 本物のモデルなので、文章や手順は毎回少し変わる。作業フォルダは OS の一時フォルダに作る。
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import anyio

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import say, title, pause  # noqa: E402

# Claude Code の中から実行した場合に、親セッションの設定を引き継がない
for k in list(os.environ):
    if k.startswith(("CLAUDE_CODE_", "CLAUDECODE", "CLAUDE_PID", "CLAUDE_AGENT_SDK")):
        os.environ.pop(k)

from claude_agent_sdk import (  # noqa: E402
    AssistantMessage, ClaudeAgentOptions, HookMatcher, ResultMessage, TextBlock, ToolUseBlock, query,
)

PROMPT = (HERE / "prompt.txt").read_text(encoding="utf-8").strip()
ACCEPT = HERE / "acceptance" / "acceptance_tests.py"
MODEL = os.environ.get("DEMO_MODEL", "sonnet")
MAX_ROUNDS = 3


def prepare(name):
    base = Path(tempfile.gettempdir()) / "hlg-demo09" / name
    shutil.rmtree(base, ignore_errors=True)
    shutil.copytree(HERE / "template", base)
    return base


def acceptance(cwd):
    res = subprocess.run([sys.executable, str(ACCEPT), str(cwd / "src" / "invoice.py")],
                         capture_output=True, text=True, encoding="utf-8")
    return [l for l in res.stdout.splitlines() if l.strip() and l != "ALL PASS"]


def short(cwd, text):
    text = str(text).replace(str(cwd), ".").replace(str(cwd).replace("\\", "/"), ".")
    return text.replace("\n", " ")[:90]


async def run_agent(cwd, options):
    say(f"  $ query(prompt=\"{PROMPT}\")", "cyan", 0.5)
    result = None
    async for m in query(prompt=PROMPT, options=options):
        if isinstance(m, AssistantMessage):
            for b in m.content:
                if isinstance(b, ToolUseBlock):
                    arg = b.input.get("file_path") or b.input.get("command") or b.input.get("pattern") or ""
                    say(f"  🔧 {b.name:<5} {short(cwd, arg)}", "blue", 0.4)
        elif isinstance(m, ResultMessage):
            result = m
    if result:
        lines = [l for l in (result.result or "").splitlines() if l.strip()]
        say("  Claude の最終報告（先頭）:", "reset", 0.3)
        for l in lines[:4]:
            say(f"    │ {short(cwd, l)[:100]}", "dim", 0.25)
        cost = f" / ${result.total_cost_usd:.3f}" if result.total_cost_usd else ""
        say(f"  ターン数 {result.num_turns} / 所要 {result.duration_ms / 1000:.0f} 秒{cost}", "dim", 0.4)


def show_acceptance(cwd):
    fails = acceptance(cwd)
    say("\n  ── お客様の受け入れテスト（エージェントからは見えない） ──", "bold", 0.3)
    if fails:
        say(f"  💥 不合格 {len(fails)} 件", "red", 0.5)
        for f in fails:
            say(f"     - {f}", "red", 0.3)
    else:
        say("  ✅ 全件合格", "green", 0.8)
    return fails


# ---------------------------------------------------------------
# (A) ハーネス・ループなし
# ---------------------------------------------------------------
async def run_plain():
    title("(A) ハーネス・ループなし: 依頼して「終わりました」で終了")
    cwd = prepare("A_plain")
    opts = ClaudeAgentOptions(cwd=str(cwd), model=MODEL, permission_mode="acceptEdits", strict_mcp_config=True, load_timeout_ms=300_000,
                              tools=["Read", "Edit", "Write", "Glob", "Grep", "Bash"],
                              allowed_tools=["Read", "Edit", "Write", "Glob", "Grep", "Bash"], max_turns=30)
    await run_agent(cwd, opts)
    return show_acceptance(cwd)


# ---------------------------------------------------------------
# (B) ハーネス＋ループ
# ---------------------------------------------------------------
async def run_harnessed():
    title("(B) ハーネス＋ループ: フックで器を作り、受け入れテストが通るまで終わらせない")
    cwd = prepare("B_harness_loop")
    rounds = {"n": 0}

    async def guard(inp, tool_use_id, ctx):
        """ハーネス: ツール実行の直前に毎回呼ばれる。"""
        tool, args = inp["tool_name"], inp["tool_input"]
        path = str(args.get("file_path", "")).replace("\\", "/")
        reason = None
        if tool in ("Edit", "Write", "MultiEdit") and "/tests/" in path:
            reason = "tests/ は読み取り専用です。src/ の実装を直してください"
        if tool == "Bash" and args.get("command", "").strip() not in ("python tests/run_tests.py",):
            reason = "Bash で実行できるのは「python tests/run_tests.py」だけです"
        if reason:
            say(f"  ✋ harness: {tool} を拒否 → {reason}", "yellow", 0.6)
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                           "permissionDecision": "deny", "permissionDecisionReason": reason}}
        return {}

    async def stop_gate(inp, tool_use_id, ctx):
        """ループ: エージェントが終わろうとするたびに受け入れテストを流す。"""
        rounds["n"] += 1
        fails = acceptance(cwd)
        if not fails:
            say(f"  🔁 loop: 終了しようとした（{rounds['n']} 回目）→ 受け入れテスト ✅ 合格 → 終了を許可", "green", 0.8)
            return {}
        if rounds["n"] >= MAX_ROUNDS:
            say(f"  🔁 loop: {MAX_ROUNDS} 回目でも不合格 → 停止条件（回数上限）で終了し、人に引き継ぐ", "red", 0.8)
            return {}
        say(f"  🔁 loop: 終了しようとした（{rounds['n']} 回目）→ 受け入れテスト ✗ {len(fails)} 件不合格 → 続けさせる", "yellow", 0.6)
        for f in fails:
            say(f"           {f}", "yellow", 0.3)
        return {"decision": "block",
                "reason": "受け入れテストに不合格です。次の失敗をすべて直してください。\n" + "\n".join(fails)}

    opts = ClaudeAgentOptions(
        cwd=str(cwd), model=MODEL, permission_mode="acceptEdits", strict_mcp_config=True, load_timeout_ms=300_000,
        tools=["Read", "Edit", "Write", "Glob", "Grep", "Bash"],
        allowed_tools=["Read", "Edit", "Write", "Glob", "Grep", "Bash"], max_turns=40,
        hooks={"PreToolUse": [HookMatcher(matcher="Edit|Write|MultiEdit|Bash", hooks=[guard])],
               "Stop": [HookMatcher(hooks=[stop_gate])]},
    )
    say("  ハーネス: PreToolUse フック … tests/ は読み取り専用、Bash は「python tests/run_tests.py」だけ", "dim", 0.4)
    say(f"  ループ  : Stop フック … 終わろうとするたびに受け入れテスト。不合格なら理由を返して続けさせる（最大 {MAX_ROUNDS} 回）", "dim", 0.8)
    await run_agent(cwd, opts)
    return show_acceptance(cwd)


async def main():
    if not shutil.which("claude"):
        say("claude コマンドが見つかりません。Claude Code をインストールしてログインしてください。", "red")
        sys.exit(1)
    a = await run_plain()
    pause(1.0)
    b = await run_harnessed()
    say(f"\n  比較: ハーネス・ループなし = 受け入れ不合格 {len(a)} 件  /  ハーネス＋ループ = 不合格 {len(b)} 件", "bold", 0.8)
    say("\n💡 モデルの「終わりました」で止めず、外の検証（受け入れテスト）が通るまでループを回す。"
        "そのループは、やってはいけない近道を塞ぐハーネスの中で回す。Agent SDK ではどちらもフックで書ける。", "bold")


if __name__ == "__main__":
    anyio.run(main)
