# デモ06: 並列実行と途中からの再開

**Graph Engineering** ／ 使うツール: LangGraph（InMemorySaver） ／ 所要 3〜5 分

調査3つ（競合・価格・口コミ）と要約。普通の関数を順番に呼ぶと待ち時間が積み上がり、途中で通信エラーが起きると最初からやり直しになる（14 秒台・7 回）。LangGraph で3つを並列ノードにし、チェックポイントを付けると、同時に動いて速く、失敗したノードだけ再実行できる（6〜7 秒台・5 回）。

**3つの関係の中での位置づけ:** Graph の「並列実行（fan-out / fan-in）」と「チェックポイントからの再開」。構造があるから自動でできる。
（定義と関係図は [docs/00_definitions.md](../../docs/00_definitions.md)）

- 動画（GitHub）: [video.mp4](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/06-graph-parallel-resume/video.mp4)
- 動画（Google ドライブ）: [開く](https://drive.google.com/file/d/1YZewl_gsiWLK4-fFMiWncN3LRsimTzpU/view?usp=sharing)
- 手順書（GitHub）: [このページ](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/06-graph-parallel-resume/README.md)
- 手順書（Google ドキュメント）: [開く](https://docs.google.com/document/d/1RvDGaEYKKh-eilOAxE7Aed7r7WYPh_XNb5zrM3D4J6s/edit?usp=sharing)

## 前提（必要なアカウント・インストール）

- Python 3.10 以上（`python --version` で確認。macOS / Linux は `python3`）
- Git（リポジトリを取得するため）
- LangGraph（手順の中でインストールします。インターネット接続が必要）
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

4. 仮想環境を作る（macOS / Linux は `python3 -m venv .venv`）。

   ```bash
   python -m venv .venv
   ```

5. 必要なライブラリを入れる（Windows）。

   ```powershell
   .venv/Scripts/python -m pip install -r requirements-langgraph.txt
   ```

6. （macOS / Linux の場合は、前の手順の代わりにこちら）

   ```bash
   .venv/bin/python -m pip install -r requirements-langgraph.txt
   ```

7. デモを実行する（Windows）。発表用のテンポで表示される。

   ```powershell
   .venv/Scripts/python demos/06-graph-parallel-resume/demo.py
   ```

8. （macOS / Linux の場合は、前の手順の代わりにこちら）

   ```bash
   .venv/bin/python demos/06-graph-parallel-resume/demo.py
   ```

9. 待ち時間なしで一気に見たいときは、末尾に `--fast` を付けて実行する。

   ```powershell
   .venv/Scripts/python demos/06-graph-parallel-resume/demo.py --fast
   ```

10. 最後の `💡` の行（このデモの結論）まで表示されたら終了。下の「実際の出力」と見比べる。

### Claude Code から動かす場合

1. リポジトリのフォルダで Claude Code を起動する。

   ```bash
   claude
   ```

2. 「このフォルダを信頼しますか」と聞かれたら **Yes** を選ぶ。
3. 次のプロンプトをそのまま貼り付けて送る。

   ```text
   デモ06（並列実行と途中からの再開）を実行して、時間と呼び出し回数の違いを説明して
   ```

## 実際の出力

録画に使った実行の出力です（色は外しています。ユーザーフォルダのパスなどは伏せ字にしています）。

```text

================================================================
 (A) グラフなし: 関数を順番に呼ぶ。失敗したら最初からやり直し
================================================================
  ▶ 1 回目の実行
     [ 0.0s →  2.0s] competitors ✓ A社: 最軽量 / B社: 防水重視 / C社: 低価格
     [ 2.0s →  4.1s] prices      ✓ 低: 6,000円台 / 中: 12,000円台 / 高
     [ 4.1s →  6.2s] reviews     💥 通信エラー
  ⛔ 口コミ調査: タイムアウト → スクリプト全体が止まった。もう一度最初から実行する
  ▶ 2 回目の実行
     [ 6.2s →  8.3s] competitors ✓ A社: 最軽量 / B社: 防水重視 / C社: 低価格
     [ 8.3s → 10.3s] prices      ✓ 低: 6,000円台 / 中: 12,000円台 / 高
     [10.3s → 12.4s] reviews     ✓ 良: 肩が疲れない / 悪: ポケットが少ない
     [12.4s → 14.4s] summary     ✓ 中価格帯に、軽さと防水を両立した商品の余地あり。ポケット
  要約: 中価格帯に、軽さと防水を両立した商品の余地あり。ポケット数で差をつける。価格は12,000円台を目安にする。
  かかった時間 14.4 秒 / モデル呼び出し 7 回 （競合 2・価格 2・口コミ 2）
  直列なので待ち時間が積み上がり、成功していた競合・価格の調査もやり直している

================================================================
 (B) グラフあり: 3つの調査を並列ノードに、チェックポイント付きで実行
================================================================
  START ─┬─> competitors ─┐
         ├─> prices      ─┼─> summarize ─> END
         └─> reviews     ─┘
  ▶ 1 回目の実行
     [ 0.5s →  2.5s] competitors ✓ A社: 最軽量 / B社: 防水重視 / C社: 低価格
     [ 0.5s →  2.5s] prices      ✓ 低: 6,000円台 / 中: 12,000円台 / 高
     [ 0.5s →  2.5s] reviews     💥 通信エラー
  ⛔ 口コミ調査: タイムアウト → 止まったが、途中経過はチェックポイントに保存されている
     次に実行するノード: ['reviews']
  ▶ 再開: app.invoke(None, config)  … 同じ thread_id を指定して続きから
     [ 2.5s →  4.5s] reviews     ✓ 良: 肩が疲れない / 悪: ポケットが少ない
     [ 4.5s →  6.5s] summary     ✓ 中価格帯に、軽さと防水を両立した商品の余地あり。ポケット
  要約: 中価格帯に、軽さと防水を両立した商品の余地あり。ポケット数で差をつける。価格は12,000円台を目安にする。
  かかった時間 6.5 秒 / モデル呼び出し 5 回 （競合 1・価格 1・口コミ 2）
  再開時に実行されたのは失敗した口コミ調査と要約だけ。成功した調査は保存済みの結果を使う

  比較: グラフなし 14.4 秒・7 回  →  グラフあり 6.5 秒・5 回

💡 処理をグラフにすると、依存関係のないノードは並列に動き（速い）、チェックポイントから失敗したところだけやり直せる（壊れても最初からにならない）。
```

## 見どころ

- (A) `[ 4.0s →  6.0s] reviews 💥 通信エラー` の後、2回目の実行で競合・価格も呼び直している
- (B) 3つの調査の開始時刻がほぼ同じ（並列）
- (B) `次に実行するノード: ['reviews']`: 成功した2つはチェックポイントに保存済み
- 最後の比較の行: 時間と回数の両方が減る

## 話すポイント（台本・3〜5分）

1. (A) の時刻を指して「2 秒ずつ積み上がる」「エラーで最初から」
2. (B) の時刻を指して「3 つ同時に始まっている」
3. 「次に実行するノード: reviews」を指して「成功した分は保存されている」
4. 締め: グラフにすると、速く・壊れても途中から

## つまずきやすい点

- 秒数は PC の速さで少し変わる（下の出力は一例）
- `--fast` を付けても待ち時間（1回 2 秒）は残る。速さを比べるデモなので意図どおり
- `ModuleNotFoundError: No module named 'langgraph'`: 仮想環境の python で実行しているか確認する

## 試してみよう

demo.py の `LATENCY` を 5 にして、直列と並列の差がどう広がるか見る。

## 素材（サンプルデータとプロンプトの全文）

すべて架空のデータです。実在の会社・個人とは関係ありません。

<details><summary><code>prompts.json</code>（全文）</summary>

```json
{
  "competitors": "架空の商品「軽量登山リュック」の競合商品を3つ挙げ、特徴を1行ずつ書いてください。",
  "prices": "架空の商品「軽量登山リュック」の価格帯を、低価格・中価格・高価格に分けて1行ずつ書いてください。",
  "reviews": "架空の商品「軽量登山リュック」に寄せられそうな良い口コミと悪い口コミを1つずつ書いてください。",
  "summary": "次の3つの調査結果をもとに、商品企画会議向けの要約を3行で書いてください。\n競合: {competitors}\n価格: {prices}\n口コミ: {reviews}"
}
```

</details>

<details><summary><code>fake_answers.json</code>（全文）</summary>

```json
{
  "competitors": "A社: 最軽量 / B社: 防水重視 / C社: 低価格",
  "prices": "低: 6,000円台 / 中: 12,000円台 / 高: 25,000円以上",
  "reviews": "良: 肩が疲れない / 悪: ポケットが少ない",
  "summary": "中価格帯に、軽さと防水を両立した商品の余地あり。ポケット数で差をつける。価格は12,000円台を目安にする。"
}
```

</details>

## ファイル

- `demo.py` … デモ本体
- `video.json` … 動画の字幕と表示タイミング（`python tools/make_video.py demos/06-graph-parallel-resume` で動画を作り直せる）
- `recording/run.ansi` … 録画に使った実行ログ（色付き）
- `sample_output.txt` … 上の「実際の出力」
