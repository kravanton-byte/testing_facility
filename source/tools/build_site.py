"""
Build the static site version of «Медиакот 2027» for hny2027.mediafuturism.ru.

Source: ../index.html (the same file that is published as the Claude artifact) + ../assets/.
Output: <out>/site/ (copy to hosting as is), <out>/hny2027-site.zip, <out>/hny2027-sources.zip.

What the build changes compared to the artifact version:
  * removes everything between <!--ARTIFACT--> … <!--/ARTIFACT--> (Google Fonts links, Claude meta);
  * removes the leaderboard and nickname form: <!--BOARD--> … <!--/BOARD--> and /*BOARD*/ … /*/BOARD*/;
  * removes dev-only hooks: /*DEV*/ … /*/DEV*/;
  * wraps the page into a full HTML document (doctype, <head>, lang="ru") with local WOFF2 fonts and 100dvh.

Usage:  python build_site.py <output folder>
"""
import os, re, shutil, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SRC, "..", "hny2027"))
SITE = os.path.join(OUT, "site")

html = open(os.path.join(SRC, "index.html"), encoding="utf-8").read()

def strip(pattern_open, pattern_close, text):
    rx = re.compile(re.escape(pattern_open) + r".*?" + re.escape(pattern_close), re.S)
    text, n = rx.subn("", text)
    return text, n

for a, b in [("<!--ARTIFACT-->", "<!--/ARTIFACT-->"), ("<!--BOARD-->", "<!--/BOARD-->"),
             ("/*BOARD*/", "/*/BOARD*/"), ("/*DEV*/", "/*/DEV*/")]:
    html, n = strip(a, b, html)
    print(f"stripped {n:2d} x {a}")

# split: everything before <div id="app"> is head material (title + style), the rest is body
i = html.index('<div id="app">')
head, body = html[:i], html[i:]
head = re.sub(r'<meta charset[^>]*>\s*', "", head)
head = re.sub(r'<meta name="viewport"[^>]*>\s*', "", head)

fonts_css = open(os.path.join(SRC, "assets", "fonts", "fonts.css"), encoding="utf-8").read()
site_css = """
html{-webkit-text-size-adjust:100%}
html,body{height:100%;margin:0}
body{font-size:14px}
img{max-width:100%}
@supports (height:100dvh){html,body{height:100dvh}}
"""

doc = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#D52B1E">
<style>
{fonts_css}{site_css}</style>
{head.strip()}
</head>
<body>
{body.strip()}
</body>
</html>
"""

# safety checks from the hosting brief
problems = []
# the site's own address is allowed: it is only text on the share card and in the share message, nothing is loaded from it
checked = doc.replace("https://hny2027.mediafuturism.ru", "")
for bad in ["https://", "http://", "localhost", "claude", "fonts.googleapis", "fonts.gstatic", "C:\\", "/Users/", "<form", "window.__"]:
    if bad in checked:
        problems.append(bad)
if problems:
    raise SystemExit("BUILD FAILED, forbidden strings in output: " + ", ".join(problems))

if os.path.isdir(SITE):
    shutil.rmtree(SITE)
os.makedirs(os.path.join(SITE, "assets", "fonts"))
open(os.path.join(SITE, "index.html"), "w", encoding="utf-8", newline="\n").write(doc)
for fn in ["um-logo.webp", "mediafuturism-logo.webp"]:
    shutil.copy2(os.path.join(SRC, "assets", fn), os.path.join(SITE, "assets", fn))
for fn in os.listdir(os.path.join(SRC, "assets", "fonts")):
    if fn.endswith((".woff2", ".txt")):
        shutil.copy2(os.path.join(SRC, "assets", "fonts", fn), os.path.join(SITE, "assets", "fonts", fn))
shutil.copy2(os.path.join(HERE, "README.txt"), os.path.join(SITE, "README.txt"))

# file names: latin, lowercase, no spaces
for root, _, files in os.walk(SITE):
    for fn in files:
        if fn != "README.txt" and not re.fullmatch(r"[a-z0-9._-]+", fn):
            raise SystemExit("BAD FILE NAME: " + fn)

def zipdir(path, zip_path, arc_root=""):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(path):
            for fn in files:
                full = os.path.join(root, fn)
                z.write(full, os.path.join(arc_root, os.path.relpath(full, path)))

zipdir(SITE, os.path.join(OUT, "hny2027-site.zip"))
with zipfile.ZipFile(os.path.join(OUT, "hny2027-sources.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(SRC, "index.html"), "index.html")
    for sub in ["assets", "tools"]:
        for root, _, files in os.walk(os.path.join(SRC, sub)):
            for fn in files:
                if fn.endswith(".pyc"):
                    continue
                full = os.path.join(root, fn)
                z.write(full, os.path.relpath(full, SRC))

total = 0
for root, _, files in os.walk(SITE):
    for fn in files:
        sz = os.path.getsize(os.path.join(root, fn)); total += sz
        print(f"{sz:>8}  {os.path.relpath(os.path.join(root, fn), SITE)}")
print(f"site total: {total / 1024:.0f} KB  ->  {SITE}")
