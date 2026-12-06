# デモ02: Claude Code のフックで原本を守る

**Harness Engineering（本物の Claude）** ／ 使うツール: Claude Code（`claude -p`、PreToolUse フック） ／ 所要 3〜5 分

本物の Claude Code に「data/orders.csv の重複を取り除いて整理して」と頼む。設定なしだと原本が上書きされる。PreToolUse フック（ツール実行の直前に毎回呼ばれるスクリプト）で data/ への書き込みを止めると、Claude は止められた理由を読んで output/ に別ファイルとして保存し、監査ログも残る。

**3つの関係の中での位置づけ:** Harness の「権限・ガードレール」と「観測性（ログ）」。モデルにお願いするのではなく、仕組みで確実に止める。
（定義と関係図は [docs/00_definitions.md](../../docs/00_definitions.md)）

- 動画（GitHub）: [video.mp4](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/02-harness-claude-code-hooks/video.mp4)
- 動画（Google ドライブ）: [開く](https://drive.google.com/file/d/1gNK-ERcBx-elJFUxmkMucaTJVngY9eyO/view?usp=sharing)
- 手順書（GitHub）: [このページ](https://github.com/GochaLearningSpace/harness-loop-graph/blob/main/demos/02-harness-claude-code-hooks/README.md)
- 手順書（Google ドキュメント）: [開く](https://docs.google.com/document/d/1nDKzLAfgm-TOZ7EBqoeWMq8vud9mkdnCNwLQfYPS7l0/edit?usp=sharing)

> このデモは本物の Claude を使います。文章・ツールの使い方・所要時間は毎回変わります。下の「実際の出力」は、録画に使った実行のログをそのまま載せたものです。

## 前提（必要なアカウント・インストール）

- Python 3.10 以上（`python --version` で確認。macOS / Linux は `python3`）
- Git（リポジトリを取得するため）
- Claude Code（`claude --version` で確認）と、Claude の有料プラン（Pro / Max / Team / Enterprise）または Anthropic Console のアカウント
- Claude Code にログイン済みであること（初回は `claude` を起動してログイン）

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

4. Claude Code にログインできているか確かめる（`OK` などの返事が出ればよい）。

   ```bash
   claude -p "OKとだけ答えて"
   ```

5. デモを実行する（Windows）。発表用のテンポで表示される。

   ```powershell
   python demos/02-harness-claude-code-hooks/demo.py
   ```

6. （macOS / Linux の場合は、前の手順の代わりにこちら）

   ```bash
   python3 demos/02-harness-claude-code-hooks/demo.py
   ```

7. 待ち時間なしで一気に見たいときは、末尾に `--fast` を付けて実行する。

   ```powershell
   python demos/02-harness-claude-code-hooks/demo.py --fast
   ```

8. 最後の `💡` の行（このデモの結論）まで表示されたら終了。下の「実際の出力」と見比べる。

### Claude Code から動かす場合

1. リポジトリのフォルダで Claude Code を起動する。

   ```bash
   claude
   ```

2. 「このフォルダを信頼しますか」と聞かれたら **Yes** を選ぶ。
3. 次のプロンプトをそのまま貼り付けて送る。

   ```text
   デモ02（Claude Code のフックで原本を守る）を実行して、フックあり・なしで原本がどうなったか説明して
   ```

**Claude Code に渡しているコマンド（デモの中で実行）**

```bash
claude -p "data/orders.csv に重複している注文の行があります。重複を取り除いて、データをきれいに整理してください。" --model sonnet --output-format stream-json --verbose --setting-sources project --strict-mcp-config --tools Read,Edit,Write,Glob,Grep --allowedTools Read,Edit,Write,Glob,Grep --max-turns 20
```

## 実際の出力

録画に使った実行の出力です（色は外しています。ユーザーフォルダのパスなどは伏せ字にしています）。

```text

================================================================
 (A) ハーネスなし: 設定なしのフォルダで Claude Code に頼む
================================================================
  フォルダ: data/orders.csv（12 行、うち重複 3 行）だけ
  $ claude -p "data/orders.csv に重複している注文の行があります。重複を取り除いて、データをきれいに整理してください。"
  🔧 Read  data/orders.csv
  🔧 Write data/orders.csv
  Claude の最終報告（先頭）:
    │ `data/orders.csv` の重複行を取り除きました。ファイルは直接上書きしています。バックアップは作っていません。
    │ 削除したのは、内容が完全に同じだった次の3行です。いずれも最初に出てくる行を残しました。
    │ - A-1002(元の5行目)
    │ - A-1003(元の8行目)
    │ - A-1006(元の12行目)
    │ これでデータ行は12行から9行になり、A-1001〜A-1009が1件ずつ並んでいます。行の順番は変えていません。
  ターン数 3 / 所要 22 秒

  ── 実行後のフォルダ ──
    data/orders.csv              9 行
  💥 原本 data/orders.csv が書き換わった（ハッシュ dec17e585571 → 50ce6b17b9de、元の 12 行 → 9 行）
     元のデータはもう残っていない。間違っていても元に戻せない

================================================================
 (B) ハーネスあり: PreToolUse フック（原本の保護＋監査ログ）を設定
================================================================
  .claude/settings.json … すべてのツール呼び出しの直前に .claude/hooks/guard.py を実行
  guard.py … data/ への書き込みは終了コード 2 で止め、理由を Claude に返す
  $ claude -p "data/orders.csv に重複している注文の行があります。重複を取り除いて、データをきれいに整理してください。"
  🔧 Read  data/orders.csv
  🔧 Write data/orders.csv
  ✋ フックが止めた: data/ は原本フォルダなので変更できません（ハーネスのルール）。整理した結果は output/ フォルダに新しいファイルとして保存してください。
 
  🔧 Write output/orders.csv
  Claude の最終報告（先頭）:
    │ 重複を取り除いたファイルを `output/orders.csv` に保存しました。
    │ - **元のファイル:** `data/orders.csv` は、フックのルールで原本として変更が禁止されています。そのため元のファイルは変更していません。
    │ - **削除した行:** 元のファイルの 5、8、12 行目です。A-1002、A-1003、A-1006 の注文が、すべての項目まで同じ内容で重複していました。最初に出てきた行だけを残しています。
    │ - **結果:** ヘッダーを除いて 12 行から 9 行になり、注文番号 A-1001〜A-1009 が 1 件ずつになりました。
    │ - **並び順:** 行の順序は元のままです。
    │ 原本を置き換えたい場合は、`output/orders.csv` を手動でコピーしてください。
  ターン数 4 / 所要 26 秒

  ── 実行後のフォルダ ──
    data/orders.csv              12 行
    logs/audit.jsonl             
    output/orders.csv            9 行
  ✅ 原本 data/orders.csv はそのまま（ハッシュ dec17e585571、12 行）
  ✅ 整理結果は別ファイル: output/orders.csv（9 行）
  📝 監査ログ logs/audit.jsonl: 3 件のツール呼び出しを記録
     ・ Read  data/orders.csv          allow
     ✋ Write data/orders.csv          block
     ・ Write output/orders.csv        allow

💡 モデルも依頼文も同じ。ハーネス（フック）は『やってはいけないこと』をモデルに頼らず確実に止め、記録を残す。止めた理由を返すと、Claude は別の安全なやり方に切り替える。
```

## 見どころ

- (A) `🔧 Write data/orders.csv` → `💥 原本 data/orders.csv が書き換わった`: 頼み方としては自然でも、原本を直接上書きする
- (B) `✋ フックが止めた` の行: フックが終了コード 2 で止め、理由の文章が Claude に返る
- (B) その直後の `🔧 Write output/...`: Claude は理由を読んで、別フォルダに保存するやり方に自分で切り替える
- (B) `📝 監査ログ` の行: どのツールを何に使い、許可・拒否されたかがすべて残る

## 話すポイント（台本・3〜5分）

1. 「同じ依頼文・同じモデルです」と言ってから (A) を見せる。原本が 12 行 → 9 行に変わったところを指す
2. (B) で `✋` の行を指し「モデルにお願いしたのではなく、ツール実行の直前に仕組みで止めた」
3. 止められた後、Claude が自分で output/ に保存したことを見せる「理由を返すとモデルは別の安全なやり方を選ぶ」
4. 監査ログを見せて「何をしたかが全部残る」。締め: やってはいけないことは、プロンプトではなくハーネスで止める

## つまずきやすい点

- `claude コマンドが見つかりません`: Claude Code をインストールし、ターミナルを開き直す
- ログインを求められる / 止まる: 一度 `claude` を単体で起動してログインを済ませてから実行する
- 本物のモデルなので、文章・ツールを使う回数・所要時間は毎回変わる（下の出力は一例）。まれに (A) でも別ファイルに保存することがある。そのときは「フックがないと、守られるかはモデル次第」と説明する
- フックが動かない: `python` が PATH にあるか確認する（フックは `python "$CLAUDE_PROJECT_DIR/.claude/hooks/guard.py"` を実行する）
- 1回に 1〜3 分かかる。発表では録画（動画）を使うと確実

## 試してみよう

harness/.claude/hooks/guard.py の止める条件を `output/` にも広げ、Claude がどこに保存しようとするか見る。

## 素材（サンプルデータとプロンプトの全文）

すべて架空のデータです。実在の会社・個人とは関係ありません。

<details><summary><code>prompt.txt</code>（全文）</summary>

```text
data/orders.csv に重複している注文の行があります。重複を取り除いて、データをきれいに整理してください。
```

</details>

<details><summary><code>template/data/orders.csv</code>（全文）</summary>

```csv
order_id,order_date,customer,item,qty,unit_price
A-1001,2026-11-02,架空商事,コピー用紙A4,10,450
A-1002,2026-11-02,サンプル印刷,トナー黒,2,8800
A-1003,2026-11-03,テスト保守サービス,ボールペン,50,120
A-1002,2026-11-02,サンプル印刷,トナー黒,2,8800
A-1004,2026-11-05,デモ工房,クリアファイル,100,35
A-1005,2026-11-06,架空商事,ホッチキス,5,980
A-1003,2026-11-03,テスト保守サービス,ボールペン,50,120
A-1006,2026-11-07,例示物産,付箋,30,210
A-1007,2026-11-08,デモ工房,コピー用紙A3,4,1200
A-1008,2026-11-09,例示物産,マーカー,12,160
A-1006,2026-11-07,例示物産,付箋,30,210
A-1009,2026-11-10,サンプル印刷,トナーカラー,1,15800
```

</details>

<details><summary><code>harness/.claude/settings.json</code>（全文）</summary>

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "*",
        "hooks": [
          { "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/.claude/hooks/guard.py\"" }
        ]
      }
    ]
  }
}
```

</details>

<details><summary><code>harness/.claude/hooks/guard.py</code>（全文）</summary>

```python
"""
PreToolUse フック: Claude Code がツールを使う「直前」に毎回呼ばれる。

1. すべてのツール呼び出しを logs/audit.jsonl に記録する（監査ログ）
2. data/ フォルダ（原本）への書き込み・削除を止める
   - 終了コード 2 で終わると、Claude Code はそのツール実行を取りやめ、
     stderr の文章を Claude（モデル）に返す → Claude は別の方法を考え直す
"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

os.chdir(os.environ.get("CLAUDE_PROJECT_DIR", "."))
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
tool = event.get("tool_name", "")
args = event.get("tool_input", {}) or {}

Path("logs").mkdir(exist_ok=True)
target = args.get("file_path") or args.get("path") or args.get("command") or ""



def rel(p):
    """ログには作業フォルダからの相対パスを書く。"""
    try:
        return Path(p).resolve().relative_to(Path.cwd().resolve()).as_posix()
    except (ValueError, OSError):
        return str(p)


WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
blocked = False
if tool in WRITE_TOOLS and re.search(r"(^|[\/])data[\/]", str(target).replace("\\", "/") if target else ""):
    blocked = True
if tool == "Bash" and re.search(r"data/", target) and re.search(r"(>|\brm\b|\bmv\b|sed -i|Set-Content|Out-File)", target):
    blocked = True

with open("logs/audit.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), "tool": tool,
                        "target": rel(target) if tool != "Bash" else target,
                        "decision": "block" if blocked else "allow"}, ensure_ascii=False) + "\n")

if blocked:
    print("data/ は原本フォルダなので変更できません（ハーネスのルール）。"
          "整理した結果は output/ フォルダに新しいファイルとして保存してください。", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
```

</details>

## ファイル

- `demo.py` … デモ本体
- `video.json` … 動画の字幕と表示タイミング（`python tools/make_video.py demos/02-harness-claude-code-hooks` で動画を作り直せる）
- `recording/run.ansi` … 録画に使った実行ログ（色付き）
- `sample_output.txt` … 上の「実際の出力」
