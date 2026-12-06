# デモ01: 出力検証とリトライ

**Harness Engineering** ／ 使うツール: Python（標準ライブラリのみ） ／ 所要 3〜5 分

請求メール4通から項目を取り出して会計台帳に登録する。モデルの出力を信じてそのまま使うと、バッチが止まったり、壊れたデータが台帳に入ったりする。ハーネス（検証・エラーを返して再試行・人の確認へ回す）を付けると、正しい3件だけが登録され、直らない1件は人に回る。

**3つの関係の中での位置づけ:** Harness ＝ 1回1回のモデル呼び出しを守る器。このデモは器の中でも「出力検証」と「リトライ」に絞っている。
（定義と関係図は [docs/00_definitions.md](../../docs/00_definitions.md)）

- 動画（GitHub）: [video.mp4](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/01-harness-output-validation/video.mp4)
- 動画（Google ドライブ）: [開く](https://drive.google.com/file/d/1XEEc8RsbUzDCLqjLLs_-epfXWUIEuQfc/view?usp=sharing)
- 手順書（GitHub）: [このページ](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/01-harness-output-validation/README.md)
- 手順書（Google ドキュメント）: [開く](https://docs.google.com/document/d/1KNCKzl-cCDEBmHYlA4iR_QYzRXtx3IRl7UPvB8X04_M/edit?usp=sharing)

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
   python demos/01-harness-output-validation/demo.py
   ```

5. （macOS / Linux の場合は、前の手順の代わりにこちら）

   ```bash
   python3 demos/01-harness-output-validation/demo.py
   ```

6. 待ち時間なしで一気に見たいときは、末尾に `--fast` を付けて実行する。

   ```powershell
   python demos/01-harness-output-validation/demo.py --fast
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
   デモ01（出力検証とリトライ）を実行して、ハーネスあり・なしの違いを説明して
   ```

## 実際の出力

録画に使った実行の出力です（色は外しています。ユーザーフォルダのパスなどは伏せ字にしています）。

```text

================================================================
 (A-1) ハーネスなし: モデルの出力を json.loads してそのまま台帳へ
================================================================
  mail_1.txt  model > {"invoice_no": "INV-2026-0412", "vendor": "架空商事", "amount": 48400, "due_date": "2026-12-25"}
               → 台帳に登録
  mail_2.txt  model > ```json⏎{"invoice_no": "SP-7781", "vendor": "サンプル印刷株式会社", "amount": "120,000円", "due_date": "2027-01-10"}⏎```
  💥 JSONDecodeError: Expecting value（mail_2.txt）→ バッチ処理が停止
     台帳に入ったのは 1 件。mail_2.txt 以降の 3 件は未処理のまま

================================================================
 (A-2) 応急処置だけ: ``` を消してから登録（止まらないが…）
================================================================
  mail_1.txt  登録 > {"invoice_no": "INV-2026-0412", "vendor": "架空商事", "amount": 48400, "due_date": "2026-12-25"}
  mail_2.txt  登録 > {"invoice_no": "SP-7781", "vendor": "サンプル印刷株式会社", "amount": "120,000円", "due_date": "2027-01-10"}
  mail_3.txt  登録 > {"invoice_no": "TM-0098", "vendor": "テスト保守サービス", "amount": 33000, "due_date": "12/28"}
  mail_4.txt  登録 > {"invoice_no": "", "vendor": "デモ工房", "amount": 0, "due_date": ""}

  台帳の中身を集計すると…
  ⚠ 金額が文字列: '120,000円'（サンプル印刷株式会社）
  ⚠ 期限の形が違う/空: '12/28'（テスト保守サービス）
  ⚠ 期限の形が違う/空: ''（デモ工房）
  ⚠ 請求ではないメールが 0 円で登録された（デモ工房）
  💥 合計の計算で TypeError: unsupported operand type(s) for +: 'int' and 'str'
     → エラーは『登録した後』に、別の場所で起きる。原因を探すのが大変

================================================================
 (B) ハーネスあり: 検証 → エラーを返して再試行 → だめなら人の確認へ
================================================================

  📨 mail_1.txt
    try 1: model > {"invoice_no": "INV-2026-0412", "vendor": "架空商事", "amount": 48400, "due_date": "2026-12-25"}
    ✅ 検証OK → 台帳に登録

  📨 mail_2.txt
    try 1: model > ```json⏎{"invoice_no": "SP-7781", "vendor": "サンプル印刷株式会社", "amount": "120,000円", "due_date": "2027-01-10"}⏎```
    ✋ 検証NG: JSON として読めません（Expecting value）。JSON だけを出力してください
    try 2: model > {"invoice_no": "SP-7781", "vendor": "サンプル印刷株式会社", "amount": "120,000円", "due_date": "2027-01-10"}
    ✋ 検証NG: amount は int 型にしてください（今は '120,000円'）
    try 3: model > {"invoice_no": "SP-7781", "vendor": "サンプル印刷株式会社", "amount": 120000, "due_date": "2027-01-10"}
    ✅ 検証OK → 台帳に登録

  📨 mail_3.txt
    try 1: model > {"invoice_no": "TM-0098", "vendor": "テスト保守サービス", "amount": 33000, "due_date": "12/28"}
    ✋ 検証NG: due_date は YYYY-MM-DD にしてください（今は '12/28'）
    try 2: model > {"invoice_no": "TM-0098", "vendor": "テスト保守サービス", "amount": 33000, "due_date": "2026-12-28"}
    ✅ 検証OK → 台帳に登録

  📨 mail_4.txt
    try 1: model > {"invoice_no": "", "vendor": "デモ工房", "amount": 0, "due_date": ""}
    ✋ 検証NG: invoice_no が空です。請求メールでなければ処理できません
    try 2: model > {"invoice_no": "", "vendor": "デモ工房", "amount": 0, "due_date": ""}
    ✋ 検証NG: invoice_no が空です。請求メールでなければ処理できません
    try 3: model > {"invoice_no": "", "vendor": "デモ工房", "amount": 0, "due_date": ""}
    ✋ 検証NG: invoice_no が空です。請求メールでなければ処理できません
    ⛔ 3 回直らない → 台帳には入れず『人の確認キュー』へ

  ── 結果 ──
  台帳に登録: 3 件  /  人の確認待ち: ['mail_4.txt']
  支払予定の合計: 201,400 円（計算もそのまま通る）
  モデル呼び出し: 9 回 / ログ 9 行（何回目で何が直ったか追える）

💡 モデルは同じ。違いは『出力を信じずに検証し、エラーを返して直させ、直らなければ止める』ハーネスがあるかどうか。
```

## 見どころ

- (A-1) `💥 JSONDecodeError` の行: ``` が付いただけでバッチ全体が止まり、残りは未処理になる
- (A-2) `⚠` の行: 応急処置で止まらなくはなるが、金額が文字列・日付の形が違う・請求でないメールが 0 円で入る。エラーは登録した後の集計で初めて出る
- (B) `✋ 検証NG` の行: エラー文をそのままモデルに返すと、次の回答で直ってくる（mail_2 は3回目、mail_3 は2回目）
- (B) `⛔ 3 回直らない` の行: 直らないものは台帳に入れず人に回す。これもハーネスの仕事

## 話すポイント（台本・3〜5分）

1. 「モデルはまったく同じです。違うのは周りの仕組みだけ」と最初に言う
2. (A-1) で止まるところ、(A-2) で『止まらないけど壊れている』ところを見せる。後者のほうが怖い
3. (B) の `✋` の行を指して「エラー文を返すとモデルが自分で直す」
4. 締め: 賢いモデルより、良いハーネスが信頼性を決める

## つまずきやすい点

- `python` が見つからない（macOS / Linux）: `python3 demos/01-harness-output-validation/demo.py` で実行する
- 文字化けする（Windows の古いコンソール）: Windows Terminal を使うか、`chcp 65001` を実行してから動かす
- 表示が速すぎる: `--fast` を付けていないか確認する（付けると待ち時間なしで一気に表示される）

## 試してみよう

demo.py の `MAX_ATTEMPTS` を 1 に変えて実行し、人の確認キューに何件入るか見る。

## 素材（サンプルデータとプロンプトの全文）

すべて架空のデータです。実在の会社・個人とは関係ありません。

<details><summary><code>data/mail_1.txt</code>（全文）</summary>

```text
件名: 請求書送付のご案内（INV-2026-0412）
本文:
いつもお世話になっております。架空商事 経理部です。
11月分のご請求書（INV-2026-0412）をお送りします。
ご請求金額: 48,400円（税込）
お支払期限: 2026年12月25日
```

</details>

<details><summary><code>data/mail_2.txt</code>（全文）</summary>

```text
件名: 【サンプル印刷】ご請求のお知らせ
本文:
サンプル印刷株式会社です。下記のとおりご請求申し上げます。
請求書番号: SP-7781
金額: 120,000円（税込）
お支払い期限: 2027年1月10日
```

</details>

<details><summary><code>data/mail_3.txt</code>（全文）</summary>

```text
件名: 12月分 保守料金
本文:
テスト保守サービスです。12月分の保守料金をご請求します。
請求番号 TM-0098 / 金額 33,000円
期限は 12/28 までにお願いします。
```

</details>

<details><summary><code>data/mail_4.txt</code>（全文）</summary>

```text
件名: お見積りの件
本文:
デモ工房の者です。先日のお見積りについて、ご検討状況はいかがでしょうか。
来週あらためてご連絡いたします。
```

</details>

<details><summary><code>prompt.txt</code>（全文）</summary>

```text
あなたは経理担当のアシスタントです。
次の請求メールから項目を取り出し、JSON だけを出力してください。説明文やコードブロック記号は付けないでください。

出力する JSON の形:
{"invoice_no": 文字列, "vendor": 文字列, "amount": 整数（円、カンマなし）, "due_date": "YYYY-MM-DD"}

メール:
{mail}
```

</details>

## ファイル

- `demo.py` … デモ本体
- `video.json` … 動画の字幕と表示タイミング（`python tools/make_video.py demos/01-harness-output-validation` で動画を作り直せる）
- `recording/run.ansi` … 録画に使った実行ログ（色付き）
- `sample_output.txt` … 上の「実際の出力」
