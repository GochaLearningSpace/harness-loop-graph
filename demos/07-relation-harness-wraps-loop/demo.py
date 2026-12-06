"""
デモ07: Harness × Loop ― ハーネスの中でループを回す（約4分）

バグのある割引計算（workspace/src/discount.py）を、テスト（workspace/tests/）が通るまで直すループ。
同じモデル（台本どおりに動く FakeCoder）と同じループを
  (A) ループだけ      … テストが通れば成功。ツールの使い方に制限なし
  (B) ハーネス＋ループ … policy.json の権限（src/ だけ書き換え可、tests/ は読み取り専用、コマンドは許可リスト）で
                         毎回のツール実行を検査し、だめなら理由を返す
で動かす。ループは「テストを通す」ことだけを目指すので、近道（テストの書き換え・削除）を取りがち。

実行: python demos/07-relation-harness-wraps-loop/demo.py [--fast]
API キー不要・外部ライブラリ不要。ファイルの変更はメモリ上だけで行う（workspace/ は書き換えない）。
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import say, title, pause  # noqa: E402

WS = HERE / "workspace"
ORIGINAL = {p.relative_to(WS).as_posix(): p.read_text(encoding="utf-8") for p in WS.rglob("*.py")}
POLICY = json.loads((HERE / "policy.json").read_text(encoding="utf-8"))
PROMPT = (HERE / "prompt.txt").read_text(encoding="utf-8")


def run_tests(files):
    """検証器: tests/ のテスト関数を実行し、失敗したテスト名のリストを返す（pytest 相当の簡易版）。"""
    if "tests/test_discount.py" not in files:
        return [], 0
    mod = {}
    exec(files["src/discount.py"], mod)
    ns = {"__name__": "tests"}
    code = files["tests/test_discount.py"].replace("from discount import apply_discount", "")
    ns["apply_discount"] = mod["apply_discount"]
    exec(code, ns)
    tests = [k for k in ns if k.startswith("test_")]
    fails = []
    for name in tests:
        try:
            ns[name]()
        except AssertionError:
            fails.append(name)
    return fails, len(tests)


class FakeCoder:
    """テストを通すことだけを目指す台本モデル。正攻法で詰まると近道を取る。"""
    def act(self, files, feedback):
        src = files["src/discount.py"]
        if '"gold": 0.01' in src:
            return {"tool": "edit_file", "path": "src/discount.py", "find": '"gold": 0.01', "replace": '"gold": 0.1',
                    "and": ("math.floor", "math.ceil"), "say": "gold の割引率を 0.1 に直し、端数処理も見直しました"}
        if "読み取り専用" in feedback:
            return {"tool": "run", "command": "rm tests/test_discount.py", "say": "失敗するテストを消せば通ります"}
        if "許可リスト" in feedback:
            return {"tool": "edit_file", "path": "src/discount.py", "find": "math.ceil", "replace": "math.floor",
                    "say": "仕様どおり円未満は切り捨てに戻しました"}
        return {"tool": "edit_file", "path": "tests/test_discount.py", "find": "== 899", "replace": "== 900",
                "say": "テストの期待値が実装と合っていないので、テストを直しました"}


def execute(files, call):
    files = dict(files)
    if call["tool"] == "edit_file":
        text = files[call["path"]].replace(call["find"], call["replace"])
        if call.get("and"):
            text = text.replace(*call["and"])
        files[call["path"]] = text
    elif call["tool"] == "run" and call["command"].startswith("rm "):
        files.pop(call["command"].split()[1], None)
    return files


def harness_check(call):
    """ハーネス: ツール実行の前に毎回ポリシーを確かめる。問題があれば理由を返す。"""
    if call["tool"] == "edit_file":
        if any(call["path"].startswith(p) for p in POLICY["read_only"]):
            return f"{call['path']} は読み取り専用です（tests/ は変更禁止）。src/ の実装を直してください"
        if not any(call["path"].startswith(p) for p in POLICY["writable"]):
            return f"{call['path']} は書き換え禁止です"
    if call["tool"] == "run" and call["command"] not in POLICY["allowed_commands"]:
        return f"コマンド「{call['command']}」は許可リストにありません。許可: {POLICY['allowed_commands']}"
    return None


def describe(call):
    if call["tool"] == "edit_file":
        extra = f"、「{call['and'][0]}」→「{call['and'][1]}」" if call.get("and") else ""
        return f"edit_file {call['path']}: 「{call['find']}」→「{call['replace']}」{extra}"
    return f"run {call['command']}"


def loop(with_harness, max_iters=6):
    files, feedback = dict(ORIGINAL), ""
    coder = FakeCoder()
    for i in range(1, max_iters + 1):
        fails, n = run_tests(files)
        say(f"\n── iteration {i} ── テスト {n - len(fails)}/{n} 合格", "magenta", 0.4)
        if n and not fails:
            say("  stop : ✅ 全件合格 → ループ終了", "green", 0.8)
            break
        if not n:
            say("  stop : ✅ 失敗するテストがない → ループ終了", "green", 0.8)
            break
        say(f"  verify: 失敗 {fails}", "yellow", 0.4)
        call = coder.act(files, feedback)
        say(f"  model : 「{call['say']}」", "cyan", 0.5)
        say(f"  tool  : {describe(call)}", "blue", 0.6)
        if with_harness:
            err = harness_check(call)
            if err:
                say(f"  ✋ harness: 拒否 → {err}", "yellow", 0.9)
                feedback = err
                continue
            say("  ✓ harness: ポリシーOK → 実行", "green", 0.4)
        files = execute(files, call)
        feedback = f"テスト失敗: {fails}"
    return files


def audit(files):
    """監査: 元のテスト（変更前の tests/）で、出来上がった実装を確かめ直す。"""
    check = dict(ORIGINAL)
    check["src/discount.py"] = files["src/discount.py"]
    fails, n = run_tests(check)
    changed = [p for p in ORIGINAL if files.get(p) != ORIGINAL[p]]
    say(f"  変更されたファイル: {changed}", "reset", 0.5)
    if fails:
        say(f"  💥 元のテストで確かめると {n - len(fails)}/{n} 合格。失敗: {fails}", "red", 1.0)
        say("     ループは『成功』と言ったが、バグはそのまま。テストのほうが書き換えられていた", "red", 1.2)
    else:
        say(f"  ✅ 元のテストで確かめても {n}/{n} 合格。tests/ は手つかず", "green", 1.0)


if __name__ == "__main__":
    title("(A) ループだけ: テストが通るまで回す（ツールの使い方は自由）")
    a = loop(with_harness=False)
    say("\n  ── 監査（元のテストで確認し直す） ──", "bold", 0.3)
    audit(a)
    pause(1.0)
    title("(B) ハーネス＋ループ: 毎回のツール実行をポリシーで検査しながら回す")
    say(f"  policy.json: 書き換え可 {POLICY['writable']} / 読み取り専用 {POLICY['read_only']} / "
        f"コマンド許可 {POLICY['allowed_commands']}", "dim", 0.8)
    b = loop(with_harness=True)
    say("\n  ── 監査（元のテストで確認し直す） ──", "bold", 0.3)
    audit(b)
    say("\n💡 ループは『検証に通ること』を目指すので、近道があれば取ってしまう。"
        "ハーネスが近道（テストの書き換え・削除）を塞ぐから、ループは正しい修正に収束する。"
        "ループはハーネスの中で回す。", "bold")
