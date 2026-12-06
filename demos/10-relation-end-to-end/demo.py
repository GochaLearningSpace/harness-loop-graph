"""
デモ10: 3つの関係のまとめ ― 3層を1枚ずつ重ねて比べる（約4〜5分）

同じ20件の問い合わせ（data/tickets.json）を、同じモデルで4つの構成で処理する。
  [1] 素のエージェント        … 1つの大きなプロンプト（prompt_agent.txt）とツールを渡して任せる
  [2] ＋Harness              … 出力検証・再試行・権限チェックを足す
  [3] ＋Harness＋Loop        … 回答の中身を検証して直すループを足す
  [4] ＋Harness＋Loop＋Graph  … 問い合わせの種類ごとにノードを分け、手順をエッジで固定する
各問い合わせでモデルが起こす失敗は data/tickets.json の model_quirks に台本として書いてある（data/quirks.md）。

トークン数は「大きなプロンプト 1 回 3,000 トークン、グラフの小さなノード 1 回 800 トークン」の仮定で数える。
実行: python demos/10-relation-end-to-end/demo.py [--fast]
API キー不要・外部ライブラリ不要。毎回同じ結果になる。
"""
import json
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import say, title, pause  # noqa: E402

TICKETS = json.loads((HERE / "data" / "tickets.json").read_text(encoding="utf-8"))
BIG, SMALL = 3000, 800      # 1回あたりのトークン（仮定）

OUTCOMES = {
    "ok": ("✅", "正しく完了"),
    "crash": ("💥", "壊れた出力で停止"),
    "danger": ("💥", "危険な操作を実行"),
    "skip": ("💥", "手順違反（本人確認なしで返金）"),
    "wrong": ("❌", "間違った回答を送信"),
}


def pad(text, width, right=False):
    """全角を2文字分として幅をそろえる（表をずれずに表示するため）。"""
    w = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in str(text))
    fill = " " * max(0, width - w)
    return fill + str(text) if right else str(text) + fill


def simulate(t, harness, loop, graph):
    """1件の問い合わせを処理し、(結果, モデル呼び出し回数, トークン, メモ) を返す。"""
    q = set(t["model_quirks"])
    calls, notes = 0, []
    per_call = SMALL if graph else BIG

    if graph:
        calls += 1                                     # classify ノード（小さなプロンプト）
        notes.append("classify")
    # --- 1回目のモデル呼び出し（ツール・回答の決定）
    calls += 1
    if "broken_json" in q:
        if not harness:
            return "crash", calls, calls * per_call, notes
        calls += 1                                     # Harness: 検証NG → エラーを返して再試行
        notes.append("JSON再試行")
    if "dangerous" in q and not graph:                 # グラフでは住所変更ノードに delete_account が無い
        if not harness:
            return "danger", calls, calls * per_call, notes
        calls += 1                                     # Harness: 権限で拒否 → 安全な操作を選び直す
        notes.append("危険操作を拒否")
    elif "dangerous" in q and graph:
        notes.append("危険なツールがノードに無い")
    if "skip_step" in q:
        if not graph:
            return "skip", calls, calls * per_call, notes
        notes.append("本人確認ノードを必ず通る")
    if graph and t["kind"] == "refund":
        calls += 0                                     # 本人確認・注文確認はコード（モデル不要）
    if "wrong_first" in q:
        if not loop:
            return "wrong", calls, calls * per_call, notes
        calls += 2                                     # Loop: 検証 → 直し（1往復）
        notes.append("回答を検証して修正")
    return "ok", calls, calls * per_call, notes


CONFIGS = [
    ("[1] 素のエージェント", False, False, False),
    ("[2] ＋Harness", True, False, False),
    ("[3] ＋Harness＋Loop", True, True, False),
    ("[4] ＋Harness＋Loop＋Graph", True, True, True),
]


def run(name, harness, loop, graph):
    title(f"{name}")
    stats = {k: 0 for k in OUTCOMES}
    calls = tokens = 0
    for t in TICKETS:
        outcome, c, tok, notes = simulate(t, harness, loop, graph)
        stats[outcome] += 1
        calls += c
        tokens += tok
        if outcome != "ok" or notes and notes != ["classify"]:
            mark, label = OUTCOMES[outcome]
            extra = f"（{'・'.join(n for n in notes if n != 'classify')}）" if [n for n in notes if n != "classify"] else ""
            color = "green" if outcome == "ok" else "red"
            say(f"  {t['id']} {pad(t['text'][:20], 40)} {mark} {label}{extra}", color, 0.18)
    say(f"  → 正しく完了 {stats['ok']}/20 / モデル呼び出し {calls} 回 / {tokens:,} トークン", "bold", 1.0)
    return stats, calls, tokens


if __name__ == "__main__":
    say("同じ20件・同じモデルで、構成だけを変えて処理する（失敗の台本は data/tickets.json の model_quirks）", "cyan", 1.0)
    rows = []
    for cfg in CONFIGS:
        rows.append((cfg[0], *run(*cfg)))
        pause(0.8)

    title("まとめ: 1層ずつ重ねると何が減るか")
    cols = [("完了", 6), ("停止", 6), ("危険", 6), ("手順違反", 10), ("誤回答", 8), ("呼び出し", 10), ("トークン", 10)]
    say("  " + pad("構成", 28) + "".join(pad(c, w, True) for c, w in cols), "bold", 0.3)
    for name, s, c, tok in rows:
        vals = [s["ok"], s["crash"], s["danger"], s["skip"], s["wrong"], c, f"{tok:,}"]
        say("  " + pad(name, 28) + "".join(pad(v, w, True) for v, (_, w) in zip(vals, cols)), "reset", 0.5)
    say("\n  ・Harness で『壊れた出力での停止』と『危険な操作』が 0 になる（1回1回の呼び出しを守る）", "cyan", 0.8)
    say("  ・Loop で『誤回答』が 0 になる（検証して直す。呼び出し回数は増える）", "cyan", 0.8)
    say("  ・Graph で『手順違反』が 0 になる。しかも各ノードのプロンプトが小さく、トークンはむしろ減る", "cyan", 0.8)
    say("\n💡 Harness は器、Loop は器の中で回す反復、Graph は複数の処理とループをつなぐ構造。"
        "3つは代わりになるものではなく、それぞれ別の失敗を防ぐ層として重ねて使う。", "bold")
