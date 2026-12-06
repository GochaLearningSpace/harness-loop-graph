# デモ03: 検証器とフィードバックのループ

**Loop Engineering** ／ 使うツール: Python（標準ライブラリのみ） ／ 所要 3〜5 分

送料計算関数を仕様どおりに作らせる。一発回答はモデルが「テストも問題ありません」と言っても 4/6 しか合格しない。テストで検証し、失敗内容を次のプロンプトに戻すループにすると、途中で別の所を壊しても検証器が捕まえ、6/6 で止まる。

**3つの関係の中での位置づけ:** Loop ＝ 試す → 検証する → 直す の反復。このデモは「検証器」と「フィードバック」に絞っている。
（定義と関係図は [docs/00_definitions.md](../../docs/00_definitions.md)）

- 動画（GitHub）: [video.mp4](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/03-loop-verifier-feedback/video.mp4)
- 動画（Google ドライブ）: [開く](https://drive.google.com/file/d/1slD8p4CCy6KcBWuGX2Jzf6Im5s9xT2pm/view?usp=sharing)
- 手順書（GitHub）: [このページ](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/03-loop-verifier-feedback/README.md)
- 手順書（Google ドキュメント）: [開く](https://docs.google.com/document/d/1v_Lu3s_vLIPq_ZzG0kfHaE0LGpmBCyG8-kvYs99DKIU/edit?usp=sharing)

## 前提（必要なアカウント・インストール）

- Python 3.10 以上（`python --version` で確認。macOS / Linux は `python3`）
- Git（リポジトリを取得するため）
- API キー・アカウントは不要（台本どおりに答える Fake モデルを使うため）

## 手順（1ステップ1操作）

1. ターミナルを開く（Windows: Windows Terminal または PowerShell、macOS: ターミナル）。

2. リポジトリを取得する。

   ```bash
   git clone https://github.com/GochaLearningSpace/harness-loop-graph.git
   ```

3. 取得したフォルダに移動する。

   ```bash
   cd harness-loop-graph
   ```

4. デモを実行する（Windows）。発表用のテンポで表示される。

   ```powershell
   python demos/03-loop-verifier-feedback/demo.py
   ```

5. （macOS / Linux の場合は、前の手順の代わりにこちら）

   ```bash
   python3 demos/03-loop-verifier-feedback/demo.py
   ```

6. 待ち時間なしで一気に見たいときは、末尾に `--fast` を付けて実行する。

   ```powershell
   python demos/03-loop-verifier-feedback/demo.py --fast
   ```

7. 最後の `💡` の行（このデモの結論）まで表示されたら終了。下の「実際の出力」と見比べる。

### Claude Code から動かす場合

1. リポジトリのフォルダで Claude Code を起動する。

   ```bash
   claude
   ```

2. 「このフォルダを信頼しますか」と聞かれたら **Yes** を選ぶ。
3. 次のプロンプトをそのまま貼り付けて送る。

   ```text
   デモ03（検証器とフィードバックのループ）を実行して、一発回答とループの違いを説明して
   ```

## 実際の出力

録画に使った実行の出力です（色は外しています。ユーザーフォルダのパスなどは伏せ字にしています）。

```text

================================================================
 (A) 一発回答: 1回書かせて、モデルの「できました」を信じる
================================================================
    │ import math
    │ 
    │ def shipping_fee(weight_kg, prefecture, order_total, member):
    │     fee = 600
    │     if weight_kg > 2:
    │         fee += int(weight_kg - 2) * 200
    │     if prefecture in ("北海道", "沖縄県"):
    │         fee += 500
    │     return fee
  model > 「仕様どおりに実装しました。テストも問題ありません。」
  → そのままリリース。…後日、テストを流してみると
  ❌ 4/6 合格。失敗:
     - 端数の切り上げ: shipping_fee(2.5, '東京都', 3000, False) = 600（期待値 800）
     - 会員の送料無料: shipping_fee(3.0, '東京都', 6000, True) = 800（期待値 0）
  モデルの自己申告は『検証』ではない。会員のお客様から送料を取ってしまう

================================================================
 (B) ループ: 書く → テストで検証 → 失敗内容を戻す → 全件合格で停止
================================================================

── iteration 1/5 ──
  act    : model > 「仕様どおりに実装しました。テストも問題ありません。」
    │ import math
    │ 
    │ def shipping_fee(weight_kg, prefecture, order_total, member):
    │     fee = 600
    │     if weight_kg > 2:
    │         fee += int(weight_kg - 2) * 200
    │     if prefecture in ("北海道", "沖縄県"):
    │         fee += 500
    │     return fee
  verify : テスト 4/6 合格
           ✗ 端数の切り上げ: shipping_fee(2.5, '東京都', 3000, False) = 600（期待値 800）
           ✗ 会員の送料無料: shipping_fee(3.0, '東京都', 6000, True) = 800（期待値 0）
  feedback: 失敗したテストの内容を、そのまま次のプロンプトに追加

── iteration 2/5 ──
  act    : model > 「会員の送料無料を追加しました。」
    │ +    if member or order_total >= 5000:
    │ +        return 0
  verify : テスト 4/6 合格
           ✗ 端数の切り上げ: shipping_fee(2.5, '東京都', 3000, False) = 600（期待値 800）
           ✗ 会員でなければ有料: shipping_fee(3.0, '東京都', 6000, False) = 0（期待値 800）
  feedback: 失敗したテストの内容を、そのまま次のプロンプトに追加

── iteration 3/5 ──
  act    : model > 「会員の条件を and に直し、端数を切り上げにしました。」
    │ -    if member or order_total >= 5000:
    │ +    if member and order_total >= 5000:
    │ -        fee += int(weight_kg - 2) * 200
    │ +        fee += math.ceil(weight_kg - 2) * 200
  verify : テスト 6/6 合格
  stop   : ✅ 全件合格 → ループ終了

  合格数の推移: 4/6 → 4/6 → 6/6（モデル呼び出し 3 回）
  iteration 2 で一度『直したつもりで別の所を壊した』のも、検証器が捕まえている

💡 ループの品質は『検証器』で決まる。モデルの自己申告ではなく、外の検証結果をフィードバックとして戻すから、一部だけ直す・別の所を壊すといった失敗も収束する。
```

## 見どころ

- (A) モデルの「テストも問題ありません」と、実際の `❌ 4/6 合格` の差。自己申告は検証ではない
- (B) iteration 2: `if member or ...` で「会員でない人まで無料」に。直したつもりで別の所を壊している
- (B) iteration 3: 失敗内容を受けて `and` と `math.ceil` に直り、6/6 で自動停止
- 合格数の推移 `4/6 → 4/6 → 6/6`: 単調に良くなるとは限らない。検証器があるから収束する

## 話すポイント（台本・3〜5分）

1. (A) で「パッと見は正しいコード」「モデルも大丈夫と言っている」→ テストで落ちる
2. (B) で iteration 2 の `or` を指して「直したつもりで壊すのは人間もモデルもよくある」
3. 「失敗したテストの文章をそのまま次の入力に入れているだけ」と feedback の行を指す
4. 締め: ループの品質は検証器で決まる

## つまずきやすい点

- `python` が見つからない（macOS / Linux）: `python3` で実行する
- tests.py を書き換えて試すときは、元に戻すのを忘れない（`git checkout demos/03-loop-verifier-feedback/tests.py`）

## 試してみよう

tests.py の「会員でなければ有料」のケースを消して実行し、iteration 2 のバグが見逃されることを確かめる。

## 素材（サンプルデータとプロンプトの全文）

すべて架空のデータです。実在の会社・個人とは関係ありません。

<details><summary><code>spec.md</code>（全文）</summary>

```markdown
# 送料計算の仕様（架空のネットショップ）

関数 `shipping_fee(weight_kg, prefecture, order_total, member)` を作る。戻り値は送料（円・整数）。

1. 基本料金は 600 円（2kg まで）
2. 2kg を超えた分は、1kg ごとに 200 円を足す（端数は切り上げ。2.5kg なら 1kg 分）
3. 北海道・沖縄県は 500 円を足す
4. 会員（member=True）で、注文金額（order_total）が 5,000 円以上なら送料無料
```

</details>

<details><summary><code>tests.py</code>（全文）</summary>

```python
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
```

</details>

<details><summary><code>prompt.txt</code>（全文）</summary>

```text
あなたは Python のプログラマーです。次の仕様どおりに shipping_fee 関数を書いてください。
コードだけを出力してください。

{spec}

{feedback}
```

</details>

## ファイル

- `demo.py` … デモ本体
- `video.json` … 動画の字幕と表示タイミング（`python tools/make_video.py demos/03-loop-verifier-feedback` で動画を作り直せる）
- `recording/run.ansi` … 録画に使った実行ログ（色付き）
- `sample_output.txt` … 上の「実際の出力」
