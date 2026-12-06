"""
デモの実行ログ（ANSI 色付きのターミナル出力）から、日本語字幕つきの画面録画動画（MP4）を作る。

使い方:
  python tools/make_video.py demos/01-harness-output-validation
    - <demo>/video.json   … タイトル・字幕・表示タイミング
    - <demo>/recording/run.ansi … 実際に実行したときのターミナル出力（色付き）
    → <demo>/video.mp4

ターミナルの出力は実行ログをそのまま再生する（作り直さない）。
ユーザーフォルダのパスなど個人を特定できる文字列は、描画前に伏せ字に置き換える。
必要なもの: Pillow, ffmpeg（PATH 上）
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FONT_DIR = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
MONO = ImageFont.truetype(str(FONT_DIR / "BIZ-UDGothicR.ttc"), 24)
MONO_B = ImageFont.truetype(str(FONT_DIR / "BIZ-UDGothicB.ttc"), 24)
CAP = ImageFont.truetype(str(FONT_DIR / "BIZ-UDGothicB.ttc"), 38)
CAP_S = ImageFont.truetype(str(FONT_DIR / "BIZ-UDGothicR.ttc"), 30)
H1 = ImageFont.truetype(str(FONT_DIR / "BIZ-UDGothicB.ttc"), 64)
H2 = ImageFont.truetype(str(FONT_DIR / "BIZ-UDGothicB.ttc"), 40)
BODY = ImageFont.truetype(str(FONT_DIR / "BIZ-UDGothicR.ttc"), 36)
try:
    EMOJI = ImageFont.truetype(str(FONT_DIR / "seguiemj.ttf"), 22)
except OSError:
    EMOJI = MONO
try:
    SYMBOL = ImageFont.truetype(str(FONT_DIR / "seguisym.ttf"), 22)
except OSError:
    SYMBOL = MONO

BG = (24, 26, 33)
FG = (220, 223, 228)
COLORS = {
    "31": (255, 107, 107), "32": (105, 219, 124), "33": (255, 212, 59),
    "34": (116, 192, 252), "35": (218, 119, 242), "36": (102, 217, 232),
}
DIM = (140, 145, 155)
CELL_W, LINE_H = 12, 31
TERM_X, TERM_Y = 40, 96
TERM_COLS = (W - 2 * TERM_X - 20) // CELL_W
CAP_TOP = 860
TERM_ROWS = (CAP_TOP - 20 - TERM_Y) // LINE_H

# 個人を特定できる文字列を伏せる（実行ログに混ざった場合の保険）
_home = str(Path.home())
_user = Path.home().name
MASKS = [
    (re.escape(_home), "~"),
    (re.escape(_home.replace("\\", "/")), "~"),
    (re.escape(_home.replace("\\", "\\\\")), "~"),
    (r"/c/Users/[^/\s]+", "~"),
    (r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s]+", "~"),
    (r"[\w.+-]+@[\w-]+\.[\w.-]+", "<email>"),
]
if _user and len(_user) >= 3:
    MASKS.append((r"\b" + re.escape(_user) + r"\b", "user"))
host = os.environ.get("COMPUTERNAME")
if host:
    MASKS.append((re.escape(host), "PC"))


def mask(text: str) -> str:
    for pat, rep in MASKS:
        text = re.sub(pat, rep, text, flags=re.IGNORECASE)
    return text


def cell_width(ch: str) -> int:
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 2
    if is_emoji(ch):
        return 2
    return 1


def is_emoji(ch: str) -> bool:
    o = ord(ch)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2B00 <= o <= 0x2BFF or o in (0x23CE, 0x23F1, 0x231B, 0x23F3)


def parse_ansi(text: str):
    """ANSI 色付きテキスト → [[(文字, 色, 太字)], ...]（行ごと）。"""
    lines, cur = [], []
    color, bold, dim = FG, False, False
    i = 0
    while i < len(text):
        m = re.match(r"\x1b\[([0-9;]*)m", text[i:])
        if m:
            for code in (m.group(1) or "0").split(";"):
                if code in ("0", ""):
                    color, bold, dim = FG, False, False
                elif code == "1":
                    bold = True
                elif code == "2":
                    dim = True
                elif code in COLORS:
                    color = COLORS[code]
            i += m.end()
            continue
        ch = text[i]
        if ch == "\n":
            lines.append(cur)
            cur = []
        elif ch != "\r" and ch != "\ufe0f":
            cur.append((ch, DIM if dim and color == FG else color, bold))
        i += 1
    if cur:
        lines.append(cur)
    # 折り返し
    wrapped = []
    for line in lines:
        row, w = [], 0
        for cell in line:
            cw = cell_width(cell[0])
            if w + cw > TERM_COLS:
                wrapped.append(row)
                row, w = [(" ", FG, False)] * 4, 4
            row.append(cell)
            w += cw
        wrapped.append(row)
    return wrapped


def plain(row) -> str:
    return "".join(c for c, _, _ in row)


def draw_text_fallback(d, x, y, text, font, fill):
    """日本語フォントにない絵文字だけ別フォントで描く。"""
    for ch in text:
        if is_emoji(ch):
            f = EMOJI if ord(ch) >= 0x1F000 or ord(ch) in (0x2705, 0x270B, 0x26D4, 0x26A0) else SYMBOL
            fsize = font.size
            f = f.font_variant(size=int(fsize * 0.9))
            d.text((x, y + 2), ch, font=f, fill=fill, embedded_color=True)
            x += int(fsize * 1.0)
        else:
            d.text((x, y), ch, font=font, fill=fill)
            x += d.textlength(ch, font=font)
    return x


def text_width(d, text, font):
    w = 0
    for ch in text:
        w += font.size * 1.0 if is_emoji(ch) else d.textlength(ch, font=font)
    return w


def wrap_caption(d, text, font, max_w):
    out, cur = [], ""
    for ch in text:
        if ch == "\n":
            out.append(cur)
            cur = ""
            continue
        if text_width(d, cur + ch, font) > max_w:
            out.append(cur)
            cur = ""
        cur += ch
    if cur:
        out.append(cur)
    return out


def chrome(img, d, label):
    d.rectangle([0, 0, W, 64], fill=(44, 47, 56))
    for k, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([24 + k * 34, 22, 44 + k * 34, 42], fill=c)
    d.text((140, 18), label, font=MONO, fill=(200, 203, 210))


def render_term(rows, n_visible, caption, label, progress):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    chrome(img, d, label)
    visible = rows[:n_visible]
    start = max(0, len(visible) - TERM_ROWS)
    y = TERM_Y
    for row in visible[start:]:
        x = TERM_X
        for ch, color, bold in row:
            if is_emoji(ch):
                draw_text_fallback(d, x, y, ch, MONO, color)
                x += CELL_W * 2
                continue
            d.text((x, y), ch, font=MONO_B if bold else MONO, fill=color)
            if unicodedata.east_asian_width(ch) == "A" and ord(ch) > 0x7F:
                x += d.textlength(ch, font=MONO)       # ①・─ などはフォントの実際の幅で進める
            else:
                x += CELL_W * cell_width(ch)
        y += LINE_H
    draw_caption(img, d, caption)
    d.rectangle([0, H - 6, int(W * progress), H], fill=(255, 212, 59))
    return img


def draw_caption(img, d, caption):
    if not caption:
        return
    d.rectangle([0, CAP_TOP, W, H], fill=(10, 10, 14))
    lines = wrap_caption(d, caption, CAP, W - 160)
    total = len(lines) * 56
    y = CAP_TOP + (H - CAP_TOP - total) // 2
    for ln in lines:
        w = text_width(d, ln, CAP)
        draw_text_fallback(d, (W - w) / 2, y, ln, CAP, (255, 255, 255))
        y += 56


def render_card(card, progress):
    img = Image.new("RGB", (W, H), (250, 250, 252))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 24, H], fill=tuple(card.get("accent", (47, 95, 179))))
    y = 140
    if card.get("kicker"):
        d.text((140, y), card["kicker"], font=H2, fill=(90, 95, 110))
        y += 80
    for ln in wrap_caption(d, card.get("heading", ""), H1, W - 280):
        draw_text_fallback(d, 140, y, ln, H1, (20, 24, 35))
        y += 90
    y += 30
    for b in card.get("body", []):
        for k, ln in enumerate(wrap_caption(d, b, BODY, W - 320)):
            prefix = "・" if k == 0 and not b.startswith(("　", " ")) and card.get("bullets", True) else "　"
            draw_text_fallback(d, 140, y, prefix + ln, BODY, (40, 44, 55))
            y += 58
        y += 12
    if card.get("image"):
        im = Image.open(card["image"]).convert("RGB")
        im.thumbnail((W - 280, H - y - 60))
        img.paste(im, ((W - im.width) // 2, y + 10))
    d.rectangle([0, H - 6, int(W * progress), H], fill=(47, 95, 179))
    return img


def build(demo_dir: Path, out_path: Path = None):
    spec = json.loads((demo_dir / "video.json").read_text(encoding="utf-8"))
    log = mask((demo_dir / spec.get("log", "recording/run.ansi")).read_text(encoding="utf-8"))
    rows = parse_ansi(log)
    texts = [plain(r) for r in rows]
    label = spec.get("label", f"ターミナル — {demo_dir.name}")
    line_sec = spec.get("line_sec", 0.16)

    # (種類, 内容, 秒) のタイムラインを作る
    timeline = []
    for card in spec.get("intro", []):
        timeline.append(("card", card, card.get("sec", 8)))
    shown = 0
    for seg in spec["segments"]:
        target = shown
        if seg.get("until"):
            hits = [k for k in range(shown, len(texts)) if seg["until"] in texts[k]]
            if not hits:
                raise SystemExit(f"字幕の until が見つかりません: {seg['until']!r}")
            target = hits[0] + 1
        if seg.get("until_end"):
            target = len(rows)
        while shown < target:
            shown += 1
            blank = not texts[shown - 1].strip()
            timeline.append(("term", (shown, seg.get("reveal_caption", seg["caption"])), 0.04 if blank else line_sec))
        timeline.append(("term", (shown, seg["caption"]), seg.get("hold", 6)))
        for extra in seg.get("then", []):
            timeline.append(("term", (shown, extra["caption"]), extra.get("hold", 6)))
    for card in spec.get("outro", []):
        timeline.append(("card", card, card.get("sec", 10)))

    total = sum(t[2] for t in timeline)
    out_path = out_path or demo_dir / "video.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        concat, elapsed, last_key, last_file = [], 0.0, None, None
        merged = []
        for kind, content, sec in timeline:
            key = (kind, json.dumps(content, ensure_ascii=False))
            if merged and merged[-1][0] == key:
                merged[-1][2] += sec
            else:
                merged.append([key, (kind, content), sec])
        for idx, (key, (kind, content), sec) in enumerate(merged):
            progress = elapsed / total
            if kind == "card":
                img = render_card(content, progress)
            else:
                n, cap = content
                img = render_term(rows, n, cap, label, progress)
            f = tmp / f"f{idx:05d}.png"
            img.save(f)
            concat.append(f"file '{f.as_posix()}'\nduration {sec:.3f}")
            elapsed += sec
            last_file = f
        concat.append(f"file '{last_file.as_posix()}'")
        (tmp / "list.txt").write_text("\n".join(concat), encoding="utf-8")
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
            "-vf", "fps=10,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-tune", "stillimage", "-movflags", "+faststart", str(out_path),
        ], check=True)
    print(f"{out_path}  {total:.1f} 秒 ({int(total // 60)}分{int(total % 60):02d}秒)")
    return total


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        build(Path(arg))
