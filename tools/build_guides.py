"""
各デモの手順書（demos/NN-*/README.md）と、トップ README のデモ一覧表を作る。

  python tools/build_guides.py

- 手順書の「実際の出力」には demos/NN-*/sample_output.txt（tools/capture.py で保存した実行結果）をそのまま入れる
- 素材ファイルは全文を手順書に載せる
- Google ドライブのリンクは docs/links.json から読む（無ければ「準備中」と表示）
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from guides_data import DEMOS, REPO  # noqa: E402

LINKS_FILE = ROOT / "docs" / "links.json"
LINKS = json.loads(LINKS_FILE.read_text(encoding="utf-8")) if LINKS_FILE.exists() else {}
BLOB = f"{REPO}/blob/main"
LANG = {".py": "python", ".json": "json", ".md": "markdown", ".csv": "csv", ".txt": "text"}


def gh_video(d):
    return f"{BLOB}/demos/{d['dir']}/video.mp4"


def gh_guide(d):
    return f"{BLOB}/demos/{d['dir']}/README.md"


def drive(d, kind):
    return LINKS.get(d["dir"], {}).get(kind)


def steps(d):
    out, n = [], 0

    def add(text, code=None):
        nonlocal n
        n += 1
        out.append(f"{n}. {text}")
        if code:
            out.append("")
            out.append("   ```" + ("powershell" if code.get("lang") == "ps" else "bash"))
            for line in code["text"].splitlines():
                out.append("   " + line)
            out.append("   ```")
        out.append("")

    add("ターミナルを開く（Windows: Windows Terminal または PowerShell、macOS: ターミナル）。")
    add("リポジトリを取得する。", {"text": f"git clone {REPO}.git"})
    add("取得したフォルダに移動する。", {"text": "cd harness-loop-graph"})
    if d.get("venv"):
        add("仮想環境を作る（macOS / Linux は `python3 -m venv .venv`）。", {"text": "python -m venv .venv"})
        req = "-r requirements-langgraph.txt" + (" -r requirements-agent-sdk.txt" if d.get("sdk") else "")
        add("必要なライブラリを入れる（Windows）。", {"text": f".venv/Scripts/python -m pip install {req}", "lang": "ps"})
        add("（macOS / Linux の場合は、前の手順の代わりにこちら）", {"text": f".venv/bin/python -m pip install {req}"})
        win = d["cmd"].format(py=".venv/Scripts/python")
        mac = d["cmd"].format(py=".venv/bin/python")
    else:
        win = d["cmd"]
        mac = d["cmd"].replace("python ", "python3 ", 1)
    if d.get("sdk") or d["dir"].startswith("02"):
        add("Claude Code にログインできているか確かめる（`OK` などの返事が出ればよい）。",
            {"text": 'claude -p "OKとだけ答えて"'})
    add("デモを実行する（Windows）。発表用のテンポで表示される。", {"text": win, "lang": "ps"})
    add("（macOS / Linux の場合は、前の手順の代わりにこちら）", {"text": mac})
    add("待ち時間なしで一気に見たいときは、末尾に `--fast` を付けて実行する。", {"text": win + " --fast", "lang": "ps"})
    add("最後の `💡` の行（このデモの結論）まで表示されたら終了。下の「実際の出力」と見比べる。")
    return "\n".join(out)


def materials(d):
    base = ROOT / "demos" / d["dir"]
    parts = []
    for rel in d["materials"]:
        p = base / rel
        text = p.read_text(encoding="utf-8").rstrip()
        lang = LANG.get(p.suffix, "text")
        fence = "````" if "```" in text else "```"
        parts.append(f"<details><summary><code>{rel}</code>（全文）</summary>\n\n{fence}{lang}\n{text}\n{fence}\n\n</details>\n")
    return "\n".join(parts)


def guide(d):
    base = ROOT / "demos" / d["dir"]
    sample = (base / "sample_output.txt").read_text(encoding="utf-8").rstrip()
    dv, dg = drive(d, "video"), drive(d, "guide")
    links = [
        f"- 動画（GitHub）: [video.mp4]({gh_video(d)})",
        f"- 動画（Google ドライブ）: " + (f"[開く]({dv})" if dv else "準備中"),
        f"- 手順書（GitHub）: [このページ]({gh_guide(d)})",
        f"- 手順書（Google ドキュメント）: " + (f"[開く]({dg})" if dg else "準備中"),
    ]
    real = ""
    if d.get("real_model_note"):
        real = ("\n> このデモは本物の Claude を使います。文章・ツールの使い方・所要時間は毎回変わります。"
                "下の「実際の出力」は、録画に使った実行のログをそのまま載せたものです。\n")
    inner = ""
    for label, cmd in d.get("inner", []):
        inner += f"\n**{label}**\n\n```bash\n{cmd}\n```\n"
    return f"""# デモ{d['no']}: {d['title']}

**{d['theme']}** ／ 使うツール: {d['tool']} ／ 所要 3〜5 分

{d['summary']}

**3つの関係の中での位置づけ:** {d['position']}
（定義と関係図は [docs/00_definitions.md](../../docs/00_definitions.md)）

{chr(10).join(links)}
{real}
## 前提（必要なアカウント・インストール）

{chr(10).join('- ' + p for p in d['pre'])}

## 手順（1ステップ1操作）

{steps(d)}
### Claude Code から動かす場合

1. リポジトリのフォルダで Claude Code を起動する。

   ```bash
   claude
   ```

2. 「このフォルダを信頼しますか」と聞かれたら **Yes** を選ぶ。
3. 次のプロンプトをそのまま貼り付けて送る。

   ```text
   {d['claude_prompt']}
   ```
{inner}
## 実際の出力

録画に使った実行の出力です（色は外しています。ユーザーフォルダのパスなどは伏せ字にしています）。

```text
{sample}
```

## 見どころ

{chr(10).join('- ' + h for h in d['highlights'])}

## 話すポイント（台本・3〜5分）

{chr(10).join(f'{i}. {t}' for i, t in enumerate(d['talk'], 1))}

## つまずきやすい点

{chr(10).join('- ' + p for p in d['pitfalls'])}

## 試してみよう

{d['try']}

## 素材（サンプルデータとプロンプトの全文）

すべて架空のデータです。実在の会社・個人とは関係ありません。

{materials(d)}
## ファイル

- `demo.py` … デモ本体
- `video.json` … 動画の字幕と表示タイミング（`python tools/make_video.py demos/{d['dir']}` で動画を作り直せる）
- `recording/run.ansi` … 録画に使った実行ログ（色付き）
- `sample_output.txt` … 上の「実際の出力」
"""


def update_readme():
    """トップ README のデモ一覧表の「動画」「手順書」列を、直接リンクに置き換える。"""
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    for d in DEMOS:
        dv, dg = drive(d, "video"), drive(d, "guide")
        video = f"[GitHub]({gh_video(d)})<br>" + (f"[ドライブ]({dv})" if dv else "ドライブ準備中")
        guide_l = f"[GitHub]({gh_guide(d)})<br>" + (f"[ドキュメント]({dg})" if dg else "ドキュメント準備中")
        pat = re.compile(r"^(\| " + d["no"] + r" \|(?:[^|]*\|){3})[^|]*\|[^|]*\|$", re.M)
        text, n = pat.subn(lambda m: f"{m.group(1)} {video} | {guide_l} |", text)
        assert n == 1, d["no"]
    path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    for d in DEMOS:
        (ROOT / "demos" / d["dir"] / "README.md").write_text(guide(d), encoding="utf-8", newline="\n")
        print("wrote", d["dir"])
    update_readme()
    print("updated README.md")
