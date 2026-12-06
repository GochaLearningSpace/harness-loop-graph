# 3つの言葉の定義と出典（2026年12月時点）

3つとも 2025〜2026年に広まった新しい言葉で、**決まった1つの公式定義はまだありません**。
ここでは、よく引用される記事・公式ドキュメントの共通部分を取り、教材で使う定義を決めています。
出典に書かれていない部分は **「本リポジトリでの定義」** と明記しています。

## Harness Engineering（ハーネス・エンジニアリング）

| | 内容 |
|---|---|
| 出典での定義 | 「Agent = Model + Harness」。ハーネスはモデル以外のすべて（ループ、ツール、コンテキスト、安全制御、オーケストレーション）で、それを設計・改善するのがハーネス・エンジニアリング（arXiv 2609.00006。式自体は LangChain の 2026年初頭の連載が出どころとされる） |
| 実務での説明 | エンジニアの仕事は「コードを書く」から「エージェントの作業を制約・検証・修正する仕組み（ハーネス）を設計する」へ移る（OpenAI, 2026年2月） |
| **本リポジトリでの定義** | 1回のモデル呼び出し・ツール実行を安全・確実にする**器**：ツール定義、権限・ガードレール、出力検証、リトライ、ログ |

> 注意: 出典の「広い意味のハーネス」にはループやオーケストレーション（グラフ）も含まれます。
> 本リポジトリでは3つの役割を分けて教えるため、ハーネスを **「狭い意味（器）」** で使います。
> 広い意味で言えば「ハーネスの中にループとグラフがある」という関係になり、これは下の関係図と同じです。

## Loop Engineering（ループ・エンジニアリング）

| | 内容 |
|---|---|
| 出典での定義 | ユーザーが決めたゴールに向けて、AI エージェントを人の介入を最小にして繰り返し導くワークフロー（ループ）を設計すること（IBM） |
| 学術的な定義 | コーディングエージェントを繰り返し呼び出す自動の制御構造で、各実行は**機械的に確認できる停止条件**で区切られる（arXiv 2608.21884） |
| よく挙がる要素 | 実行をまたいで状態を持つ、作業したエージェントとは別に結果を確かめる、推論コストに上限を設ける、人が入るタイミングを決める |
| **本リポジトリでの定義** | **試す → 検証する → 直す** の反復と、その**停止条件**（成功・回数上限・停滞・予算）を設計すること |

## Graph Engineering（グラフ・エンジニアリング）

| | 内容 |
|---|---|
| 出典での定義 | AI アプリケーションを、エージェント・ツール・関数・ポリシー・評価器・人の判断を含む**実行可能なグラフ**として表すこと。制御フローをモデルの中からコードへ移す（DataCamp, Towards Data Science, Analytics Vidhya） |
| LangChain の見方 | 新しい考え方ではなく、信頼できるエージェントを作る確立した方法の最新の呼び名。ただし作業によってはグラフにせずハーネス内のエージェントに任せた方がよい（LangChain blog） |
| ループとの違い | ループ・エンジニアリングは1つのエージェントの反復を設計し、グラフ・エンジニアリングは**複数の反復どうしの連携**を設計する（DataCamp） |
| **本リポジトリでの定義** | 処理を **ノード（処理）・エッジ（遷移）・状態** のグラフで設計し、複数のループや役割をつなぐこと |

## 3つの関係（本リポジトリでの整理）

![3つの関係](images/relationship.svg)

- **Harness** = 器。1回1回のモデル呼び出しとツール実行を守る（何をしてよいか・何を信じてよいか）
- **Loop** = 時間方向。器の中で「試す→検証→直す」を回し、いつ止めるかを決める
- **Graph** = 構造方向。複数のループや役割（作成・審査・承認…）を、順番と条件でつなぐ

広い意味のハーネス（出典の定義）で言えば「ハーネスの中でループが回り、グラフが複数のループや役割をつなぐ」。
この関係そのものは、出典の定義を組み合わせた **本リポジトリでの整理** です。

## 出典

- Harness Engineering: Anatomy, Architecture, and Evolution of Coding Agents（arXiv 2609.00006）: https://arxiv.org/pdf/2609.00006
- OpenAI「Harness engineering: leveraging Codex in an agent-first world」（2026年2月）: https://openai.com/index/harness-engineering/
- Anthropic「Effective harnesses for long-running agents」: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- Anthropic「Building effective agents」（ワークフローとエージェント、evaluator-optimizer）: https://www.anthropic.com/engineering/building-effective-agents
- LangChain「Improving Deep Agents with harness engineering」: https://langchain.com/blog/improving-deep-agents-with-harness-engineering
- IBM「What is loop engineering?」: https://www.ibm.com/think/topics/loop-engineering
- Loop Engineering: Building Blocks, Adoption, and Impact（arXiv 2608.21884）: https://arxiv.org/pdf/2608.21884
- LangChain「3 years of graph engineering with LangGraph」: https://www.langchain.com/blog/3-years-of-graph-engineering-with-langgraph
- DataCamp「Graph engineering guide」: https://www.datacamp.com/tutorial/graph-engineering-guide
- Towards Data Science「Graph Engineering for AI Agents: From Prompts and Loops to Workflows」: https://towardsdatascience.com/graph-engineering-for-ai-agents-from-prompts-and-loops-to-workflows/
- Claude Code フック（公式ドキュメント）: https://code.claude.com/docs/en/hooks
- Claude Agent SDK（公式ドキュメント）: https://code.claude.com/docs/en/agent-sdk/overview
- LangGraph（公式ドキュメント）: https://docs.langchain.com/oss/python/langgraph/overview
