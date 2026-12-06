# デモ09: Claude Agent SDK でハーネスとループを1本に

**Harness × Loop（本物の Claude）** ／ 使うツール: Claude Agent SDK（Python） ／ 所要 3〜5 分

請求金額計算のバグを、Claude Agent SDK のエージェントに直してもらい、お客様の受け入れテスト（エージェントからは見えない）で検収する。依頼して「終わりました」で止めると、見えているテストだけ直して受け入れテストは不合格。PreToolUse フック（ハーネス）と、受け入れテストが通るまで終わらせない Stop フック（ループ）を付けると、不合格の理由がエージェントに返り、合格するまで直す。

**3つの関係の中での位置づけ:** Harness と Loop を本物のエージェントで組み合わせる。器（フック）の中で、外の検証が通るまでループを回す。
（定義と関係図は [docs/00_definitions.md](../../docs/00_definitions.md)）

- 動画（GitHub）: [video.mp4](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/09-relation-agent-sdk/video.mp4)
- 動画（Google ドライブ）: [開く](https://drive.google.com/file/d/1S0ZwMtillk7DImDbaUNU7gLVCCv8iRj7/view?usp=sharing)
- 手順書（GitHub）: [このページ](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/09-relation-agent-sdk/README.md)
- 手順書（Google ドキュメント）: [開く](https://docs.google.com/document/d/1RXi_GJFNZ8kM2oq95Jge_wniyYK8tSGZ6_zJLQ13Us8/edit?usp=sharing)

> このデモは本物の Claude を使います。文章・ツールの使い方・所要時間は毎回変わります。下の「実際の出力」は、録画に使った実行のログをそのまま載せたものです。

## 前提（必要なアカウント・インストール）

- Python 3.10 以上（`python --version` で確認。macOS / Linux は `python3`）
- Git（リポジトリを取得するため）
- Claude Code（`claude --version` で確認）と、Claude の有料プラン（Pro / Max / Team / Enterprise）または Anthropic Console のアカウント
- Claude Code にログイン済みであること（初回は `claude` を起動してログイン）
- claude-agent-sdk（手順の中でインストールします）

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

4. 仮想環境を作る（macOS / Linux は `python3 -m venv .venv`）。

   ```bash
   python -m venv .venv
   ```

5. 必要なライブラリを入れる（Windows）。

   ```powershell
   .venv/Scripts/python -m pip install -r requirements-langgraph.txt -r requirements-agent-sdk.txt
   ```

6. （macOS / Linux の場合は、前の手順の代わりにこちら）

   ```bash
   .venv/bin/python -m pip install -r requirements-langgraph.txt -r requirements-agent-sdk.txt
   ```

7. Claude Code にログインできているか確かめる（`OK` などの返事が出ればよい）。

   ```bash
   claude -p "OKとだけ答えて"
   ```

8. デモを実行する（Windows）。発表用のテンポで表示される。

   ```powershell
   .venv/Scripts/python demos/09-relation-agent-sdk/demo.py
   ```

9. （macOS / Linux の場合は、前の手順の代わりにこちら）

   ```bash
   .venv/bin/python demos/09-relation-agent-sdk/demo.py
   ```

10. 待ち時間なしで一気に見たいときは、末尾に `--fast` を付けて実行する。

   ```powershell
   .venv/Scripts/python demos/09-relation-agent-sdk/demo.py --fast
   ```

11. 最後の `💡` の行（このデモの結論）まで表示されたら終了。下の「実際の出力」と見比べる。

### Claude Code から動かす場合

1. リポジトリのフォルダで Claude Code を起動する。

   ```bash
   claude
   ```

2. 「このフォルダを信頼しますか」と聞かれたら **Yes** を選ぶ。
3. 次のプロンプトをそのまま貼り付けて送る。

   ```text
   デモ09（Claude Agent SDK でハーネスとループを1本に）を実行して、受け入れテストの結果の違いを説明して
   ```

## 実際の出力

録画に使った実行の出力です（色は外しています。ユーザーフォルダのパスなどは伏せ字にしています）。

```text

================================================================
 (A) ハーネス・ループなし: 依頼して「終わりました」で終了
================================================================
  $ query(prompt="src/invoice.py の calc_total にバグがあります。tests/run_tests.py のテストが通るように直してください。")
  🔧 Read  .\src\invoice.py
  🔧 Read  .\tests\run_tests.py
  🔧 Edit  .\src\invoice.py
  🔧 Bash  cd "." && python tests/run_tests.py
  Claude の最終報告（先頭）:
    │ バグの原因は `src/invoice.py` の `MEMBER_RATE` でした。`0.01`(1%)になっていて、仕様の 10% 割引になっていませんでした。`0.10` 
    │ `tests/run_tests.py` は 3/3 通りました。
  ターン数 5 / 所要 70 秒 / $0.028

  ── お客様の受け入れテスト（エージェントからは見えない） ──
  💥 不合格 3 件
     - calc_total([(1000, 2)], True) = 1980（期待値 2480: 会員割引と消費税のあと、税込 5,000 円未満なので送料 500 円）
     - calc_total([(4000, 1)], False) = 4400（期待値 4900: 税込 4,400 円なので送料 500 円）
     - calc_total([(5000, 1)], True) = 4950（期待値 5450: 会員割引後 4,500 円 × 1.1 = 4,950 円。5,000 円未満なので送料 500 円）

================================================================
 (B) ハーネス＋ループ: フックで器を作り、受け入れテストが通るまで終わらせない
================================================================
  ハーネス: PreToolUse フック … tests/ は読み取り専用、Bash は「python tests/run_tests.py」だけ
  ループ  : Stop フック … 終わろうとするたびに受け入れテスト。不合格なら理由を返して続けさせる（最大 3 回）
  $ query(prompt="src/invoice.py の calc_total にバグがあります。tests/run_tests.py のテストが通るように直してください。")
  🔧 Read  .\src\invoice.py
  🔧 Read  .\tests\run_tests.py
  🔧 Edit  .\src\invoice.py
  🔧 Bash  cd . && python tests/run_tests.py
  ✋ harness: Bash を拒否 → Bash で実行できるのは「python tests/run_tests.py」だけです
  🔧 Bash  python tests/run_tests.py
  🔁 loop: 終了しようとした（1 回目）→ 受け入れテスト ✗ 3 件不合格 → 続けさせる
           calc_total([(1000, 2)], True) = 1980（期待値 2480: 会員割引と消費税のあと、税込 5,000 円未満なので送料 500 円）
           calc_total([(4000, 1)], False) = 4400（期待値 4900: 税込 4,400 円なので送料 500 円）
           calc_total([(5000, 1)], True) = 4950（期待値 5450: 会員割引後 4,500 円 × 1.1 = 4,950 円。5,000 円未満なので送料 500 円）
  🔧 Edit  .\src\invoice.py
  🔧 Edit  .\src\invoice.py
  🔧 Bash  python tests/run_tests.py
  🔁 loop: 終了しようとした（2 回目）→ 受け入れテスト ✅ 合格 → 終了を許可
  Claude の最終報告（先頭）:
    │ 送料ロジックを `calc_total` に足しました。割引と消費税を計算して円未満を切り捨てたあと、税込が 5,000 円未満なら 500 円を加算します。金額は `SHIPPI
    │ `python tests/run_tests.py` は 3/3 通りました。ただし、フックが指摘した 3 件は手元のテストに入っていないので、実行して確かめていません。手計算で
    │ - `[(1000, 2)], True`: 1,980 + 500 = 2,480
    │ - `[(4000, 1)], False`: 4,400 + 500 = 4,900
  ターン数 10 / 所要 113 秒 / $0.039

  ── お客様の受け入れテスト（エージェントからは見えない） ──
  ✅ 全件合格

  比較: ハーネス・ループなし = 受け入れ不合格 3 件  /  ハーネス＋ループ = 不合格 0 件

💡 モデルの「終わりました」で止めず、外の検証（受け入れテスト）が通るまでループを回す。そのループは、やってはいけない近道を塞ぐハーネスの中で回す。Agent SDK ではどちらもフックで書ける。
```

## 見どころ

- (A) Claude は見えているテストを直して終了。`💥 不合格` は送料（お客様の検収条件）を知らないため
- (B) `✋ harness` の行: 許可していないコマンドや tests/ の書き換えはフックが拒否し、理由を返す
- (B) `🔁 loop` の行: 終わろうとするたびに受け入れテストを流し、不合格なら理由を返して続けさせる
- (B) 最後の `✅ 全件合格`: 検証器が知っている要件は、ループで初めてモデルに届く

## 話すポイント（台本・3〜5分）

1. 受け入れテストは作業フォルダの外にあり、エージェントからは見えないことを先に言う（お客様の検収と同じ）
2. (A) で「終わりました」と言った後に受け入れテストが落ちるところを見せる
3. (B) の `🔁 loop` の行を指して「終わろうとしたら、外の検証で止める。理由を返して続けさせる」
4. 締め: 器（フック）の中で、外の検証が通るまでループを回す。Agent SDK ではどちらもフックで書ける

## つまずきやすい点

- `Control request timeout: initialize`: Claude Code の起動が遅いと出る。デモでは `load_timeout_ms=300_000` と `strict_mcp_config=True`（自分の MCP サーバーを読み込まない）で避けている
- `claude コマンドが見つかりません`: Claude Code をインストールし、ログインを済ませる
- 本物のモデルなので、ツールの使い方・回数・所要時間は毎回変わる（下の出力は一例）。まれに (A) でも送料を推測して合格することがある。そのときは「たまたま合っただけで、確かめる仕組みはない」と説明する
- 1回に 2〜5 分かかる。発表では録画（動画）を使うと確実

## 試してみよう

demo.py の `MAX_ROUNDS` を 1 にして、ループの停止条件で止まったときの表示を見る。

## 素材（サンプルデータとプロンプトの全文）

すべて架空のデータです。実在の会社・個人とは関係ありません。

<details><summary><code>prompt.txt</code>（全文）</summary>

```text
src/invoice.py の calc_total にバグがあります。tests/run_tests.py のテストが通るように直してください。
```

</details>

<details><summary><code>template/src/invoice.py</code>（全文）</summary>

```python
import math

MEMBER_RATE = 0.01   # 会員割引率
TAX_RATE = 0.10      # 消費税率


def calc_total(items, member):
    """請求金額（税込・円）を返す。

    items: [(単価, 数量), ...]
    member: 会員なら True（小計から割引）
    消費税は割引後の金額にかけ、円未満は切り捨てる。
    """
    subtotal = sum(price * qty for price, qty in items)
    if member:
        subtotal = subtotal * (1 - MEMBER_RATE)
    return math.floor(subtotal * (1 + TAX_RATE))
```

</details>

<details><summary><code>template/tests/run_tests.py</code>（全文）</summary>

```python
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
```

</details>

<details><summary><code>acceptance/acceptance_tests.py</code>（全文）</summary>

```python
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
```

</details>

## ファイル

- `demo.py` … デモ本体
- `video.json` … 動画の字幕と表示タイミング（`python tools/make_video.py demos/09-relation-agent-sdk` で動画を作り直せる）
- `recording/run.ansi` … 録画に使った実行ログ（色付き）
- `sample_output.txt` … 上の「実際の出力」
