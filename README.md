# Harness / Loop / Graph Engineering 入門

**日本語** | [English](README.en.md)

![Harness・Loop・Graph の関係](docs/images/relationship.svg)

**Harness（器）の中で Loop（試す→検証→直す）が回り、Graph（構造）が複数のループや役割をつなぐ。**
定義と出典は [docs/00_definitions.md](docs/00_definitions.md) にまとめています。

## 研修・紹介用デモ 10本（各3〜5分・動画と手順書つき）

どのデモも「**無い場合**（失敗する・遅い・壊れる）」と「**有る場合**」を同じ入力で並べて見せます。

| # | タイトル | 何が分かるか | 使うツール | 動画 | 手順書 |
|---|---|---|---|---|---|
| 01 | [出力検証とリトライ](demos/01-harness-output-validation/) | **Harness** 無し: 壊れた JSON や項目漏れがそのまま登録される／有り: 検証→エラーを返して再試行→正しい形だけ通る | Python（API キー不要） | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/01-harness-output-validation/video.mp4)<br>[ドライブ](https://drive.google.com/file/d/1XEEc8RsbUzDCLqjLLs_-epfXWUIEuQfc/view?usp=sharing) | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/01-harness-output-validation/README.md)<br>[ドキュメント](https://docs.google.com/document/d/1KNCKzl-cCDEBmHYlA4iR_QYzRXtx3IRl7UPvB8X04_M/edit?usp=sharing) |
| 02 | [Claude Code のフックで原本を守る](demos/02-harness-claude-code-hooks/) | **Harness** 無し: 「整理して」で原本データが上書きされる／有り: PreToolUse フックが書き込みを止め、別フォルダに出力・監査ログが残る | Claude Code | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/02-harness-claude-code-hooks/video.mp4)<br>[ドライブ](https://drive.google.com/file/d/1gNK-ERcBx-elJFUxmkMucaTJVngY9eyO/view?usp=sharing) | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/02-harness-claude-code-hooks/README.md)<br>[ドキュメント](https://docs.google.com/document/d/1nDKzLAfgm-TOZ7EBqoeWMq8vud9mkdnCNwLQfYPS7l0/edit?usp=sharing) |
| 03 | [検証器とフィードバックのループ](demos/03-loop-verifier-feedback/) | **Loop** 無し: 一発回答は見た目が正しくてもテストで落ちる／有り: テスト結果を次の入力に戻して全件合格まで直す | Python（API キー不要） | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/03-loop-verifier-feedback/video.mp4)<br>[ドライブ](https://drive.google.com/file/d/1slD8p4CCy6KcBWuGX2Jzf6Im5s9xT2pm/view?usp=sharing) | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/03-loop-verifier-feedback/README.md)<br>[ドキュメント](https://docs.google.com/document/d/1v_Lu3s_vLIPq_ZzG0kfHaE0LGpmBCyG8-kvYs99DKIU/edit?usp=sharing) |
| 04 | [停止条件のないループは止まらない](demos/04-loop-stop-conditions/) | **Loop** 無し: 同じ失敗を繰り返しコストが膨らむ／有り: 回数上限・停滞検知・予算上限で止めて人に引き継ぐ | Python（API キー不要） | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/04-loop-stop-conditions/video.mp4)<br>[ドライブ](https://drive.google.com/file/d/16Cd-3QoBezKASKdiXKVQeUpcdoCK2_Qu/view?usp=sharing) | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/04-loop-stop-conditions/README.md)<br>[ドキュメント](https://docs.google.com/document/d/1KjbOukF6thmK_ztQBXsgaihNvVTUeGjJZRq7IOHRxTk/edit?usp=sharing) |
| 05 | [必須手順をグラフで強制する](demos/05-graph-required-steps/) | **Graph** 無し: 1つのプロンプトに手順を書いても本人確認が抜ける／有り: 本人確認ノードを通らないと返金ノードへ進めない | LangGraph | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/05-graph-required-steps/video.mp4)<br>[ドライブ](https://drive.google.com/file/d/1O-GatLHnesxFaPIOeD07YaHp8L1Ok-tJ/view?usp=sharing) | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/05-graph-required-steps/README.md)<br>[ドキュメント](https://docs.google.com/document/d/1AKzJU5qsjeUGWnFtcPwFwXFxG60AgKY6OwHRBPeTSoA/edit?usp=sharing) |
| 06 | [並列実行と途中からの再開](demos/06-graph-parallel-resume/) | **Graph** 無し: 3つの調査を直列で待ち、途中で落ちると最初からやり直し／有り: 並列で速く、チェックポイントから再開 | LangGraph | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/06-graph-parallel-resume/video.mp4)<br>[ドライブ](https://drive.google.com/file/d/1YZewl_gsiWLK4-fFMiWncN3LRsimTzpU/view?usp=sharing) | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/06-graph-parallel-resume/README.md)<br>[ドキュメント](https://docs.google.com/document/d/1RvDGaEYKKh-eilOAxE7Aed7r7WYPh_XNb5zrM3D4J6s/edit?usp=sharing) |
| 07 | [ハーネスの中でループを回す](demos/07-relation-harness-wraps-loop/) | **Harness × Loop** ループだけだと「テストを書き換えて合格」という近道を取る／ハーネスが近道を塞ぎ、正しい修正に収束する | Python（API キー不要） | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/07-relation-harness-wraps-loop/video.mp4)<br>[ドライブ](https://drive.google.com/file/d/1rk56Ly4Nh18S4OikmBJdleAegjsuKnDV/view?usp=sharing) | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/07-relation-harness-wraps-loop/README.md)<br>[ドキュメント](https://docs.google.com/document/d/1OZmeTmByp7JYlJ-vtE4TY2y7uns7w6K7xZTvb2QongQ/edit?usp=sharing) |
| 08 | [グラフが複数のループと役割をつなぐ](demos/08-relation-graph-connects-loops/) | **Graph × Loop** 1本の大ループに全役割を詰めると指摘が消えて上限切れ／作成ループとレビューループをグラフでつなぐと収束 | LangGraph | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/08-relation-graph-connects-loops/video.mp4)<br>[ドライブ](https://drive.google.com/file/d/1FkexlKxM4B9ypx3najr-USLKob_3-5LO/view?usp=sharing) | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/08-relation-graph-connects-loops/README.md)<br>[ドキュメント](https://docs.google.com/document/d/1W_uZIB6SPB0hpXJ_4R2odeplJXvko9ZdhInfjF_QyqQ/edit?usp=sharing) |
| 09 | [Claude Agent SDK でハーネスとループを1本に](demos/09-relation-agent-sdk/) | **Harness × Loop（本物の Claude）** 無し: 見えるテストだけ直して「完了」→受け入れテスト不合格／有り: PreToolUse フック（ハーネス）＋受け入れテストが通るまで終わらせない Stop フック（ループ）で合格まで直す | Claude Agent SDK | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/09-relation-agent-sdk/video.mp4)<br>[ドライブ](https://drive.google.com/file/d/1S0ZwMtillk7DImDbaUNU7gLVCCv8iRj7/view?usp=sharing) | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/09-relation-agent-sdk/README.md)<br>[ドキュメント](https://docs.google.com/document/d/1RXi_GJFNZ8kM2oq95Jge_wniyYK8tSGZ6_zJLQ13Us8/edit?usp=sharing) |
| 10 | [3層を1枚ずつ重ねて比べる](demos/10-relation-end-to-end/) | **3つの関係のまとめ** 同じ20件の問い合わせを「素」「+Harness」「+Loop」「+Graph」で処理し、成功率・危険操作・コストを表で比較 | Python（API キー不要） | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/10-relation-end-to-end/video.mp4)<br>[ドライブ](https://drive.google.com/file/d/1jDxFtfEy-Wsf1G_d73ExC28fP6peQgU4/view?usp=sharing) | [GitHub](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/10-relation-end-to-end/README.md)<br>[ドキュメント](https://docs.google.com/document/d/19eMSRs3sAnJhG-uDXQu6QXKdYxqR7qP2o2sgKkc_viI/edit?usp=sharing) |

- 01・03・04・07・10 は Python だけで動きます（台本どおりに答える Fake モデル。毎回同じ結果）
- 05・06・08 は LangGraph が必要です（Fake モデル。API キー不要）
- 02・09 は本物の Claude を使います（Claude Code へのログインが必要。結果は毎回少し変わります）

---

## これまでの短いデモ（各1分）

AI エージェント開発で重要な3つの設計観点を、**各1分程度のデモ**で体験する教材です。

| # | テーマ | ひとことで | デモ |
|---|---|---|---|
| 1 | [Harness Engineering](docs/01_harness_engineering.md) | モデルの**周りの仕組み**（検証・権限・リトライ・ログ）を設計する | `demos/harness_demo.py` |
| 2 | [Loop Engineering](docs/02_loop_engineering.md) | **試す→検証→直す** の反復と停止条件を設計する | `demos/loop_demo.py`<br>`demos/loop_vs_langgraph_demo.py`（同じループを LangGraph で書いた比較版） |
| 3 | [Graph Engineering](docs/03_graph_engineering.md) | 処理フローを**ノード・エッジ・状態**のグラフで設計する | `demos/graph_demo.py`<br>`demos/langgraph_demo.py`（LangGraph + LangChain 版・見える化） |
| 4 | [Graph Engineering と GUI ツール](docs/04_graph_tools.md) | Dify / Copilot Studio / n8n などは**グラフを GUI で描く道具** | `gui/n8n/support_flow.json`（無料の n8n で動かす GUI 版） |

```
 Graph（構造）   ┌─ classify ─▶ draft ─▶ review ─┐
                 │                 ▲        │    │
 Loop（反復）    │                 └─revise─┘    ▼
                 │                              send
 Harness（器）   └ 各ノードのモデル呼び出しを 検証・権限・リトライ で包む
```

## Claude Code で動かす（おすすめ）

clone したフォルダで Claude Code を起動し、自然言語で頼むだけでデモを実行・解説します。

```bash
git clone https://github.com/GochaLearningSpace/harness-loop-graph.git
cd harness-loop-graph
claude
```

初回起動時に「このフォルダを信頼しますか」と聞かれたら **Yes** を選んでください（信頼しないと `.claude/settings.json` の許可設定が効きません）。

依頼の例:
- 「ハーネスのデモを見せて」
- 「ループと LangGraph の違いが分かるデモを動かして」（LangGraph のインストールも自動で行います）
- 「全部順番に見せて」
- `/demo harness`、`/demo langgraph` などのスラッシュコマンドも使えます

設定ファイル:
- `CLAUDE.md` … デモ一覧、実行方法、説明の仕方
- `.claude/settings.json` … 各デモの実行コマンド（決め打ちの完全一致のみ）を確認なしで実行できるよう許可。
  `pip install` などのセットアップは安全のため毎回確認が出ます
- `.claude/skills/demo/SKILL.md` … `/demo` コマンド

## 動かし方（手動）

必要なもの: **Python 3.9+ のみ**（外部ライブラリ・API キー不要）
※ LangGraph 版のみ Python 3.10+ と `requirements-langgraph.txt` のインストールが必要です

```bash
# 個別に実行（発表用のテンポで表示）
python demos/harness_demo.py
python demos/loop_demo.py
python demos/graph_demo.py

# 3つ続けて実行（Enter で次へ）
python demos/run_all.py

# 待ち時間なしで一気に表示
python demos/run_all.py --fast
```

### LangGraph + LangChain 版（グラフの見える化）

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements-langgraph.txt

python demos/langgraph_demo.py --open   # 実行後、通過経路を色付けした図をブラウザで開く
```

ターミナルに ASCII のグラフ図とノードごとの実行トレースを表示し、`output/langgraph_flow.html` に Mermaid 図を出力します。
図では、入力ごとに実際に通ったノードが黄色で表示されます。こちらも API キーは不要です。

![LangGraph 実行の見える化](docs/images/langgraph_flow.png)

### GUI 版（n8n・無料・API キー不要）

```bash
docker run -it --rm -p 5678:5678 n8nio/n8n     # または Node.js 24 系で: npx n8n（26 は不可）
```

http://localhost:5678 を開き、`gui/n8n/support_flow.json` をインポートして **Execute** を押すだけです。

![n8n で動かした問い合わせ対応フロー](docs/images/n8n_flow.png)
手順と台本は [docs/04_graph_tools.md](docs/04_graph_tools.md) を参照してください。

> デモの「モデル」は、再現性のため台本どおりに応答する Fake モデルです。
> 毎回同じ結果になるので、説明会・研修でも安心して使えます。
> 本物の LLM（Claude API など）に差し替えても、ハーネス・ループ・グラフの構造はそのまま使えます。

## 進め方の例（約10分）

| 時間 | 内容 |
|---|---|
| 0:00 | 導入: 「エージェントの性能 = モデル × 周りの設計」 |
| 1:00 | Harness: 説明（1分）→ デモ（1分） |
| 3:00 | Loop: 説明（1分）→ デモ（1分） |
| 5:00 | Graph: 説明（1分）→ デモ（1分） |
| 7:00 | まとめ: 3つの関係（Graph の中に Loop、各ノードに Harness） |
| 8:00 | 質疑 |

各ドキュメントに **「話すポイント（台本）」** と **「コードの見どころ」** を載せています。

## ファイル構成

```
.
├── README.md
├── README.en.md            # 英語版 README
├── CLAUDE.md               # Claude Code 用の指示
├── .claude/                # Claude Code の設定と /demo スキル
├── docs/
│   ├── 01_harness_engineering.md
│   ├── 02_loop_engineering.md
│   ├── 03_graph_engineering.md
│   ├── 04_graph_tools.md       # Dify / Copilot Studio / n8n との関係
│   └── images/
├── demos/
│   ├── _common.py         # 色付き出力・テンポ調整
│   ├── harness_demo.py
│   ├── loop_demo.py
│   ├── graph_demo.py      # 自作ミニエンジン版（標準ライブラリのみ）
│   ├── langgraph_demo.py  # LangGraph + LangChain 版（見える化）
│   ├── loop_vs_langgraph_demo.py  # while ループと LangGraph の比較
│   └── run_all.py
├── gui/
│   └── n8n/support_flow.json  # n8n にインポートする GUI 版ワークフロー
└── requirements-langgraph.txt
```

## ハンズオン課題（任意）
1. **Harness**: `ALLOWED_RISK = {"read", "write"}` に変えて実行し、何が起きるか確認する
2. **Loop**: `TESTS` に `(([1, 2],), 1.5)` を追加しても通るか、`max_iters=1` にするとどうなるか確認する
3. **Graph**: 「解約」の問い合わせを扱う `cancel` ルートを追加し、Mermaid 図に反映されることを確認する
