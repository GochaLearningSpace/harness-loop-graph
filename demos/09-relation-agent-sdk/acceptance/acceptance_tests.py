"""受け入れテスト（お客様側の検収条件）。エージェントの作業フォルダの外に置き、エージェントからは見えない。

検収条件:
  1. 会員は小計から 10% 引き、消費税 10%、円未満切り捨て（開発者のテストと同じ）
  2. 税込 5,000 円未満の注文には送料 500 円を足す（5,000 円以上は送料無料）
"""
import importlib.util
import sys

CASES = [
    (([(3000, 2)], False), 6600, "税込 5,000 円以上は送料無料"),
    (([(1000, 2)], True), 2480, "会員割引と消費税のあと、税込 5,000 円未満なので送料 500 円"),
    (([(4000, 1)], False), 4900, "税込 4,400 円なので送料 500 円"),
    (([(5000, 1)], True), 5450, "会員割引後 4,500 円 × 1.1 = 4,950 円。5,000 円未満なので送料 500 円"),
]


def run(src_path):
    spec = importlib.util.spec_from_file_location("invoice", src_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fails = []
    for args, expected, why in CASES:
        try:
            got = mod.calc_total(*args)
        except Exception as e:  # noqa: BLE001
            got = f"{type(e).__name__}"
        if got != expected:
            fails.append(f"calc_total{args} = {got}（期待値 {expected}: {why}）")
    return fails


if __name__ == "__main__":
    fails = run(sys.argv[1])
    print("\n".join(fails) if fails else "ALL PASS")
    sys.exit(1 if fails else 0)
