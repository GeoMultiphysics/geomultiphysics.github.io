"""Build a zip of the site that opens on another computer, without a server.

    python tools/make_preview.py

writes _dist/GeoMultiphysics-preview-<date>.zip. Unzip it and double-click
index.html: the pages open in the browser from the folder (file://), because
every link in them is relative. Nothing needs to be installed and the pages work
offline; only links to papers and other websites need the internet.

The zip holds the pages, assets/ and HOW-TO-OPEN.txt, all at its top level.
Left out: 404.html, robots.txt and .nojekyll (only for hosting), README.md,
tools/, _archive/ and _dist/. The zip is for showing the site to someone.
It is not a release: _dist/ is in .gitignore and is never uploaded.
"""
import datetime
import io
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOSTING_ONLY = {"404.html"}
SKIP_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}

NOTE = """GeoMultiphysics - local preview of the website (not published)
GeoMultiphysics 网站本地预览版（尚未公开）

1. Unzip the whole file first (Windows: right-click, Extract All).
   先把整个压缩包解压（Windows：右键，全部解压缩）。

2. In the unzipped folder, double-click index.html.
   It opens in your web browser (Edge, Chrome, Firefox or Safari).
   在解压后的文件夹里双击 index.html，会用浏览器打开。

If index.html is opened from inside the zip without unzipping,
the page shows without its layout and pictures.
如果不解压、在压缩包里直接双击 index.html，页面会没有排版和图片。

The pages work without internet. Links to papers and other websites need internet.
页面不联网也能看；指向论文和其他网站的链接需要联网。

Built on {date}.
"""

# src="…", href="…", poster="…" in the pages, url(…) in the stylesheet
REF_HTML = re.compile(r'\b(?:src|href|poster)="([^"]+)"')
REF_CSS = re.compile(r'url\(\s*["\']?([^"\')]+)["\']?\s*\)')


def site_files():
    """Paths (relative to ROOT, with /) that go into the zip."""
    files = sorted(n for n in os.listdir(ROOT)
                   if n.endswith(".html") and n not in HOSTING_ONLY)
    for folder, dirs, names in os.walk(os.path.join(ROOT, "assets")):
        dirs.sort()
        for n in sorted(names):
            if n in SKIP_NAMES:
                continue
            files.append(os.path.relpath(os.path.join(folder, n), ROOT).replace(os.sep, "/"))
    return files


def local_target(ref, base):
    """The file a relative reference points to, or None for links that leave the site."""
    if re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", ref, re.I):
        return None
    path = ref.split("#", 1)[0].split("?", 1)[0]
    if not path:
        return None
    return os.path.normpath(os.path.join(os.path.dirname(base), path)).replace(os.sep, "/")


def missing_references(files):
    """References in the pages and the stylesheet to files that are not in the zip."""
    have = set(files)
    missing = []
    for name in files:
        if name.endswith(".html"):
            pattern = REF_HTML
        elif name.endswith(".css"):
            pattern = REF_CSS
        else:
            continue
        text = io.open(os.path.join(ROOT, name), encoding="utf-8").read()
        for ref in pattern.findall(text):
            target = local_target(ref, name)
            if target is not None and target not in have:
                missing.append("%s -> %s" % (name, ref))
    return missing


def main():
    files = site_files()
    missing = missing_references(files)
    if missing:
        print("Not built. These references point to files that would not be in the zip:")
        for m in missing:
            print("  " + m)
        return 1

    today = datetime.date.today()
    out_dir = os.path.join(ROOT, "_dist")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "GeoMultiphysics-preview-%s.zip" % today.isoformat())

    note = NOTE.format(date=today.strftime("%d %B %Y").lstrip("0"))
    note = "﻿" + note.replace("\n", "\r\n")      # BOM and CRLF so Notepad shows it right
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("HOW-TO-OPEN.txt", note.encode("utf-8"))
        for name in files:
            z.write(os.path.join(ROOT, name), name)

    size = os.path.getsize(out) / 1e6
    pages = [f for f in files if f.endswith(".html")]
    print("Wrote %s (%.1f MB): %d pages, %d asset files, HOW-TO-OPEN.txt"
          % (os.path.relpath(out, ROOT), size, len(pages), len(files) - len(pages)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
