"""
デモ08: Graph × Loop ― グラフが複数のループと役割をつなぐ（約4分）

架空の新サービスの社内告知文を作る。満たすべき条件は2種類:
  ・事実（価格・開始日・キャンペーン条件が資料どおり）
  ・表現（禁止表現「絶対」「業界No.1」「必ず」を使わない）
同じモデル（台本どおりに書く FakeWriter）で
  (A) 大きなループ1本 … 1人の作成役が、事実の指摘も表現の指摘も受けて「全文を書き直す」を繰り返す
  (B) グラフ          … Loop A（作成 ⇄ 事実確認）と Loop B（表現審査 ⇄ 部分編集）を LangGraph でつなぎ、
                        審査で事実の不足が見つかったら Loop A へ戻す
で動かし、収束するか・モデル呼び出し回数を比べる。

実行: .venv/Scripts/python demos/08-relation-graph-connects-loops/demo.py [--fast]   （LangGraph が必要）
API キー不要。
"""
import json
import sys
from pathlib import Path
from typing import TypedDict

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import say, title, pause  # noqa: E402

from langgraph.graph import StateGraph, START, END  # noqa: E402

BRIEF = json.loads((HERE / "brief.json").read_text(encoding="utf-8"))
F = BRIEF["facts"]

# 作成役が全文を書くときの台本（実際の LLM でも起きる「書き直すたびに前の修正が消える」を再現）
DRAFT_OLD_PRICE_STRONG = f"新サービス「クイック経費」が{F['start']}に始まります。月額980円で、絶対に経費精算が楽になります。業界No.1の使いやすさです。"
DRAFT_NEW_PRICE_STRONG = f"新サービス「クイック経費」が{F['start']}に始まります。{F['price']}で、絶対に経費精算が楽になります。業界No.1の使いやすさです。"
DRAFT_OLD_PRICE_SOFT = f"新サービス「クイック経費」が{F['start']}に始まります。月額980円で、経費精算がぐっと楽になります。"


class FakeWriter:
    def __init__(self):
        self.calls = 0

    def write(self, feedback: str = "") -> str:
        """作成役: 資料と直前の指摘だけを見て、全文を書き直す。"""
        self.calls += 1
        if "価格" in feedback:
            return DRAFT_NEW_PRICE_STRONG          # 価格は直るが、いつもの強い表現が戻る
        if "表現" in feedback:
            return DRAFT_OLD_PRICE_SOFT            # 表現は直るが、資料の古いメモの価格に戻る
        return DRAFT_OLD_PRICE_STRONG

    def add(self, text: str, point: str) -> str:
        """作成役（グラフ版）: 今の文章を残したまま、指摘された事実を1文足す。"""
        self.calls += 1
        return text + f"{F['deadline']}です。"

    def edit(self, text: str, issues: list) -> str:
        """編集役: 指摘された箇所だけを書き換える（それ以外は残す）。"""
        self.calls += 1
        text = text.replace("絶対に", "").replace("業界No.1の使いやすさです。", "画面は直感的に使えます。")
        return text


def fact_check(text):
    """事実確認（検証器）: 資料の facts と照合する。"""
    issues = []
    if F["price"] not in text:
        issues.append(f"事実: 価格が資料（{F['price']}）と違う")
    if F["start"] not in text:
        issues.append("事実: 開始日がない")
    return issues


def review(text):
    """表現審査（検証器）: 禁止表現と、読み手に必要な情報の欠け。"""
    issues = [f"表現: 「{w}」は禁止表現" for w in BRIEF["banned"] if w in text]
    if "初月無料" not in text:
        issues.append("事実: キャンペーン条件（初月無料の締切）の記載がない")
    return issues


def show_text(text):
    say(f"           📝 {text}", "dim", 0.5)


# ---------------------------------------------------------------
# (A) 大きなループ1本
# ---------------------------------------------------------------
def run_one_big_loop(max_iters=6):
    title("(A) 大きなループ1本: 作成役が指摘を受けて全文を書き直す（上限 6 回）")
    w = FakeWriter()
    text = w.write()
    for i in range(1, max_iters + 1):
        issues = fact_check(text) + review(text)
        say(f"  iter {i}: 指摘 {len(issues)} 件  {' / '.join(issues)}", "yellow" if issues else "green", 0.5)
        if not issues:
            say("  ✅ 完成", "green")
            return
        feedback = issues[0]          # 1つの文脈で回すので、直前の・目立つ指摘に引っぱられる
        text = w.write(feedback)
        say(f"         → 書き直し（『{feedback.split(':')[1].strip()[:18]}』を直した）", "blue", 0.3)
        show_text(text)
    say(f"\n  ⛔ 上限 {max_iters} 回に到達。価格を直すと表現が戻り、表現を直すと価格が戻る（行ったり来たり）", "red", 1.0)
    say(f"     キャンペーン条件は一度も入らなかった。モデル呼び出し {w.calls} 回", "red", 1.0)
    return w.calls


# ---------------------------------------------------------------
# (B) グラフ: Loop A と Loop B をつなぐ
# ---------------------------------------------------------------
class S(TypedDict, total=False):
    text: str
    fact_issues: list
    expr_issues: list
    points: list          # 審査から作成ループへ戻す事実の指摘
    a_iters: int
    b_iters: int


W = FakeWriter()


def a_write(s):
    if s.get("points"):
        text = W.add(s["text"], s["points"][0])
        say(f"  [Loop A] write    : 審査から戻ってきた指摘を足す → 「{s['points'][0].split(':')[1].strip()}」", "blue", 0.4)
    elif s.get("fact_issues"):
        text = W.write(s["fact_issues"][0])
        say(f"  [Loop A] write    : 事実の指摘を受けて書き直し", "blue", 0.4)
    else:
        text = W.write()
        say("  [Loop A] write    : 初稿を書く", "blue", 0.4)
    show_text(text)
    return {"text": text, "points": [], "a_iters": s.get("a_iters", 0) + 1}


def a_check(s):
    issues = fact_check(s["text"])
    say(f"  [Loop A] factcheck: {'✅ OK' if not issues else '✗ ' + ' / '.join(issues)}", "green" if not issues else "yellow", 0.5)
    return {"fact_issues": issues}


def a_route(s):
    if not s["fact_issues"]:
        return "done"
    return "stop" if s["a_iters"] >= 3 else "retry"        # Loop A の停止条件: 3 回


def b_review(s):
    issues = review(s["text"])
    expr = [x for x in issues if x.startswith("表現")]
    facts = [x for x in issues if x.startswith("事実")]
    say(f"  [Loop B] review   : 表現 {len(expr)} 件 / 事実 {len(facts)} 件  {' / '.join(issues) if issues else '✅ OK'}",
        "yellow" if issues else "green", 0.6)
    return {"expr_issues": expr, "points": facts}


def b_edit(s):
    text = W.edit(s["text"], s["expr_issues"])
    say("  [Loop B] edit     : 指摘された表現の箇所だけ書き換え（他の文は残す）", "blue", 0.4)
    show_text(text)
    return {"text": text, "b_iters": s.get("b_iters", 0) + 1}


def b_route(s):
    if s["expr_issues"]:
        return "stop" if s.get("b_iters", 0) >= 3 else "edit"    # Loop B の停止条件: 3 回
    return "done"


def build():
    la = StateGraph(S)                                   # Loop A: 作成 ⇄ 事実確認
    la.add_node("write", a_write)
    la.add_node("factcheck", a_check)
    la.add_edge(START, "write")
    la.add_edge("write", "factcheck")
    la.add_conditional_edges("factcheck", a_route, {"retry": "write", "done": END, "stop": END})

    lb = StateGraph(S)                                   # Loop B: 表現審査 ⇄ 部分編集
    lb.add_node("review", b_review)
    lb.add_node("edit", b_edit)
    lb.add_edge(START, "review")
    lb.add_conditional_edges("review", b_route, {"edit": "edit", "done": END, "stop": END})
    lb.add_edge("edit", "review")

    g = StateGraph(S)                                    # 親グラフ: 2つのループをつなぐ
    g.add_node("loop_a", la.compile())
    g.add_node("loop_b", lb.compile())
    g.add_node("publish", lambda s: say(f"  [publish]         ✅ 公開 → {s['text']}", "green", 0.8) or {})
    g.add_edge(START, "loop_a")
    g.add_edge("loop_a", "loop_b")
    g.add_conditional_edges("loop_b", lambda s: "loop_a" if s.get("points") else "publish",
                            {"loop_a": "loop_a", "publish": "publish"})
    g.add_edge("publish", END)
    return g.compile()


def run_graph():
    title("(B) グラフ: Loop A（作成⇄事実確認）と Loop B（表現審査⇄部分編集）をつなぐ")
    say("  START → [Loop A: write ⇄ factcheck] → [Loop B: review ⇄ edit] ─(事実の不足)→ Loop A へ戻る", "dim", 0.3)
    say("                                                           └─(問題なし)→ publish → END", "dim", 0.8)
    app = build()
    app.invoke({"text": "", "fact_issues": [], "expr_issues": [], "points": []}, {"recursion_limit": 40})
    say(f"\n  ✅ 収束。モデル呼び出し {W.calls} 回。Loop A・Loop B はそれぞれ自分の検証器と停止条件（3 回）を持つ", "green", 1.0)
    return W.calls


if __name__ == "__main__":
    ca = run_one_big_loop()
    pause(1.0)
    cb = run_graph()
    say(f"\n  比較: 大きなループ1本 = 未完成・{ca} 回  /  グラフ = 完成・{cb} 回", "bold", 0.8)
    say("\n💡 役割ごとに小さなループ（自分の検証器と停止条件つき）に分け、グラフでつなぐ。"
        "どの指摘をどのループに戻すかをエッジで決めると、前の修正を壊さずに収束する。", "bold")
