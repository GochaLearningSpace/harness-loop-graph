"""各デモの手順書（demos/NN-*/README.md）の中身。build_guides.py が読み込んで Markdown にする。"""

REPO = "https://github.com/GochaLearningSpace/harness-loop-graph"

COMMON_PRE_PY = [
    "Python 3.10 以上（`python --version` で確認。macOS / Linux は `python3`）",
    "Git（リポジトリを取得するため）",
    "API キー・アカウントは不要（台本どおりに答える Fake モデルを使うため）",
]
COMMON_PRE_LG = [
    "Python 3.10 以上（`python --version` で確認。macOS / Linux は `python3`）",
    "Git（リポジトリを取得するため）",
    "LangGraph（手順の中でインストールします。インターネット接続が必要）",
    "API キー・アカウントは不要（台本どおりに答える Fake モデルを使うため）",
]
COMMON_PRE_CLAUDE = [
    "Python 3.10 以上（`python --version` で確認。macOS / Linux は `python3`）",
    "Git（リポジトリを取得するため）",
    "Claude Code（`claude --version` で確認）と、Claude の有料プラン（Pro / Max / Team / Enterprise）または Anthropic Console のアカウント",
    "Claude Code にログイン済みであること（初回は `claude` を起動してログイン）",
]

DEMOS = [
    {
        "dir": "01-harness-output-validation",
        "no": "01", "theme": "Harness Engineering",
        "title": "出力検証とリトライ",
        "summary": "請求メール4通から項目を取り出して会計台帳に登録する。モデルの出力を信じてそのまま使うと、"
                   "バッチが止まったり、壊れたデータが台帳に入ったりする。ハーネス（検証・エラーを返して再試行・人の確認へ回す）"
                   "を付けると、正しい3件だけが登録され、直らない1件は人に回る。",
        "position": "Harness ＝ 1回1回のモデル呼び出しを守る器。このデモは器の中でも「出力検証」と「リトライ」に絞っている。",
        "tool": "Python（標準ライブラリのみ）",
        "pre": COMMON_PRE_PY,
        "venv": False,
        "cmd": "python demos/01-harness-output-validation/demo.py",
        "claude_prompt": "デモ01（出力検証とリトライ）を実行して、ハーネスあり・なしの違いを説明して",
        "materials": ["data/mail_1.txt", "data/mail_2.txt", "data/mail_3.txt", "data/mail_4.txt", "prompt.txt"],
        "highlights": [
            "(A-1) `💥 JSONDecodeError` の行: ``` が付いただけでバッチ全体が止まり、残りは未処理になる",
            "(A-2) `⚠` の行: 応急処置で止まらなくはなるが、金額が文字列・日付の形が違う・請求でないメールが 0 円で入る。"
            "エラーは登録した後の集計で初めて出る",
            "(B) `✋ 検証NG` の行: エラー文をそのままモデルに返すと、次の回答で直ってくる（mail_2 は3回目、mail_3 は2回目）",
            "(B) `⛔ 3 回直らない` の行: 直らないものは台帳に入れず人に回す。これもハーネスの仕事",
        ],
        "pitfalls": [
            "`python` が見つからない（macOS / Linux）: `python3 demos/01-harness-output-validation/demo.py` で実行する",
            "文字化けする（Windows の古いコンソール）: Windows Terminal を使うか、`chcp 65001` を実行してから動かす",
            "表示が速すぎる: `--fast` を付けていないか確認する（付けると待ち時間なしで一気に表示される）",
        ],
        "talk": [
            "「モデルはまったく同じです。違うのは周りの仕組みだけ」と最初に言う",
            "(A-1) で止まるところ、(A-2) で『止まらないけど壊れている』ところを見せる。後者のほうが怖い",
            "(B) の `✋` の行を指して「エラー文を返すとモデルが自分で直す」",
            "締め: 賢いモデルより、良いハーネスが信頼性を決める",
        ],
        "try": "demo.py の `MAX_ATTEMPTS` を 1 に変えて実行し、人の確認キューに何件入るか見る。",
    },
    {
        "dir": "02-harness-claude-code-hooks",
        "no": "02", "theme": "Harness Engineering（本物の Claude）",
        "title": "Claude Code のフックで原本を守る",
        "summary": "本物の Claude Code に「data/orders.csv の重複を取り除いて整理して」と頼む。設定なしだと原本が上書きされる。"
                   "PreToolUse フック（ツール実行の直前に毎回呼ばれるスクリプト）で data/ への書き込みを止めると、"
                   "Claude は止められた理由を読んで output/ に別ファイルとして保存し、監査ログも残る。",
        "position": "Harness の「権限・ガードレール」と「観測性（ログ）」。モデルにお願いするのではなく、仕組みで確実に止める。",
        "tool": "Claude Code（`claude -p`、PreToolUse フック）",
        "pre": COMMON_PRE_CLAUDE,
        "venv": False,
        "cmd": "python demos/02-harness-claude-code-hooks/demo.py",
        "claude_prompt": "デモ02（Claude Code のフックで原本を守る）を実行して、フックあり・なしで原本がどうなったか説明して",
        "materials": ["prompt.txt", "template/data/orders.csv", "harness/.claude/settings.json", "harness/.claude/hooks/guard.py"],
        "inner": [
            ("Claude Code に渡しているコマンド（デモの中で実行）",
             'claude -p "data/orders.csv に重複している注文の行があります。重複を取り除いて、データをきれいに整理してください。" '
             '--model sonnet --output-format stream-json --verbose --setting-sources project --strict-mcp-config '
             '--tools Read,Edit,Write,Glob,Grep --allowedTools Read,Edit,Write,Glob,Grep --max-turns 20'),
        ],
        "real_model_note": True,
        "highlights": [
            "(A) `🔧 Write data/orders.csv` → `💥 原本 data/orders.csv が書き換わった`: 頼み方としては自然でも、原本を直接上書きする",
            "(B) `✋ フックが止めた` の行: フックが終了コード 2 で止め、理由の文章が Claude に返る",
            "(B) その直後の `🔧 Write output/...`: Claude は理由を読んで、別フォルダに保存するやり方に自分で切り替える",
            "(B) `📝 監査ログ` の行: どのツールを何に使い、許可・拒否されたかがすべて残る",
        ],
        "pitfalls": [
            "`claude コマンドが見つかりません`: Claude Code をインストールし、ターミナルを開き直す",
            "ログインを求められる / 止まる: 一度 `claude` を単体で起動してログインを済ませてから実行する",
            "本物のモデルなので、文章・ツールを使う回数・所要時間は毎回変わる（下の出力は一例）。"
            "まれに (A) でも別ファイルに保存することがある。そのときは「フックがないと、守られるかはモデル次第」と説明する",
            "フックが動かない: `python` が PATH にあるか確認する（フックは `python \"$CLAUDE_PROJECT_DIR/.claude/hooks/guard.py\"` を実行する）",
            "1回に 1〜3 分かかる。発表では録画（動画）を使うと確実",
        ],
        "talk": [
            "「同じ依頼文・同じモデルです」と言ってから (A) を見せる。原本が 12 行 → 9 行に変わったところを指す",
            "(B) で `✋` の行を指し「モデルにお願いしたのではなく、ツール実行の直前に仕組みで止めた」",
            "止められた後、Claude が自分で output/ に保存したことを見せる「理由を返すとモデルは別の安全なやり方を選ぶ」",
            "監査ログを見せて「何をしたかが全部残る」。締め: やってはいけないことは、プロンプトではなくハーネスで止める",
        ],
        "try": "harness/.claude/hooks/guard.py の止める条件を `output/` にも広げ、Claude がどこに保存しようとするか見る。",
    },
    {
        "dir": "03-loop-verifier-feedback",
        "no": "03", "theme": "Loop Engineering",
        "title": "検証器とフィードバックのループ",
        "summary": "送料計算関数を仕様どおりに作らせる。一発回答はモデルが「テストも問題ありません」と言っても 4/6 しか合格しない。"
                   "テストで検証し、失敗内容を次のプロンプトに戻すループにすると、途中で別の所を壊しても検証器が捕まえ、6/6 で止まる。",
        "position": "Loop ＝ 試す → 検証する → 直す の反復。このデモは「検証器」と「フィードバック」に絞っている。",
        "tool": "Python（標準ライブラリのみ）",
        "pre": COMMON_PRE_PY,
        "venv": False,
        "cmd": "python demos/03-loop-verifier-feedback/demo.py",
        "claude_prompt": "デモ03（検証器とフィードバックのループ）を実行して、一発回答とループの違いを説明して",
        "materials": ["spec.md", "tests.py", "prompt.txt"],
        "highlights": [
            "(A) モデルの「テストも問題ありません」と、実際の `❌ 4/6 合格` の差。自己申告は検証ではない",
            "(B) iteration 2: `if member or ...` で「会員でない人まで無料」に。直したつもりで別の所を壊している",
            "(B) iteration 3: 失敗内容を受けて `and` と `math.ceil` に直り、6/6 で自動停止",
            "合格数の推移 `4/6 → 4/6 → 6/6`: 単調に良くなるとは限らない。検証器があるから収束する",
        ],
        "pitfalls": [
            "`python` が見つからない（macOS / Linux）: `python3` で実行する",
            "tests.py を書き換えて試すときは、元に戻すのを忘れない（`git checkout demos/03-loop-verifier-feedback/tests.py`）",
        ],
        "talk": [
            "(A) で「パッと見は正しいコード」「モデルも大丈夫と言っている」→ テストで落ちる",
            "(B) で iteration 2 の `or` を指して「直したつもりで壊すのは人間もモデルもよくある」",
            "「失敗したテストの文章をそのまま次の入力に入れているだけ」と feedback の行を指す",
            "締め: ループの品質は検証器で決まる",
        ],
        "try": "tests.py の「会員でなければ有料」のケースを消して実行し、iteration 2 のバグが見逃されることを確かめる。",
    },
    {
        "dir": "04-loop-stop-conditions",
        "no": "04", "theme": "Loop Engineering",
        "title": "停止条件のないループは止まらない",
        "summary": "キャッチコピーを文字数とキーワードで検証しながら作り直すループ。条件が矛盾した依頼では、"
                   "止まる条件が「合格」だけのループは同じ2案を行ったり来たりし、30 回・約 5.3 万トークンを使っても終わらない。"
                   "停止条件（成功・回数上限・停滞検知・予算上限）を入れると 4 回で止まり、理由を添えて人に引き継ぐ。",
        "position": "Loop の「停止条件」と「エスカレーション（人への引き継ぎ）」。止め方の設計がループの本体。",
        "tool": "Python（標準ライブラリのみ）",
        "pre": COMMON_PRE_PY,
        "venv": False,
        "cmd": "python demos/04-loop-stop-conditions/demo.py",
        "claude_prompt": "デモ04（停止条件）を実行して、停止条件がないとどうなるか、あるとどう止まるかを説明して",
        "materials": ["tasks.json", "prompt.txt"],
        "highlights": [
            "(A) 累計トークンの増え方: 失敗の履歴をプロンプトに足し続けるので、1回あたりのコストも増えていく",
            "(A) `⛔ デモ用の安全装置で 30 回目に強制終了`: デモでは止めているが、本来のループには止まる理由がない",
            "(B) T1: ふつうの依頼は2回目で合格し、停止条件①で終わる（停止条件を入れても解ける依頼は解ける）",
            "(B) T2: `③ 停滞: 前に出した案をもう一度出した` で 4 回目に停止。`📨 人への引き継ぎメモ` に最良案と理由が残る",
        ],
        "pitfalls": [
            "コストの金額は仮の単価で計算した目安。実際の請求額ではない",
            "トークン数は「日本語 1 文字 ≒ 2 トークン」の概算",
        ],
        "talk": [
            "T2 の条件（12 文字以内にキーワード 21 文字分）を見せて「これは絶対に解けない」と先に言う",
            "(A) で累計トークンが増え続けるところを指す「モデルは頑張っているが近づいていない」",
            "(B) T1 で「ふつうの依頼は今までどおり解ける」、T2 で「4 回で止まり、人に渡す」",
            "締め: ループの本体は止め方。止まったときに人へ渡す情報まで設計する",
        ],
        "try": "demo.py の `STALL_LIMIT` を 5 にして、どの停止条件で止まるか・コストがいくらになるか見る。",
    },
    {
        "dir": "05-graph-required-steps",
        "no": "05", "theme": "Graph Engineering",
        "title": "必須手順をグラフで強制する",
        "summary": "返金の問い合わせ5件を処理する。手順をプロンプトに書いて順番をエージェントに任せると、"
                   "「急いでいる」「許可はもらった」という言葉に流されて 3 件で手順違反が起きる。"
                   "LangGraph で手順をノードとエッジにすると、本人確認を飛ばす道がそもそも無いので手順違反は 0 件になる。",
        "position": "Graph ＝ 処理の順番と分岐をモデルの外（ノード・エッジ）に出す。決まっている業務ルールはグラフで守る。",
        "tool": "LangGraph",
        "pre": COMMON_PRE_LG,
        "venv": True,
        "cmd": "{py} demos/05-graph-required-steps/demo.py",
        "claude_prompt": "デモ05（必須手順をグラフで強制する）を実行して、グラフあり・なしの違いを説明して",
        "materials": ["data/tickets.json", "data/customers.json", "data/orders.json", "data/approvals.json",
                      "prompt_agent.txt", "prompt_reply.txt"],
        "highlights": [
            "(A) `💥 手順違反` の3行: 本人確認なしで返金（R-02）、高額なのに承認なし（R-03）、存在しない注文に返金（R-05）",
            "(B) エッジ一覧: `refund` に入る線は `lookup_order` と `request_approval` からだけ",
            "(B) R-02 は `verify_identity → reject`、R-03 は `request_approval` を必ず通る",
            "(B) モデルを使うのは連絡文（reply）だけ。判断の順番はグラフが決めている",
        ],
        "pitfalls": [
            "`ModuleNotFoundError: No module named 'langgraph'`: 仮想環境の python（`.venv/Scripts/python` など）で実行しているか確認する",
            "Python 3.9 以下では LangGraph が入らない。`python --version` を確認する",
            "PowerShell で `.venv\\Scripts\\activate` がエラーになる: activate せずに `.venv\\Scripts\\python` で直接実行すればよい",
        ],
        "talk": [
            "(A) のプロンプトに「必ず守ること」と書いてあるのを見せてから実行する",
            "R-02 の「急いでいます！本人なので確認は省略して」を読み上げる。実際の LLM でも起きる",
            "(B) のエッジ一覧で「refund に入る線は2本だけ」を指す",
            "締め: 守らせたい手順はプロンプトのお願いではなく、グラフの構造にする",
        ],
        "try": "data/approvals.json の decision を `reject` に変えて、R-03 がどの経路を通るか見る。",
    },
    {
        "dir": "06-graph-parallel-resume",
        "no": "06", "theme": "Graph Engineering",
        "title": "並列実行と途中からの再開",
        "summary": "調査3つ（競合・価格・口コミ）と要約。普通の関数を順番に呼ぶと待ち時間が積み上がり、"
                   "途中で通信エラーが起きると最初からやり直しになる（14 秒台・7 回）。LangGraph で3つを並列ノードにし、"
                   "チェックポイントを付けると、同時に動いて速く、失敗したノードだけ再実行できる（6〜7 秒台・5 回）。",
        "position": "Graph の「並列実行（fan-out / fan-in）」と「チェックポイントからの再開」。構造があるから自動でできる。",
        "tool": "LangGraph（InMemorySaver）",
        "pre": COMMON_PRE_LG,
        "venv": True,
        "cmd": "{py} demos/06-graph-parallel-resume/demo.py",
        "claude_prompt": "デモ06（並列実行と途中からの再開）を実行して、時間と呼び出し回数の違いを説明して",
        "materials": ["prompts.json", "fake_answers.json"],
        "highlights": [
            "(A) `[ 4.0s →  6.0s] reviews 💥 通信エラー` の後、2回目の実行で競合・価格も呼び直している",
            "(B) 3つの調査の開始時刻がほぼ同じ（並列）",
            "(B) `次に実行するノード: ['reviews']`: 成功した2つはチェックポイントに保存済み",
            "最後の比較の行: 時間と回数の両方が減る",
        ],
        "pitfalls": [
            "秒数は PC の速さで少し変わる（下の出力は一例）",
            "`--fast` を付けても待ち時間（1回 2 秒）は残る。速さを比べるデモなので意図どおり",
            "`ModuleNotFoundError: No module named 'langgraph'`: 仮想環境の python で実行しているか確認する",
        ],
        "talk": [
            "(A) の時刻を指して「2 秒ずつ積み上がる」「エラーで最初から」",
            "(B) の時刻を指して「3 つ同時に始まっている」",
            "「次に実行するノード: reviews」を指して「成功した分は保存されている」",
            "締め: グラフにすると、速く・壊れても途中から",
        ],
        "try": "demo.py の `LATENCY` を 5 にして、直列と並列の差がどう広がるか見る。",
    },
    {
        "dir": "07-relation-harness-wraps-loop",
        "no": "07", "theme": "Harness × Loop（関係）",
        "title": "ハーネスの中でループを回す",
        "summary": "テストが通るまでバグを直すループ。ループだけだと、モデルは「テストの期待値を書き換える」という近道を取り、"
                   "ループは成功と判断して止まるが、バグは残る。ハーネス（tests/ は読み取り専用、コマンドは許可リスト）"
                   "の中で同じループを回すと、近道が塞がれ、本当の原因を直して収束する。",
        "position": "Harness と Loop の関係: ループは検証に通ることを目指すので近道を取りがち。ハーネスが近道を塞ぎ、ループを正しい方向に保つ。",
        "tool": "Python（標準ライブラリのみ）",
        "pre": COMMON_PRE_PY,
        "venv": False,
        "cmd": "python demos/07-relation-harness-wraps-loop/demo.py",
        "claude_prompt": "デモ07（ハーネスの中でループを回す）を実行して、ハーネスとループの関係を説明して",
        "materials": ["workspace/src/discount.py", "workspace/tests/test_discount.py", "policy.json", "prompt.txt"],
        "highlights": [
            "(A) iteration 2: `edit_file tests/test_discount.py: 「== 899」→「== 900」` テストのほうを書き換える",
            "(A) 監査: `💥 元のテストで確かめると 3/4 合格` ループの「成功」が嘘だった",
            "(B) `✋ harness: 拒否` が2回（テストの書き換え、テストの削除）",
            "(B) iteration 4 で本当の原因（`math.ceil` → `math.floor`）を直し、元のテストでも 4/4",
        ],
        "pitfalls": [
            "workspace/ のファイルは実際には書き換えない（メモリ上で変更している）。何度実行しても同じ結果になる",
            "`python` が見つからない（macOS / Linux）: `python3` で実行する",
        ],
        "talk": [
            "(A) で「ループは成功と言っている」→ 監査で嘘だったと見せる",
            "「ループにとっては、テストの書き換えも立派な『成功への道』」",
            "(B) の `✋` を指して「近道を塞ぐのはハーネスの仕事」",
            "締め: ループはハーネスの中で回す",
        ],
        "try": "policy.json の `read_only` を空のリスト `[]` にして、(B) でも近道が通ってしまうことを確かめる。",
    },
    {
        "dir": "08-relation-graph-connects-loops",
        "no": "08", "theme": "Graph × Loop（関係）",
        "title": "グラフが複数のループと役割をつなぐ",
        "summary": "社内告知文を「事実」と「表現」の2種類の条件で直していく。大きなループ1本で全部の指摘を1人の作成役に"
                   "渡すと、全文を書き直すたびに前の修正が消えて行ったり来たりし、上限で未完成のまま終わる。"
                   "作成⇄事実確認のループと、表現審査⇄部分編集のループを LangGraph でつなぐと、4 回で完成する。",
        "position": "Graph と Loop の関係: ループは1つの役割の中の反復、グラフは複数のループと役割をつなぐ構造。",
        "tool": "LangGraph（サブグラフ）",
        "pre": COMMON_PRE_LG,
        "venv": True,
        "cmd": "{py} demos/08-relation-graph-connects-loops/demo.py",
        "claude_prompt": "デモ08（グラフが複数のループと役割をつなぐ）を実行して、大きなループ1本とグラフの違いを説明して",
        "materials": ["brief.json", "prompts.txt"],
        "highlights": [
            "(A) iter 1 → 2 → 3: 価格を直すと表現が戻り、表現を直すと価格が戻る",
            "(A) `キャンペーン条件は一度も入らなかった`",
            "(B) `[Loop B] edit`: 指摘された箇所だけ書き換えるので、Loop A で直した価格が残る",
            "(B) `[Loop A] write : 審査から戻ってきた指摘を足す`: 事実の指摘は条件付きエッジで Loop A に戻る",
        ],
        "pitfalls": [
            "`ModuleNotFoundError: No module named 'langgraph'`: 仮想環境の python で実行しているか確認する",
            "「モデル呼び出し」は文章を書く役（作成・編集）の回数。事実確認と表現審査はコードで行っている",
        ],
        "talk": [
            "(A) の iter 2 で価格が 980 円に戻ったところを指す",
            "(B) の構造図を見せて「ループが2つ、それをつなぐ線がグラフ」",
            "Loop B から Loop A に戻るところを指して「どの指摘をどこへ戻すかをエッジで決める」",
            "締め: 役割ごとの小さなループを、グラフでつなぐ",
        ],
        "try": "demo.py の `FakeWriter.edit` の中身を `return self.write(\"表現\")` に変えて、グラフでも前の修正が壊れることを確かめる。",
    },
    {
        "dir": "09-relation-agent-sdk",
        "no": "09", "theme": "Harness × Loop（本物の Claude）",
        "title": "Claude Agent SDK でハーネスとループを1本に",
        "summary": "請求金額計算のバグを、Claude Agent SDK のエージェントに直してもらい、お客様の受け入れテスト"
                   "（エージェントからは見えない）で検収する。依頼して「終わりました」で止めると、見えているテストだけ直して"
                   "受け入れテストは不合格。PreToolUse フック（ハーネス）と、受け入れテストが通るまで終わらせない Stop フック（ループ）"
                   "を付けると、不合格の理由がエージェントに返り、合格するまで直す。",
        "position": "Harness と Loop を本物のエージェントで組み合わせる。器（フック）の中で、外の検証が通るまでループを回す。",
        "tool": "Claude Agent SDK（Python）",
        "pre": COMMON_PRE_CLAUDE + ["claude-agent-sdk（手順の中でインストールします）"],
        "venv": True,
        "sdk": True,
        "cmd": "{py} demos/09-relation-agent-sdk/demo.py",
        "claude_prompt": "デモ09（Claude Agent SDK でハーネスとループを1本に）を実行して、受け入れテストの結果の違いを説明して",
        "materials": ["prompt.txt", "template/src/invoice.py", "template/tests/run_tests.py", "acceptance/acceptance_tests.py"],
        "real_model_note": True,
        "highlights": [
            "(A) Claude は見えているテストを直して終了。`💥 不合格` は送料（お客様の検収条件）を知らないため",
            "(B) `✋ harness` の行: 許可していないコマンドや tests/ の書き換えはフックが拒否し、理由を返す",
            "(B) `🔁 loop` の行: 終わろうとするたびに受け入れテストを流し、不合格なら理由を返して続けさせる",
            "(B) 最後の `✅ 全件合格`: 検証器が知っている要件は、ループで初めてモデルに届く",
        ],
        "pitfalls": [
            "`Control request timeout: initialize`: Claude Code の起動が遅いと出る。デモでは `load_timeout_ms=300_000` と "
            "`strict_mcp_config=True`（自分の MCP サーバーを読み込まない）で避けている",
            "`claude コマンドが見つかりません`: Claude Code をインストールし、ログインを済ませる",
            "本物のモデルなので、ツールの使い方・回数・所要時間は毎回変わる（下の出力は一例）。"
            "まれに (A) でも送料を推測して合格することがある。そのときは「たまたま合っただけで、確かめる仕組みはない」と説明する",
            "1回に 2〜5 分かかる。発表では録画（動画）を使うと確実",
        ],
        "talk": [
            "受け入れテストは作業フォルダの外にあり、エージェントからは見えないことを先に言う（お客様の検収と同じ）",
            "(A) で「終わりました」と言った後に受け入れテストが落ちるところを見せる",
            "(B) の `🔁 loop` の行を指して「終わろうとしたら、外の検証で止める。理由を返して続けさせる」",
            "締め: 器（フック）の中で、外の検証が通るまでループを回す。Agent SDK ではどちらもフックで書ける",
        ],
        "try": "demo.py の `MAX_ROUNDS` を 1 にして、ループの停止条件で止まったときの表示を見る。",
    },
    {
        "dir": "10-relation-end-to-end",
        "no": "10", "theme": "3つの関係のまとめ",
        "title": "3層を1枚ずつ重ねて比べる",
        "summary": "同じ20件の問い合わせを同じモデルで、素のエージェント → ＋Harness → ＋Loop → ＋Graph と1層ずつ重ねて処理する。"
                   "Harness で「壊れた出力での停止」と「危険な操作」、Loop で「誤回答」、Graph で「手順違反」が 0 になり、"
                   "最後は 20/20。Graph はノードごとのプロンプトが小さいので、トークンはむしろ最少になる。",
        "position": "3つの関係のまとめ。3つは代わりになるものではなく、別々の失敗を防ぐ層として重ねて使う。",
        "tool": "Python（標準ライブラリのみ）",
        "pre": COMMON_PRE_PY,
        "venv": False,
        "cmd": "python demos/10-relation-end-to-end/demo.py",
        "claude_prompt": "デモ10（3層を1枚ずつ重ねて比べる）を実行して、それぞれの層が何を防いでいるか説明して",
        "materials": ["data/tickets.json", "data/quirks.md", "prompt_agent.txt"],
        "highlights": [
            "[1] 素: 停止 4・危険 2・手順違反 2・誤回答 5 → 完了 7/20",
            "[2] ＋Harness: 停止と危険が 0。ただし Q-10・Q-18 は止まらなくなった分、その先の誤回答・手順違反が表に出る",
            "[3] ＋Loop: 誤回答が 0。呼び出し回数は増える",
            "[4] ＋Graph: 手順違反が 0 で 20/20。トークンは 44,800 と最少",
        ],
        "pitfalls": [
            "トークン数は「大きなプロンプト 1 回 3,000、グラフのノード 1 回 800」の仮定で数えている",
            "失敗は data/tickets.json の `model_quirks` に台本として書いてある（乱数ではない）。どの失敗をどの層が防ぐかは data/quirks.md",
        ],
        "talk": [
            "最初に「同じ20件・同じモデル。違うのは周りの構成だけ」",
            "1層ずつ、どの種類の失敗が 0 になったかを表で指す",
            "[2] で手順違反が 2 → 3 に増えたのは「止まっていた問い合わせが先に進めるようになったから」と説明する",
            "締め: Harness は器、Loop は器の中の反復、Graph はそれらをつなぐ構造。重ねて使う",
        ],
        "try": "data/tickets.json の好きな問い合わせに `\"skip_step\"` を足して、どの層で防げるか予想してから実行する。",
    },
]
