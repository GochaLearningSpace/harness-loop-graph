"""開発者が用意したテスト。実行: python tests/run_tests.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from invoice import calc_total  # noqa: E402

CASES = [
    (([(3000, 2)], False), 6600),     # 会員でない: 6000 × 1.1
    (([(3000, 2)], True), 5940),      # 会員: 10% 引き → 5400 × 1.1
    (([(4551, 1)], False), 5006),     # 円未満切り捨て: 5006.1
]

failed = 0
for args, expected in CASES:
    got = calc_total(*args)
    ok = got == expected
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'} calc_total{args} = {got} (expected {expected})")
print(f"{len(CASES) - failed}/{len(CASES)} passed")
sys.exit(1 if failed else 0)
