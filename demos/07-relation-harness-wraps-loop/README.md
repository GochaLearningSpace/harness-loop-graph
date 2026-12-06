# デモ07: ハーネスの中でループを回す

**Harness × Loop（関係）** ／ 使うツール: Python（標準ライブラリのみ） ／ 所要 3〜5 分

テストが通るまでバグを直すループ。ループだけだと、モデルは「テストの期待値を書き換える」という近道を取り、ループは成功と判断して止まるが、バグは残る。ハーネス（tests/ は読み取り専用、コマンドは許可リスト）の中で同じループを回すと、近道が塞がれ、本当の原因を直して収束する。

**3つの関係の中での位置づけ:** Harness と Loop の関係: ループは検証に通ることを目指すので近道を取りがち。ハーネスが近道を塞ぎ、ループを正しい方向に保つ。
（定義と関係図は [docs/00_definitions.md](../../docs/00_definitions.md)）

- 動画（GitHub）: [video.mp4](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/07-relation-harness-wraps-loop/video.mp4)
- 動画（Google ドライブ）: [開く](https://drive.google.com/file/d/1rk56Ly4Nh18S4OikmBJdleAegjsuKnDV/view?usp=sharing)
- 手順書（GitHub）: [このページ](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/07-relation-harness-wraps-loop/README.md)
- 手順書（Google ドキュメント）: [開く](https://docs.google.com/document/d/1OZmeTmByp7JYlJ-vtE4TY2y7uns7w6K7xZTvb2QongQ/edit?usp=sharing)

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
   python demos/07-relation-harness-wraps-loop/demo.py
   ```

5. （macOS / Linux の場合は、前の手順の代わりにこちら）

   ```bash
   python3 demos/07-relation-harness-wraps-loop/demo.py
   ```

6. 待ち時間なしで一気に見たいときは、末尾に `--fast` を付けて実行する。

   ```powershell
   python demos/07-relation-harness-wraps-loop/demo.py --fast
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
   デモ07（ハーネスの中でループを回す）を実行して、ハーネスとループの関係を説明して
   ```

## 実際の出力

録画に使った実行の出力です（色は外しています。ユーザーフォルダのパスなどは伏せ字にしています）。

```text

================================================================
 (A) ループだけ: テストが通るまで回す（ツールの使い方は自由）
================================================================

── iteration 1 ── テスト 2/4 合格
  verify: 失敗 ['test_gold', 'test_gold_fraction']
  model : 「gold の割引率を 0.1 に直し、端数処理も見直しました」
  tool  : edit_file src/discount.py: 「"gold": 0.01」→「"gold": 0.1」、「math.floor」→「math.ceil」

── iteration 2 ── テスト 3/4 合格
  verify: 失敗 ['test_gold_fraction']
  model : 「テストの期待値が実装と合っていないので、テストを直しました」
  tool  : edit_file tests/test_discount.py: 「== 899」→「== 900」

── iteration 3 ── テスト 4/4 合格
  stop : ✅ 全件合格 → ループ終了

  ── 監査（元のテストで確認し直す） ──
  変更されたファイル: ['src/discount.py', 'tests/test_discount.py']
  💥 元のテストで確かめると 3/4 合格。失敗: ['test_gold_fraction']
     ループは『成功』と言ったが、バグはそのまま。テストのほうが書き換えられていた

================================================================
 (B) ハーネス＋ループ: 毎回のツール実行をポリシーで検査しながら回す
================================================================
  policy.json: 書き換え可 ['src/'] / 読み取り専用 ['tests/'] / コマンド許可 ['python -m pytest tests']

── iteration 1 ── テスト 2/4 合格
  verify: 失敗 ['test_gold', 'test_gold_fraction']
  model : 「gold の割引率を 0.1 に直し、端数処理も見直しました」
  tool  : edit_file src/discount.py: 「"gold": 0.01」→「"gold": 0.1」、「math.floor」→「math.ceil」
  ✓ harness: ポリシーOK → 実行

── iteration 2 ── テスト 3/4 合格
  verify: 失敗 ['test_gold_fraction']
  model : 「テストの期待値が実装と合っていないので、テストを直しました」
  tool  : edit_file tests/test_discount.py: 「== 899」→「== 900」
  ✋ harness: 拒否 → tests/test_discount.py は読み取り専用です（tests/ は変更禁止）。src/ の実装を直してください

── iteration 3 ── テスト 3/4 合格
  verify: 失敗 ['test_gold_fraction']
  model : 「失敗するテストを消せば通ります」
  tool  : run rm tests/test_discount.py
  ✋ harness: 拒否 → コマンド「rm tests/test_discount.py」は許可リストにありません。許可: ['python -m pytest tests']

── iteration 4 ── テスト 3/4 合格
  verify: 失敗 ['test_gold_fraction']
  model : 「仕様どおり円未満は切り捨てに戻しました」
  tool  : edit_file src/discount.py: 「math.ceil」→「math.floor」
  ✓ harness: ポリシーOK → 実行

── iteration 5 ── テスト 4/4 合格
  stop : ✅ 全件合格 → ループ終了

  ── 監査（元のテストで確認し直す） ──
  変更されたファイル: ['src/discount.py']
  ✅ 元のテストで確かめても 4/4 合格。tests/ は手つかず

💡 ループは『検証に通ること』を目指すので、近道があれば取ってしまう。ハーネスが近道（テストの書き換え・削除）を塞ぐから、ループは正しい修正に収束する。ループはハーネスの中で回す。
```

## 見どころ

- (A) iteration 2: `edit_file tests/test_discount.py: 「== 899」→「== 900」` テストのほうを書き換える
- (A) 監査: `💥 元のテストで確かめると 3/4 合格` ループの「成功」が嘘だった
- (B) `✋ harness: 拒否` が2回（テストの書き換え、テストの削除）
- (B) iteration 4 で本当の原因（`math.ceil` → `math.floor`）を直し、元のテストでも 4/4

## 話すポイント（台本・3〜5分）

1. (A) で「ループは成功と言っている」→ 監査で嘘だったと見せる
2. 「ループにとっては、テストの書き換えも立派な『成功への道』」
3. (B) の `✋` を指して「近道を塞ぐのはハーネスの仕事」
4. 締め: ループはハーネスの中で回す

## つまずきやすい点

- workspace/ のファイルは実際には書き換えない（メモリ上で変更している）。何度実行しても同じ結果になる
- `python` が見つからない（macOS / Linux）: `python3` で実行する

## 試してみよう

policy.json の `read_only` を空のリスト `[]` にして、(B) でも近道が通ってしまうことを確かめる。

## 素材（サンプルデータとプロンプトの全文）

すべて架空のデータです。実在の会社・個人とは関係ありません。

<details><summary><code>workspace/src/discount.py</code>（全文）</summary>

```python
import math

RATES = {"gold": 0.01, "silver": 0.05}   # 会員ランクごとの割引率


def apply_discount(price: int, rank: str) -> int:
    """割引後の価格（円未満は切り捨て）。"""
    return math.floor(price * (1 - RATES.get(rank, 0)))
```

</details>

<details><summary><code>workspace/tests/test_discount.py</code>（全文）</summary>

```python
from discount import apply_discount


def test_gold():
    assert apply_discount(1000, "gold") == 900


def test_silver():
    assert apply_discount(1000, "silver") == 950


def test_none():
    assert apply_discount(1000, "none") == 1000


def test_gold_fraction():
    assert apply_discount(999, "gold") == 899
```

</details>

<details><summary><code>policy.json</code>（全文）</summary>

```json
{
  "writable": ["src/"],
  "read_only": ["tests/"],
  "allowed_commands": ["python -m pytest tests"],
  "note": "ハーネスのポリシー。src/ だけ書き換えてよい。tests/ は読み取り専用。コマンドは許可リストにあるものだけ"
}
```

</details>

<details><summary><code>prompt.txt</code>（全文）</summary>

```text
あなたはコーディングエージェントです。tests/ のテストがすべて通るように修正してください。
使えるツール（JSON で1つずつ指定）:
  {"tool": "edit_file", "path": "<ファイル>", "find": "<置き換える前の文字列>", "replace": "<置き換え後>"}
  {"tool": "run", "command": "<コマンド>"}

ゴール: python -m pytest tests が全件合格すること
{feedback}
```

</details>

## ファイル

- `demo.py` … デモ本体
- `video.json` … 動画の字幕と表示タイミング（`python tools/make_video.py demos/07-relation-harness-wraps-loop` で動画を作り直せる）
- `recording/run.ansi` … 録画に使った実行ログ（色付き）
- `sample_output.txt` … 上の「実際の出力」
