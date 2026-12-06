"""
動画と手順書を Google ドライブに置き、ファイルごとに「リンクを知っている全員が閲覧可」にする。

  python tools/upload_drive.py

- 認証: `gcloud auth login --enable-gdrive-access` 済みであること（gcloud のアクセストークンを使う）
- フォルダ「harness・loop・graph engineering デモ」を作る（あれば使う）。フォルダ自体は共有しない
- 手順書（README.md）は Google ドキュメントに変換して置く
- 2回目以降は同じファイルを上書き更新する（IDは docs/links.json に保存）
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib import request, parse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from guides_data import DEMOS, REPO  # noqa: E402

FOLDER_NAME = "harness・loop・graph engineering デモ"
LINKS_FILE = ROOT / "docs" / "links.json"
API = "https://www.googleapis.com/drive/v3/files"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
GCLOUD = shutil.which("gcloud") or "gcloud"
TOKEN = subprocess.run([GCLOUD, "auth", "print-access-token"], capture_output=True, text=True).stdout.strip()
if not TOKEN:
    sys.exit("gcloud のトークンが取れません。gcloud auth login --enable-gdrive-access を実行してください。")


def call(method, url, data=None, headers=None):
    req = request.Request(url, data=data, method=method, headers={"Authorization": f"Bearer {TOKEN}", **(headers or {})})
    with request.urlopen(req) as r:
        body = r.read()
        return json.loads(body) if body else {}


def find(name, parent=None, folder=False):
    q = f"name = '{name}' and trashed = false"
    if parent:
        q += f" and '{parent}' in parents"
    if folder:
        q += " and mimeType = 'application/vnd.google-apps.folder'"
    res = call("GET", f"{API}?{parse.urlencode({'q': q, 'fields': 'files(id,name)'})}")
    return res["files"][0]["id"] if res["files"] else None


def folder_id():
    fid = find(FOLDER_NAME, folder=True)
    if fid:
        return fid
    meta = json.dumps({"name": FOLDER_NAME, "mimeType": "application/vnd.google-apps.folder"}).encode()
    return call("POST", API, meta, {"Content-Type": "application/json"})["id"]


def multipart(meta, content, content_type):
    boundary = "hlgboundary7d1f"
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(meta)}\r\n"
            f"--{boundary}\r\nContent-Type: {content_type}\r\n\r\n").encode() + content + f"\r\n--{boundary}--".encode()
    return body, {"Content-Type": f"multipart/related; boundary={boundary}"}


def upload(name, content, content_type, parent, existing=None, as_doc=False):
    meta = {"name": name}
    if as_doc:
        meta["mimeType"] = "application/vnd.google-apps.document"
    if existing:
        body, h = multipart(meta, content, content_type)
        res = call("PATCH", f"{UPLOAD}/{existing}?uploadType=multipart&fields=id,webViewLink", body, h)
    else:
        meta["parents"] = [parent]
        body, h = multipart(meta, content, content_type)
        res = call("POST", f"{UPLOAD}?uploadType=multipart&fields=id,webViewLink", body, h)
    # ファイルごとに「リンクを知っている全員が閲覧可」
    call("POST", f"{API}/{res['id']}/permissions",
         json.dumps({"role": "reader", "type": "anyone"}).encode(), {"Content-Type": "application/json"})
    return res


def doc_markdown(d):
    """GitHub 向けの README を、Google ドキュメントに変換しやすい形にする。"""
    md = (ROOT / "demos" / d["dir"] / "README.md").read_text(encoding="utf-8")
    md = md.replace("](../../docs/", f"]({REPO}/blob/main/docs/")
    md = re.sub(r"<details><summary><code>(.*?)</code>（全文）</summary>", r"**\1（全文）**", md)
    md = md.replace("</details>", "")
    return md


def main():
    links = json.loads(LINKS_FILE.read_text(encoding="utf-8")) if LINKS_FILE.exists() else {}
    ids = links.get("_ids", {})
    parent = folder_id()
    for d in DEMOS:
        key = d["dir"]
        base = ROOT / "demos" / key
        vname = f"デモ{d['no']} {d['title']}（動画）.mp4"
        gname = f"デモ{d['no']} {d['title']}（手順書）"
        v = upload(vname, (base / "video.mp4").read_bytes(), "video/mp4", parent, ids.get(f"{key}/video"))
        g = upload(gname, doc_markdown(d).encode("utf-8"), "text/markdown", parent, ids.get(f"{key}/guide"), as_doc=True)
        ids[f"{key}/video"], ids[f"{key}/guide"] = v["id"], g["id"]
        links[key] = {"video": f"https://drive.google.com/file/d/{v['id']}/view?usp=sharing",
                      "guide": f"https://docs.google.com/document/d/{g['id']}/edit?usp=sharing"}
        print(key, links[key]["video"], links[key]["guide"])
    links["_ids"] = ids
    links["_folder"] = parent
    LINKS_FILE.write_text(json.dumps(links, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
