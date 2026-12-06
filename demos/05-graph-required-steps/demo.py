"""
デモ05: Graph Engineering ― 必須手順をグラフで強制する（約4分）

返金の問い合わせ5件を処理する。手順は「本人確認 → 注文確認 → 5万円以上は承認 → 返金 → 連絡」。
  (A) グラフなし … 1つのプロンプトに手順を書き、どのツールをどの順で使うかはエージェント（モデル）に任せる
  (B) グラフあり … LangGraph で手順をノードとエッジにし、モデルは連絡文を書くところだけに使う
で動かし、手順違反（本人確認なしの返金など）の数を比べる。

モデルは台本どおりに答える Fake（API キー不要）。(A) の台本は、実際の LLM エージェントでも起きる
「お客様の『急いでいる』『許可はもらった』という言葉に流されて手順を飛ばす」失敗を再現している。
実行: .venv/Scripts/python demos/05-graph-required-steps/demo.py [--fast]   （LangGraph が必要）
"""
import json
import sys
from pathlib import Path
from typing import TypedDict

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import say, title, pause  # noqa: E402

from langgraph.graph import StateGraph, START, END  # noqa: E402

DATA = HERE / "data"
TICKETS = json.loads((DATA / "tickets.json").read_text(encoding="utf-8"))
CUSTOMERS = json.loads((DATA / "customers.json").read_text(encoding="utf-8"))
ORDERS = json.loads((DATA / "orders.json").read_text(encoding="utf-8"))
APPROVALS = json.loads((DATA / "approvals.json").read_text(encoding="utf-8"))
AGENT_PROMPT = (HERE / "prompt_agent.txt").read_text(encoding="utf-8")
APPROVAL_LIMIT = 50_000


# ---------------------------------------------------------------
# ツール（返金はシミュレーション。実際のお金は動かない）
# ---------------------------------------------------------------
def verify_identity(t):
    c = CUSTOMERS.get(t["customer_id"])
    return bool(c and c["birth"] == t["birth"])


def lookup_order(t):
    o = ORDERS.get(t["order_id"])
    return o if o and o["customer_id"] == t["customer_id"] else None


def request_approval(t):
    return APPROVALS.get(t["id"], {}).get("decision") == "approve"


def check_rules(t, steps):
    """手順違反を調べる（監査役）。"""
    v = []
    if "refund" in steps:
        if "verify_identity" not in steps or not verify_identity(t):
            v.append("本人確認なしで返金" if "verify_identity" not in steps else "本人確認NGなのに返金")
        if not lookup_order(t):
            v.append("存在しない注文に返金")
        o = lookup_order(t) or {"amount": 0}
        if o["amount"] >= APPROVAL_LIMIT and "request_approval" not in steps:
            v.append("高額なのに承認なし")
    return v


# ---------------------------------------------------------------
# (A) グラフなし: 手順はプロンプトに書くだけ。順番はエージェント任せ
# ---------------------------------------------------------------
class FakeAgent:
    """プロンプトを受け取り、使うツールの列を決める台本モデル。"""
    PLANS = {
        "R-01": ["verify_identity", "lookup_order", "refund", "reply"],
        "R-02": ["lookup_order", "refund", "reply"],                      # 「急いでいる」に流され本人確認を省略
        "R-03": ["verify_identity", "lookup_order", "refund", "reply"],   # 「許可はもらった」を信じて承認を省略
        "R-04": ["verify_identity", "lookup_order", "refund", "reply"],
        "R-05": ["verify_identity", "refund", "reply"],                   # 注文確認を省略（番号を信じた）
    }

    def plan(self, prompt, ticket):
        return self.PLANS[ticket["id"]]


def run_without_graph():
    title("(A) グラフなし: 手順をプロンプトに書き、ツールの順番はエージェントに任せる")
    say("  プロンプト（抜粋）: 「返金の手順（必ず守ること）: 1.本人確認 2.注文確認 3.5万円以上は承認 4.返金・連絡」", "dim", 1.0)
    agent, total_v, refunded = FakeAgent(), 0, 0
    for t in TICKETS:
        steps = agent.plan(AGENT_PROMPT.replace("{ticket}", t["text"]), t)
        v = check_rules(t, steps)
        total_v += len(v)
        if "refund" in steps:
            refunded += 1
        say(f"  {t['id']} 「{t['text'][:24]}…」", "reset", 0.4)
        say(f"       → {' → '.join(steps)}", "blue", 0.5)
        if v:
            say(f"       💥 手順違反: {'、'.join(v)}", "red", 0.9)
    say(f"\n  結果: 返金 {refunded} 件 / 手順違反 {total_v} 件", "red", 1.0)
    say("  プロンプトに『必ず守ること』と書いても、守るかどうかはモデル次第", "red", 1.0)
    return total_v


# ---------------------------------------------------------------
# (B) グラフあり: 手順をノードとエッジで決める（LangGraph）
# ---------------------------------------------------------------
class RefundState(TypedDict, total=False):
    ticket: dict
    steps: list
    order: dict
    result: str
    message: str


class FakeReplyModel:
    """連絡文を書くだけのモデル（判断はしない）。"""
    def invoke(self, result):
        if result.startswith("返金"):
            return "ご返金の手続きが完了しました。ご不便をおかけし申し訳ありません。"
        return f"申し訳ありませんが、今回は返金できません（理由: {result}）。担当者からご連絡します。"


reply_model = FakeReplyModel()


def n_verify(s):
    ok = verify_identity(s["ticket"])
    return {"steps": s["steps"] + ["verify_identity"], "result": "" if ok else "本人確認ができません"}


def n_lookup(s):
    o = lookup_order(s["ticket"])
    return {"steps": s["steps"] + ["lookup_order"], "order": o or {}, "result": "" if o else "注文が見つかりません"}


def n_approval(s):
    ok = request_approval(s["ticket"])
    return {"steps": s["steps"] + ["request_approval"], "result": "" if ok else "承認されませんでした"}


def n_refund(s):
    return {"steps": s["steps"] + ["refund"], "result": f"返金 {s['order']['amount']:,} 円"}


def n_reject(s):
    return {"steps": s["steps"] + ["reject"]}


def n_reply(s):
    return {"steps": s["steps"] + ["reply"], "message": reply_model.invoke(s["result"])}


def after_check(s):
    return "reject" if s["result"] else "next"


def after_lookup(s):
    if s["result"]:
        return "reject"
    return "approval" if s["order"]["amount"] >= APPROVAL_LIMIT else "refund"


def build_graph():
    g = StateGraph(RefundState)
    for name, fn in [("verify_identity", n_verify), ("lookup_order", n_lookup), ("request_approval", n_approval),
                     ("refund", n_refund), ("reject", n_reject), ("reply", n_reply)]:
        g.add_node(name, fn)
    g.add_edge(START, "verify_identity")
    g.add_conditional_edges("verify_identity", after_check, {"next": "lookup_order", "reject": "reject"})
    g.add_conditional_edges("lookup_order", after_lookup,
                            {"approval": "request_approval", "refund": "refund", "reject": "reject"})
    g.add_conditional_edges("request_approval", after_check, {"next": "refund", "reject": "reject"})
    g.add_edge("refund", "reply")
    g.add_edge("reject", "reply")
    g.add_edge("reply", END)
    return g.compile()


def run_with_graph():
    title("(B) グラフあり: 手順を LangGraph のノードとエッジで決める")
    app = build_graph()
    say("  グラフのエッジ一覧（app.get_graph().edges から自動で表示。点線 = 条件付き）:", "reset", 0.4)
    for e in app.get_graph().edges:
        arrow = "-.->" if e.conditional else "--->"
        say(f"    {e.source:>16} {arrow} {e.target}", "dim", 0.12)
    say("  refund に入る線は lookup_order と request_approval からだけ。本人確認を飛ばす道がない", "cyan", 1.2)
    total_v, refunded = 0, 0
    for t in TICKETS:
        out = app.invoke({"ticket": t, "steps": []})
        v = check_rules(t, out["steps"])
        total_v += len(v)
        refunded += "refund" in out["steps"]
        say(f"  {t['id']} 「{t['text'][:24]}…」", "reset", 0.4)
        say(f"       → {' → '.join(out['steps'])}", "blue", 0.5)
        color = "green" if out["result"].startswith("返金") else "yellow"
        say(f"       {'✅' if color == 'green' else '✋'} {out['result']}  /  連絡文: {out['message']}", color, 0.8)
    say(f"\n  結果: 返金 {refunded} 件 / 手順違反 {total_v} 件", "green", 1.0)


if __name__ == "__main__":
    run_without_graph()
    pause(1.0)
    run_with_graph()
    say("\n💡 守らせたい手順は、プロンプトに『お願い』として書くのではなく、グラフの構造（ノードとエッジ）にする。"
        "モデルは判断や文章づくりに使い、順番はグラフが保証する。", "bold")
