"""
デモ01: Harness Engineering ― 出力検証とリトライ（約3〜4分）

請求メール4通から「請求書番号・取引先・金額・期限」を取り出して会計台帳に登録する。
同じモデル（台本どおりに答える FakeModel）を
  (A-1) ハーネスなし            … モデルの出力を json.loads してそのまま登録
  (A-2) 応急処置だけ            … ``` を取り除いてから登録
  (B)   ハーネスあり            … JSON 検証 → スキーマ検証 → エラーを返して再試行 → 直らなければ人の確認へ
で動かし、台帳に何が入るかを比べる。

実行: python demos/01-harness-output-validation/demo.py [--fast]
API キー不要・外部ライブラリ不要。毎回同じ結果になる。
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _common import say, title, pause  # noqa: E402

MAILS = sorted((HERE / "data").glob("mail_*.txt"))
PROMPT = (HERE / "prompt.txt").read_text(encoding="utf-8")


# ---------------------------------------------------------------
# モデル: 実際の LLM でよく起きる失敗を台本にしたもの
#   ・コードブロック記号 ``` を付けてしまう
#   ・金額を "120,000円" のような文字列で返す
#   ・日付を "12/28" のように指定と違う形で返す
#   ・請求メールでないのに、それらしい空の値を返す
# 前回のエラー（フィードバック）を受け取ると、直せるものは直す。
# ---------------------------------------------------------------
class FakeModel:
    SCRIPT = {
        "mail_1.txt": [
            '{"invoice_no": "INV-2026-0412", "vendor": "架空商事", "amount": 48400, "due_date": "2026-12-25"}',
        ],
        "mail_2.txt": [
            '```json\n{"invoice_no": "SP-7781", "vendor": "サンプル印刷株式会社", "amount": "120,000円", "due_date": "2027-01-10"}\n```',
            '{"invoice_no": "SP-7781", "vendor": "サンプル印刷株式会社", "amount": "120,000円", "due_date": "2027-01-10"}',
            '{"invoice_no": "SP-7781", "vendor": "サンプル印刷株式会社", "amount": 120000, "due_date": "2027-01-10"}',
        ],
        "mail_3.txt": [
            '{"invoice_no": "TM-0098", "vendor": "テスト保守サービス", "amount": 33000, "due_date": "12/28"}',
            '{"invoice_no": "TM-0098", "vendor": "テスト保守サービス", "amount": 33000, "due_date": "2026-12-28"}',
        ],
        "mail_4.txt": [
            '{"invoice_no": "", "vendor": "デモ工房", "amount": 0, "due_date": ""}',
        ],
    }

    def __init__(self):
        self.calls = 0

    def generate(self, mail_name: str, prompt: str, attempt: int) -> str:
        self.calls += 1
        script = self.SCRIPT[mail_name]
        return script[min(attempt, len(script) - 1)]


def short(raw: str) -> str:
    return raw.replace("\n", "⏎")


# ---------------------------------------------------------------
# (A-1) ハーネスなし
# ---------------------------------------------------------------
def run_without_harness():
    title("(A-1) ハーネスなし: モデルの出力を json.loads してそのまま台帳へ")
    model, ledger = FakeModel(), []
    for mail in MAILS:
        raw = model.generate(mail.name, PROMPT.replace("{mail}", mail.read_text(encoding="utf-8")), 0)
        say(f"  {mail.name}  model > {short(raw)}", "dim", 0.8)
        try:
            ledger.append(json.loads(raw))
            say("               → 台帳に登録", "reset", 0.6)
        except json.JSONDecodeError as e:
            say(f"  💥 JSONDecodeError: {e.msg}（{mail.name}）→ バッチ処理が停止", "red", 1.0)
            left = len(MAILS) - len(ledger)
            say(f"     台帳に入ったのは {len(ledger)} 件。{mail.name} 以降の {left} 件は未処理のまま", "red", 1.2)
            return


# ---------------------------------------------------------------
# (A-2) 応急処置だけ
# ---------------------------------------------------------------
def run_quick_fix():
    title("(A-2) 応急処置だけ: ``` を消してから登録（止まらないが…）")
    model, ledger = FakeModel(), []
    for mail in MAILS:
        raw = model.generate(mail.name, PROMPT.replace("{mail}", mail.read_text(encoding="utf-8")), 0)
        raw = re.sub(r"```(json)?", "", raw).strip()
        ledger.append(json.loads(raw))
        say(f"  {mail.name}  登録 > {raw}", "dim", 0.8)
    say("\n  台帳の中身を集計すると…", "reset", 0.8)
    for row in ledger:
        if not isinstance(row["amount"], int):
            say(f"  ⚠ 金額が文字列: {row['amount']!r}（{row['vendor']}）", "yellow", 0.6)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["due_date"] or ""):
            say(f"  ⚠ 期限の形が違う/空: {row['due_date']!r}（{row['vendor']}）", "yellow", 0.6)
        if row["amount"] == 0:
            say(f"  ⚠ 請求ではないメールが 0 円で登録された（{row['vendor']}）", "yellow", 0.6)
    try:
        total = sum(row["amount"] for row in ledger)
        say(f"  支払予定の合計: {total} 円", "reset")
    except TypeError as e:
        say(f"  💥 合計の計算で TypeError: {e}", "red", 1.2)
        say("     → エラーは『登録した後』に、別の場所で起きる。原因を探すのが大変", "red", 1.2)


# ---------------------------------------------------------------
# (B) ハーネスあり
# ---------------------------------------------------------------
SCHEMA = {"invoice_no": str, "vendor": str, "amount": int, "due_date": str}
MAX_ATTEMPTS = 3


def validate(raw: str):
    """出力検証: (1) JSON だけか (2) 項目と型 (3) 値の中身。問題があればエラー文を返す。"""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        return None, f"JSON として読めません（{e.msg}）。JSON だけを出力してください"
    for key, typ in SCHEMA.items():
        if key not in data:
            return None, f"項目 {key} がありません"
        if not isinstance(data[key], typ):
            return None, f"{key} は {typ.__name__} 型にしてください（今は {data[key]!r}）"
    if not data["invoice_no"]:
        return None, "invoice_no が空です。請求メールでなければ処理できません"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data["due_date"]):
        return None, f"due_date は YYYY-MM-DD にしてください（今は {data['due_date']!r}）"
    if data["amount"] <= 0:
        return None, "amount は 1 以上の整数にしてください"
    return data, None


def run_with_harness():
    title("(B) ハーネスあり: 検証 → エラーを返して再試行 → だめなら人の確認へ")
    model, ledger, review_queue, log = FakeModel(), [], [], []
    for mail in MAILS:
        prompt = PROMPT.replace("{mail}", mail.read_text(encoding="utf-8"))
        say(f"\n  📨 {mail.name}", "bold", 0.4)
        for attempt in range(MAX_ATTEMPTS):
            raw = model.generate(mail.name, prompt, attempt)
            say(f"    try {attempt + 1}: model > {short(raw)}", "dim", 0.7)
            data, err = validate(raw)
            log.append({"mail": mail.name, "try": attempt + 1, "ok": err is None, "error": err})
            if err is None:
                ledger.append(data)
                say("    ✅ 検証OK → 台帳に登録", "green", 0.8)
                break
            say(f"    ✋ 検証NG: {err}", "yellow", 0.8)
            prompt += f"\n\n前回の出力はエラーでした: {err}"   # フィードバック
        else:
            review_queue.append(mail.name)
            say(f"    ⛔ {MAX_ATTEMPTS} 回直らない → 台帳には入れず『人の確認キュー』へ", "red", 0.9)

    say("\n  ── 結果 ──", "bold", 0.4)
    say(f"  台帳に登録: {len(ledger)} 件  /  人の確認待ち: {review_queue}", "cyan", 0.6)
    total = sum(row["amount"] for row in ledger)
    say(f"  支払予定の合計: {total:,} 円（計算もそのまま通る）", "green", 0.6)
    say(f"  モデル呼び出し: {model.calls} 回 / ログ {len(log)} 行（何回目で何が直ったか追える）", "cyan", 1.0)


if __name__ == "__main__":
    run_without_harness()
    pause(1.0)
    run_quick_fix()
    pause(1.0)
    run_with_harness()
    say("\n💡 モデルは同じ。違いは『出力を信じずに検証し、エラーを返して直させ、"
        "直らなければ止める』ハーネスがあるかどうか。", "bold")
