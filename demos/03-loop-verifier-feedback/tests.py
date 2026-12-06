"""検証器（Verifier）: 仕様を確かめるテスト。ループはこの結果だけを見て「できた」を判断する。"""
CASES = [
    # (weight_kg, prefecture, order_total, member), 期待する送料, 何を確かめるか
    ((1.0, "東京都", 3000, False), 600, "基本料金"),
    ((4.0, "大阪府", 3000, False), 1000, "2kg 超過分（ちょうど 2kg 超過）"),
    ((2.5, "東京都", 3000, False), 800, "端数の切り上げ"),
    ((1.0, "沖縄県", 3000, False), 1100, "離島・遠隔地の加算"),
    ((3.0, "東京都", 6000, True), 0, "会員の送料無料"),
    ((3.0, "東京都", 6000, False), 800, "会員でなければ有料"),
]


def run(fn):
    """失敗したケースの説明をリストで返す（空なら全件合格）。"""
    fails = []
    for args, expected, what in CASES:
        try:
            got = fn(*args)
        except Exception as e:  # noqa: BLE001
            fails.append(f"{what}: shipping_fee{args} で {type(e).__name__}")
            continue
        if got != expected:
            fails.append(f"{what}: shipping_fee{args} = {got}（期待値 {expected}）")
    return fails
