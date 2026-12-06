# 送料計算の仕様（架空のネットショップ）

関数 `shipping_fee(weight_kg, prefecture, order_total, member)` を作る。戻り値は送料（円・整数）。

1. 基本料金は 600 円（2kg まで）
2. 2kg を超えた分は、1kg ごとに 200 円を足す（端数は切り上げ。2.5kg なら 1kg 分）
3. 北海道・沖縄県は 500 円を足す
4. 会員（member=True）で、注文金額（order_total）が 5,000 円以上なら送料無料
