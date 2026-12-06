"""
デモ06: Graph Engineering ― 並列実行と途中からの再開（約3〜4分）

商品企画のための調査を3つ（競合・価格・口コミ）行い、最後に要約する。
モデル呼び出しは1回 2 秒かかるものとして実際に待つ（--fast でも待つ。速さを比べるため）。
口コミ調査は「1回目だけ通信エラーで失敗する」設定にしてある。
  (A) グラフなし … 普通の関数を順番に呼ぶ。失敗したら最初からやり直す
  (B) グラフあり … LangGraph で3つを並列のノードにし、チェックポイント（途中経過の保存）を付ける
で、かかった時間とモデル呼び出し回数を比べる。

実行: .venv/Scripts/python demos/06-graph-parallel-resume/demo.py [--fast]   （LangGraph が必要）
API キー不要。
"""
import json
import operator
import sys
import time
from pathlib import Path
from typing import Annotated, TypedDict

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import say, title, pause  # noqa: E402

from langgraph.checkpoint.memory import InMemorySaver  # noqa: E402
from langgraph.graph import StateGraph, START, END  # noqa: E402

PROMPTS = json.loads((HERE / "prompts.json").read_text(encoding="utf-8"))
ANSWERS = json.loads((HERE / "fake_answers.json").read_text(encoding="utf-8"))
LATENCY = 2.0   # モデル1回の待ち時間（秒）


class FakeModel:
    """台本どおりに答える。口コミ調査だけ、1回目は通信エラーにする。"""
    def __init__(self):
        self.calls = []
        self.failed_once = False
        self.t0 = time.perf_counter()

    def invoke(self, task: str) -> str:
        start = time.perf_counter() - self.t0
        self.calls.append(task)
        time.sleep(LATENCY)
        if task == "reviews" and not self.failed_once:
            self.failed_once = True
            say(f"     [{start:4.1f}s → {time.perf_counter() - self.t0:4.1f}s] {task:<11} 💥 通信エラー", "red", 0.2)
            raise ConnectionError("口コミ調査: タイムアウト")
        say(f"     [{start:4.1f}s → {time.perf_counter() - self.t0:4.1f}s] {task:<11} ✓ {ANSWERS[task][:28]}", "dim", 0.2)
        return ANSWERS[task]


# ---------------------------------------------------------------
# (A) グラフなし
# ---------------------------------------------------------------
def pipeline(model):
    c = model.invoke("competitors")
    p = model.invoke("prices")
    r = model.invoke("reviews")
    return model.invoke("summary")


def run_without_graph():
    title("(A) グラフなし: 関数を順番に呼ぶ。失敗したら最初からやり直し")
    model = FakeModel()
    t0 = time.perf_counter()
    for attempt in (1, 2):
        say(f"  ▶ {attempt} 回目の実行", "bold", 0.3)
        try:
            summary = pipeline(model)
            break
        except ConnectionError as e:
            say(f"  ⛔ {e} → スクリプト全体が止まった。もう一度最初から実行する", "red", 0.8)
    took = time.perf_counter() - t0
    say(f"  要約: {summary}", "reset", 0.4)
    say(f"  かかった時間 {took:.1f} 秒 / モデル呼び出し {len(model.calls)} 回 "
        f"（競合 {model.calls.count('competitors')}・価格 {model.calls.count('prices')}・口コミ {model.calls.count('reviews')}）",
        "red", 1.0)
    say("  直列なので待ち時間が積み上がり、成功していた競合・価格の調査もやり直している", "red", 1.0)
    return took, len(model.calls)


# ---------------------------------------------------------------
# (B) グラフあり（LangGraph）
# ---------------------------------------------------------------
class ResearchState(TypedDict, total=False):
    results: Annotated[dict, operator.or_]   # 並列ノードの結果をマージする
    summary: str


def build(model):
    def make(task):
        def node(state):
            return {"results": {task: model.invoke(task)}}
        return node

    def summarize(state):
        return {"summary": model.invoke("summary")}

    g = StateGraph(ResearchState)
    for task in ("competitors", "prices", "reviews"):
        g.add_node(task, make(task))
        g.add_edge(START, task)             # START から3本 → 並列（fan-out）
        g.add_edge(task, "summarize")       # 3本が揃ったら要約（fan-in）
    g.add_node("summarize", summarize)
    g.add_edge("summarize", END)
    return g.compile(checkpointer=InMemorySaver())   # チェックポイント（途中経過の保存）


def run_with_graph():
    title("(B) グラフあり: 3つの調査を並列ノードに、チェックポイント付きで実行")
    model = FakeModel()
    app = build(model)
    say("  START ─┬─> competitors ─┐", "dim", 0.1)
    say("         ├─> prices      ─┼─> summarize ─> END", "dim", 0.1)
    say("         └─> reviews     ─┘", "dim", 0.6)
    config = {"configurable": {"thread_id": "research-001"}}
    model.t0 = time.perf_counter()
    t0 = time.perf_counter()
    say("  ▶ 1 回目の実行", "bold", 0.3)
    try:
        out = app.invoke({"results": {}}, config)
    except ConnectionError as e:
        say(f"  ⛔ {e} → 止まったが、途中経過はチェックポイントに保存されている", "yellow", 0.8)
        saved = app.get_state(config)
        say(f"     次に実行するノード: {list(saved.next)}", "cyan", 0.5)
        say("  ▶ 再開: app.invoke(None, config)  … 同じ thread_id を指定して続きから", "bold", 0.3)
        out = app.invoke(None, config)
    took = time.perf_counter() - t0
    say(f"  要約: {out['summary']}", "reset", 0.4)
    say(f"  かかった時間 {took:.1f} 秒 / モデル呼び出し {len(model.calls)} 回 "
        f"（競合 {model.calls.count('competitors')}・価格 {model.calls.count('prices')}・口コミ {model.calls.count('reviews')}）",
        "green", 1.0)
    say("  再開時に実行されたのは失敗した口コミ調査と要約だけ。成功した調査は保存済みの結果を使う", "green", 1.0)
    return took, len(model.calls)


if __name__ == "__main__":
    ta, ca = run_without_graph()
    pause(1.0)
    tb, cb = run_with_graph()
    say(f"\n  比較: グラフなし {ta:.1f} 秒・{ca} 回  →  グラフあり {tb:.1f} 秒・{cb} 回", "bold", 0.8)
    say("\n💡 処理をグラフにすると、依存関係のないノードは並列に動き（速い）、"
        "チェックポイントから失敗したところだけやり直せる（壊れても最初からにならない）。", "bold")
