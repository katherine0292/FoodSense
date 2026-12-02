#!/usr/bin/env python3
"""Build the self-contained FoodSense case page: index.src.html -> index.html.
Every picture is compressed to WebP and embedded once as a data URI; the walkthrough video stays a separate file
(its cover is embedded). Usage (repo root): python3 build_inline.py
"""
import base64, io, json, re, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import scale_css
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "index.src.html", HERE / "index.html"
PATH_RE = r"(?:img|assets|media)/[A-Za-z0-9_\-/]+\.(?:jpg|png|webp)"
ZOOM = {"affinity.jpg": 1500, "problem2.jpg": 1500, "storyboard-full.jpg": 1500, "wei-lin-persona.png": 1100}

def rule(rel):
    n = Path(rel).name
    if n in ZOOM: return ZOOM[n], 72
    if n == "foodsense-creative-poster.png": return 1500, 74
    if n.startswith("pp") or n.startswith("paper-"): return 520, 70
    if n.endswith("cover.jpg"): return 500, 72
    return 400, 72

def to_webp(path, width, q):
    im = Image.open(path)
    im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
    if im.width > width: im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "WEBP", quality=q, method=6); return buf.getvalue()

def main():
    html = SRC.read_text(encoding="utf-8")
    used = set(re.findall(PATH_RE, html))
    used |= {f"img/shot/{p.name}" for p in (HERE / "img" / "shot").glob("*.jpg")}  # built at run time
    img_map, total = {}, 0
    for rel in sorted(used):
        w, q = rule(rel); b = to_webp(HERE / rel, w, q); total += len(b)
        img_map[rel] = "data:image/webp;base64," + base64.b64encode(b).decode()
    html = re.sub(r'\ssrc="((?:img|assets)/)', r' data-s="\1', html)
    assert not re.findall(r'(?:src|href)="(?:img|assets)/', html)
    resolver = ("<script>window.IMG_MAP=" + json.dumps(img_map, separators=(",", ":")) + ";"
        "window.U=function(p){return IMG_MAP[p]||p};"
        "(function(){function fix(n){if(n.nodeType!==1)return;var a=[];if(n.matches&&n.matches('[data-s]'))a.push(n);"
        "if(n.querySelectorAll)a=a.concat([].slice.call(n.querySelectorAll('[data-s]')));"
        "a.forEach(function(e){if(e.dataset.s&&!e.getAttribute('src'))e.src=U(e.dataset.s)})}"
        "new MutationObserver(function(ms){ms.forEach(function(m){m.addedNodes.forEach(fix)})}).observe(document.documentElement,{childList:true,subtree:true});"
        "document.addEventListener('DOMContentLoaded',function(){fix(document.body)})})();</script>\n")
    html = html.replace("<body>", "<body>\n" + resolver, 1)
    html = scale_css.apply(html)
    OUT.write_text(html, encoding="utf-8")
    print(f"{len(img_map)} images, {total/1024:.0f} KB, index.html {OUT.stat().st_size/1024:.0f} KB")

if __name__ == "__main__": main()
