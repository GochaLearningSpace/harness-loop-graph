"""
デモ03: Loop Engineering ― 検証器とフィードバックのループ（約3〜4分）

仕様（spec.md）どおりの送料計算関数を作らせる。同じモデル（台本どおりに答える FakeCoder）を
  (A) 一発回答   … 1回書かせて「できました」を信じる
  (B) ループ     … テスト（tests.py）で検証 → 失敗内容を次の入力に戻す → 全件合格で止まる
で動かし、結果を比べる。

実行: python demos/03-loop-verifier-feedback/demo.py [--fast]
API キー不要・外部ライブラリ不要。毎回同じ結果になる。
"""
import difflib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from _common import say, title, pause  # noqa: E402
import tests  # noqa: E402

SPEC = (HERE / "spec.md").read_text(encoding="utf-8")
PROMPT = (HERE / "prompt.txt").read_text(encoding="utf-8")

V1 = '''import math

def shipping_fee(weight_kg, prefecture, order_total, member):
    fee = 600
    if weight_kg > 2:
        fee += int(weight_kg - 2) * 200
    if prefecture in ("北海道", "沖縄県"):
        fee += 500
    return fee'''

V2 = '''import math

def shipping_fee(weight_kg, prefecture, order_total, member):
    if member or order_total >= 5000:
        return 0
    fee = 600
    if weight_kg > 2:
        fee += int(weight_kg - 2) * 200
    if prefecture in ("北海道", "沖縄県"):
        fee += 500
    return fee'''

V3 = '''import math

def shipping_fee(weight_kg, prefecture, order_total, member):
    if member and order_total >= 5000:
        return 0
    fee = 600
    if weight_kg > 2:
        fee += math.ceil(weight_kg - 2) * 200
    if prefecture in ("北海道", "沖縄県"):
        fee += 500
    return fee'''


class FakeCoder:
    """LLM がよくやる「一部だけ直す」「直したつもりで別の所を壊す」を台本にしたモデル。"""
    def __init__(self):
        self.calls = 0

    def write(self, prompt: str) -> tuple[str, str]:
        self.calls += 1
        if "会員の送料無料" in prompt and "端数の切り上げ" in prompt and "会員でなければ有料" not in prompt:
            return V2, "会員の送料無料を追加しました。"
        if "会員でなければ有料" in prompt:
            return V3, "会員の条件を and に直し、端数を切り上げにしました。"
        return V1, "仕様どおりに実装しました。テストも問題ありません。"


def load(code: str):
    ns = {}
    exec(code, ns)
    return ns["shipping_fee"]


def show_code(code: str, prev: str | None = None):
    if prev is None:
        for line in code.splitlines():
            say(f"    │ {line}", "dim", 0.08)
        return
    for line in difflib.unified_diff(prev.splitlines(), code.splitlines(), lineterm="", n=0):
        if line.startswith(("---", "+++", "@@")):
            continue
        color = "green" if line.startswith("+") else "red"
        say(f"    │ {line}", color, 0.2)


def single_shot():
    title("(A) 一発回答: 1回書かせて、モデルの「できました」を信じる")
    coder = FakeCoder()
    code, note = coder.write(PROMPT.replace("{spec}", SPEC).replace("{feedback}", ""))
    show_code(code)
    say(f"  model > 「{note}」", "cyan", 1.0)
    say("  → そのままリリース。…後日、テストを流してみると", "reset", 0.8)
    fails = tests.run(load(code))
    say(f"  ❌ {len(tests.CASES) - len(fails)}/{len(tests.CASES)} 合格。失敗:", "red", 0.6)
    for f in fails:
        say(f"     - {f}", "red", 0.4)
    say("  モデルの自己申告は『検証』ではない。会員のお客様から送料を取ってしまう", "red", 1.0)


def agent_loop(max_iters: int = 5):
    title("(B) ループ: 書く → テストで検証 → 失敗内容を戻す → 全件合格で停止")
    coder, feedback, prev = FakeCoder(), "", None
    history = []
    for i in range(1, max_iters + 1):
        say(f"\n── iteration {i}/{max_iters} ──", "magenta", 0.3)
        prompt = PROMPT.replace("{spec}", SPEC).replace("{feedback}", feedback)
        code, note = coder.write(prompt)                                     # 書く（Act）
        say(f"  act    : model > 「{note}」", "blue", 0.4)
        show_code(code, prev)
        fails = tests.run(load(code))                                        # 検証（Verify）
        passed = len(tests.CASES) - len(fails)
        history.append(passed)
        say(f"  verify : テスト {passed}/{len(tests.CASES)} 合格", "green" if not fails else "yellow", 0.6)
        if not fails:                                                        # 停止条件: 成功
            say("  stop   : ✅ 全件合格 → ループ終了", "green", 0.8)
            break
        for f in fails:
            say(f"           ✗ {f}", "yellow", 0.3)
        feedback = "前回のコードはテストに失敗しました。\n" + "\n".join(fails)  # フィードバック
        say("  feedback: 失敗したテストの内容を、そのまま次のプロンプトに追加", "cyan", 0.6)
        prev = code
    say(f"\n  合格数の推移: {' → '.join(f'{h}/{len(tests.CASES)}' for h in history)}"
        f"（モデル呼び出し {coder.calls} 回）", "bold", 0.8)
    say("  iteration 2 で一度『直したつもりで別の所を壊した』のも、検証器が捕まえている", "cyan", 1.0)


if __name__ == "__main__":
    single_shot()
    pause(1.0)
    agent_loop()
    say("\n💡 ループの品質は『検証器』で決まる。モデルの自己申告ではなく、外の検証結果を"
        "フィードバックとして戻すから、一部だけ直す・別の所を壊すといった失敗も収束する。", "bold")
