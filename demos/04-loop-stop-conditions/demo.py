"""
デモ04: Loop Engineering ― 停止条件のないループは止まらない（約3〜4分）

キャッチコピーを「文字数」と「必須キーワード」で検証しながら作り直すループ。
条件が矛盾している依頼（T2）を、同じモデル（台本どおりに答える FakeWriter）で
  (A) 停止条件なし … 合格するまで回す（デモでは 30 回で強制終了）
  (B) 停止条件あり … 成功 / 回数上限 / 停滞検知 / 予算上限 で止め、人に引き継ぐ
と動かし、回数・トークン・コストを比べる。

コストは「入力 $3 / 100万トークン、出力 $15 / 100万トークン」の仮の単価で計算する（実際の請求額ではない）。
実行: python demos/04-loop-stop-conditions/demo.py [--fast]
API キー不要・外部ライブラリ不要。毎回同じ結果になる。
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import say, title, pause  # noqa: E402

TASKS = {t["id"]: t for t in json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))}
PROMPT = (HERE / "prompt.txt").read_text(encoding="utf-8")
PRICE_IN, PRICE_OUT = 3 / 1_000_000, 15 / 1_000_000


class FakeWriter:
    """フィードバックに合わせて直そうとするが、矛盾した条件では2つの案を行き来する台本モデル。"""
    SCRIPT = {
        "T1": ["軽くて丈夫、毎日使える折りたたみ傘", "軽量・防水、毎日の相棒"],
        "T2": ["軽量・防水・日本製の大容量リュック", "軽量防水の日本製リュック", "軽量・防水・日本製・大容量・保証付き・撥水ファスナー"],
    }

    def __init__(self):
        self.calls = self.tokens_in = self.tokens_out = 0

    def write(self, task_id: str, prompt: str, i: int) -> str:
        self.calls += 1
        self.tokens_in += len(prompt) * 2           # 日本語 1 文字 ≒ 2 トークンとして概算
        out = self.SCRIPT[task_id]
        text = out[i] if i < len(out) else out[1 + (i - 1) % 2]   # 3回目以降は2案を交互に出す
        self.tokens_out += len(text) * 2 + 150      # 出力＋考える分
        return text

    @property
    def cost(self) -> float:
        return self.tokens_in * PRICE_IN + self.tokens_out * PRICE_OUT


def verify(task, text):
    """検証器: 文字数とキーワード。失敗理由のリストと、点数（満たした条件の数）を返す。"""
    fails = []
    if len(text) > task["max_chars"]:
        fails.append(f"{len(text)} 文字（上限 {task['max_chars']}）")
    missing = [k for k in task["keywords"] if k not in text]
    if missing:
        fails.append(f"キーワード不足: {'・'.join(missing)}")
    score = (len(text) <= task["max_chars"]) + (len(task["keywords"]) - len(missing)) / len(task["keywords"])
    return fails, round(score, 2)


def build_prompt(task, history):
    fb = ""
    if history:
        fb = "これまでの案と、検証で不合格になった理由:\n" + "\n".join(f"- 「{t}」→ {', '.join(f)}" for t, f in history)
    return (PROMPT.replace("{name}", task["name"]).replace("{max_chars}", str(task["max_chars"]))
            .replace("{keywords}", "、".join(task["keywords"])).replace("{feedback}", fb))


# ---------------------------------------------------------------
# (A) 停止条件なし
# ---------------------------------------------------------------
def run_without_stop(task, safety_cap=30):
    title(f"(A) 停止条件なし: 合格するまで回す ― {task['id']} {task['name']}")
    say(f"  条件: {task['max_chars']} 文字以内 / キーワード {len(task['keywords'])} 個 … {task['note']}", "dim", 0.8)
    model, history, i = FakeWriter(), [], 0
    while True:                                   # ← 止まる条件は「合格」だけ
        text = model.write(task["id"], build_prompt(task, history), i)
        fails, _ = verify(task, text)
        i += 1
        if i <= 6 or i % 6 == 0:
            say(f"  iter {i:>2}: 「{text}」 ✗ {', '.join(fails)}", "yellow", 0.35)
            say(f"           累計 {model.tokens_in + model.tokens_out:>7,} トークン / ${model.cost:.3f}", "dim", 0.25)
        elif i == 7:
            say("   …（同じ2案を行ったり来たり。表示を省略）…", "dim", 0.4)
        if not fails:
            break
        history.append((text, fails))
        if i >= safety_cap:                       # デモ用の安全装置（本来のループには無い）
            say(f"\n  ⛔ デモ用の安全装置で {safety_cap} 回目に強制終了（本来のループは止まらない）", "red", 0.8)
            break
    say(f"  結果: 合格なし / モデル呼び出し {model.calls} 回 / "
        f"{model.tokens_in + model.tokens_out:,} トークン / ${model.cost:.3f}", "red", 0.8)
    say("  失敗の履歴をプロンプトに足し続けるので、1回あたりのコストも増えていく", "red", 1.0)
    return model


# ---------------------------------------------------------------
# (B) 停止条件あり
# ---------------------------------------------------------------
MAX_ITERS = 8          # 停止条件②: 回数上限
MAX_COST = 0.05        # 停止条件④: 予算上限（ドル）
STALL_LIMIT = 2        # 停止条件③: 点数が上がらない回数 / 同じ案の再提出


def run_with_stop(task):
    title(f"(B) 停止条件あり ― {task['id']} {task['name']}")
    say(f"  条件: {task['max_chars']} 文字以内 / キーワード {len(task['keywords'])} 個 … {task['note']}", "dim", 0.6)
    say(f"  停止条件: ①合格 ②{MAX_ITERS} 回まで ③停滞（点数が {STALL_LIMIT} 回上がらない・同じ案の再提出） ④予算 ${MAX_COST}", "dim", 0.8)
    model, history, best, stall, seen = FakeWriter(), [], (None, -1), 0, set()
    reason = None
    for i in range(MAX_ITERS):
        text = model.write(task["id"], build_prompt(task, history), i)
        fails, score = verify(task, text)
        say(f"  iter {i + 1}: 「{text}」 点数 {score}", "reset", 0.4)
        if not fails:
            say(f"          ✅ 合格 → 停止条件①（成功）で終了  ${model.cost:.3f}", "green", 0.8)
            return
        say(f"          ✗ {', '.join(fails)}", "yellow", 0.4)
        if text in seen:
            reason = "③ 停滞: 前に出した案をもう一度出した（行ったり来たり）"
        elif score <= best[1]:
            stall += 1
            if stall >= STALL_LIMIT:
                reason = f"③ 停滞: 点数が {STALL_LIMIT} 回続けて上がらない"
        else:
            best, stall = (text, score), 0
        if model.cost > MAX_COST:
            reason = f"④ 予算上限 ${MAX_COST} を超えた"
        seen.add(text)
        history.append((text, fails))
        if reason:
            break
    else:
        reason = f"② 回数上限 {MAX_ITERS} 回"
    say(f"\n  ⛔ 停止: {reason}", "red", 0.8)
    say(f"     モデル呼び出し {model.calls} 回 / {model.tokens_in + model.tokens_out:,} トークン / ${model.cost:.3f}", "cyan", 0.6)
    say("  📨 人への引き継ぎメモ（エスカレーション）", "bold", 0.5)
    say(f"     ・いちばん良かった案: 「{best[0]}」（点数 {best[1]}）", "reset", 0.4)
    kw = sum(len(k) for k in task["keywords"])
    say(f"     ・キーワードだけで {kw} 文字。{task['max_chars']} 文字以内には入らない → 条件の見直しが必要", "reset", 0.4)
    say("     ・お願い: 文字数を増やすか、キーワードを減らすかを決めてください", "reset", 0.8)


if __name__ == "__main__":
    a = run_without_stop(TASKS["T2"])
    pause(1.0)
    run_with_stop(TASKS["T1"])
    pause(0.6)
    run_with_stop(TASKS["T2"])
    say("\n💡 ループ設計の本体は『止め方』。成功・回数・停滞・予算の停止条件と、"
        "止まったときに人へ渡す情報がないと、無理な依頼でコストだけが増え続ける。", "bold")
