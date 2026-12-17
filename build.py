#!/usr/bin/env python3
"""Bouwt uit-gelezen.nl als statische site in _site/.

- Seizoens- en afleveringspagina's worden met een headless browser vooraf gerenderd
  uit src/app.html, zodat alle tekst in de HTML staat (goed voor Google én AI-bots).
- Artikelen (content/uitgelegd/*.md) en pijlerpagina's worden hier in Python gemaakt.
- Per pagina: eigen titel, meta description, canonical, Open Graph en JSON-LD.
- Verder: sitemap.xml, robots.txt, llms.txt, 404.html en gedeelde assets.

Gebruik:  python build.py            (vereist: pip install markdown pyyaml playwright
                                       en: python -m playwright install chromium)
Artikelen met een datum in de toekomst worden overgeslagen; de dagelijkse build in
GitHub Actions publiceert ze dus vanzelf op hun datum.
"""
from __future__ import annotations

import datetime as dt
import functools
import hashlib
import html
import http.server
import json
import math
import os
import re
import shutil
import socketserver
import sys
import threading
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"
TODAY = dt.date.fromisoformat(os.environ.get("BUILD_DATE", dt.date.today().isoformat()))

SITE = json.loads((ROOT / "content/site.json").read_text(encoding="utf-8"))
SEASONS = json.loads((ROOT / "content/seasons.json").read_text(encoding="utf-8"))
BASE = SITE["url"].rstrip("/")
PILLARS = {p["slug"]: p for p in SITE["pillars"]}
TYPES = SITE["types"]
YMYL_PILLARS = {"geld-economie", "mentale-gezondheid"}

esc = lambda s: html.escape(str(s or ""), quote=True)


# ---------------------------------------------------------------- source split
APP = (ROOT / "src/app.html").read_text(encoding="utf-8")
CSS = re.search(r"<style>(.*?)</style>", APP, re.S).group(1)
EXTRA_CSS = (ROOT / "src/extra.css").read_text(encoding="utf-8")
JS = re.search(r"<script>(.*?)</script>\s*</body>", APP, re.S).group(1)
JS = JS.replace("/*@SEASONS@*/[]", json.dumps(SEASONS, ensure_ascii=False))
FONTS = "\n".join(re.findall(r'<link rel="preconnect"[^>]*>|<link href="https://fonts[^>]*>', APP))
BODY = re.search(r"<body>(.*?)<script>", APP, re.S).group(1)
CSS_ALL = CSS + "\n" + EXTRA_CSS
VER = hashlib.sha1((CSS_ALL + JS).encode()).hexdigest()[:8]


# ---------------------------------------------------------------- helpers
def slug_of(season, ep):
    return f"s{season['number']}-{ep['n']:02d}"


def release_date(season, ep):
    if not season.get("start"):
        return None
    return dt.date.fromisoformat(season["start"]) + dt.timedelta(weeks=ep["n"] - 1)


def org_ld():
    org = {"@type": "Organization", "@id": BASE + "/#organisatie", "name": SITE["name"],
           "alternateName": f"{SITE['name']} — {SITE['tagline'].lower()}", "url": BASE + "/",
           "logo": BASE + "/assets/img/logo-donker.png", "description": SITE["description"],
           "slogan": SITE["tagline"]}
    if SITE.get("sameAs"):
        org["sameAs"] = SITE["sameAs"]
    return org


def author_ld():
    a = SITE.get("author") or {}
    if a.get("name"):
        p = {"@type": "Person", "name": a["name"]}
        if a.get("url"):
            p["url"] = a["url"]
        return p
    return {"@id": BASE + "/#organisatie"}


def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + p} for i, (n, p) in enumerate(items)]}


def page(path, title, description, main_html, *, view="static", ld=None, og_type="website",
         image=None, nav_html="", foot_html=""):
    """Schrijf één pagina naar _site/<path>/index.html (path begint en eindigt met /)."""
    full_title = title if SITE["name"] in title else f"{title} · {SITE['name']}"
    graph = [org_ld(), {"@type": "WebSite", "@id": BASE + "/#website", "name": SITE["name"], "url": BASE + "/",
                        "inLanguage": "nl-NL", "publisher": {"@id": BASE + "/#organisatie"}}] + (ld or [])
    img = image or BASE + "/assets/img/og-default.png"
    head = f"""<!doctype html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{BASE}{path}">
<meta property="og:site_name" content="{esc(SITE['name'])}">
<meta property="og:locale" content="nl_NL">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#2b2119">
<link rel="icon" type="image/png" href="/assets/img/favicon.png">
<link rel="alternate" type="text/plain" title="llms.txt" href="/llms.txt">
{FONTS}
<link rel="stylesheet" href="/assets/site.css?v={VER}">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)}</script>
</head>
<body>"""
    body = BODY.replace('<main id="main" tabindex="-1"></main>',
                        f'<main id="main" tabindex="-1" data-static="1" data-view="{view}">{main_html}</main>')
    if nav_html:
        body = body.replace('<ul class="subnav" id="nav-seasons" aria-label="Seizoenen"></ul>',
                            f'<ul class="subnav" id="nav-seasons" aria-label="Seizoenen">{nav_html}</ul>')
    if foot_html:
        body = body.replace('<ul id="foot-seasons"></ul>', f'<ul id="foot-seasons">{foot_html}</ul>')
    body = body.replace("<h2>Uitgelezen</h2>\n      <ul>", "<h2>Uitgelezen</h2>\n      <ul>" + "".join(
        f'\n        <li><a href="/thema/{p["slug"]}/">{esc(p["name"])}</a></li>' for p in SITE["pillars"]), 1)
    doc = head + body + f'<script src="/assets/site.js?v={VER}"></script>\n</body>\n</html>\n'
    target = OUT / path.strip("/") / "index.html" if path != "/404/" else OUT / "404.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(doc, encoding="utf-8")
    if path != "/404/":
        SITEMAP.append((path, PAGE_DATES.get(path, TODAY.isoformat())))


SITEMAP: list[tuple[str, str]] = []
PAGE_DATES: dict[str, str] = {}


# ---------------------------------------------------------------- prerender JS pages
def prerender(routes):
    """Render de JS-pagina's in een headless browser en geef de inhoud van <main> terug."""
    from playwright.sync_api import sync_playwright

    tmp = OUT / "_prerender"
    tmp.mkdir(parents=True, exist_ok=True)
    dev = APP.replace("/*@SEASONS@*/[]", json.dumps(SEASONS, ensure_ascii=False))
    for r in routes + ["/__og/"]:
        d = tmp / r.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(dev, encoding="utf-8")
    shutil.copytree(ROOT / "assets", tmp / "assets", dirs_exist_ok=True)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=str(tmp))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    results = {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context()
            ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1).*"), lambda route: route.abort())  # geen externe requests
            pg = ctx.new_page()
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            for r in routes:
                pg.goto(f"http://127.0.0.1:{port}{r}")
                pg.wait_for_function("document.getElementById('main').children.length > 0")
                results[r] = {
                    "main": pg.eval_on_selector("#main", "e => e.innerHTML"),
                    "nav": pg.eval_on_selector("#nav-seasons", "e => e.innerHTML"),
                    "foot": pg.eval_on_selector("#foot-seasons", "e => e.innerHTML"),
                }
            browser.close()
            if errors:
                sys.exit("JavaScript-fouten tijdens prerender:\n" + "\n".join(errors))
    finally:
        httpd.shutdown()
    return results, tmp


# ---------------------------------------------------------------- deelafbeeldingen
PILLAR_ART = {  # standaardbeeld per pijler; per artikel te overschrijven met `beeld:` in de frontmatter
    "samenleving": {"motif": "fire", "tone": "#6b5f52"},
    "mentale-gezondheid": {"motif": "compass", "tone": "#7a6450"},
    "geld-economie": {"motif": "blocks", "tone": "#a8987d", "light": True},
    "technologie-ai": {"motif": "eye", "tone": "#3f4a41"},
    "productiviteit-gewoontes": {"motif": "habits", "tone": "#566256"},
}
OG_JOBS: list[dict] = []


def og(key, kicker, title, art=None, photo=None):
    """Plan een deelafbeelding (1200×630) in huisstijl; geeft de absolute URL terug."""
    OG_JOBS.append({"key": key, "kicker": kicker, "title": title, "art": art or {"motif": "fire", "tone": "#6b5f52"},
                    "photo": photo})
    return f"{BASE}/assets/og/{key}.png"


OG_TEMPLATE = """<!doctype html><html><head><meta charset="utf-8">""" + "{fonts}" + """<style>
*{box-sizing:border-box;margin:0}body{width:1200px;height:630px;display:flex;background:#2b2119;font-family:'Source Serif 4',Georgia,serif;overflow:hidden}
.l{width:520px;padding:56px 52px 48px;display:flex;flex-direction:column;color:#fcf5db}
.brand{display:flex;align-items:center;gap:14px;font-family:Inter,system-ui,sans-serif;font-size:24px;letter-spacing:.02em}
.brand img{width:46px;height:46px;object-fit:contain}
.k{margin-top:auto;font-family:Inter,system-ui,sans-serif;font-size:17px;font-weight:600;letter-spacing:.2em;text-transform:uppercase;color:#d6982a}
.t{margin-top:16px;font-size:TITLEpx;line-height:1.12;font-weight:600}
.u{margin-top:28px;font-family:Inter,system-ui,sans-serif;font-size:17px;letter-spacing:.06em;color:#cbbd9a}
.r{flex:1;position:relative;overflow:hidden}.r svg,.r img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.r img{filter:grayscale(.35) sepia(.35) contrast(1.05) brightness(.9)}
.r:after{content:"";position:absolute;inset:0;box-shadow:inset 40px 0 60px -30px rgba(43,33,25,.9)}
</style></head><body><div class="l"><div class="brand"><img src="BASEURL/assets/img/logo-licht.png" alt="">Uitgelezen</div>
<p class="k">KICKER</p><p class="t">TITLE</p><p class="u">uit-gelezen.nl</p></div><div class="r">ART</div></body></html>"""


def render_og(serve_dir):
    """Render alle geplande deelafbeeldingen met de echte artwork-code van de site."""
    from playwright.sync_api import sync_playwright

    (OUT / "assets/og").mkdir(parents=True, exist_ok=True)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(serve_dir)))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            pg = browser.new_page(viewport={"width": 1200, "height": 630})
            pg.route(re.compile(r"^https?://(?!127\.0\.0\.1|fonts\.)"), lambda route: route.abort())
            pg.goto(f"http://127.0.0.1:{port}/__og/")
            pg.wait_for_function("typeof art === 'function'")
            for job in OG_JOBS:
                if job["photo"]:
                    art_html = f'<img src="http://127.0.0.1:{port}{esc(job["photo"])}" alt="">'
                else:
                    a = dict(job["art"]); a.setdefault("n", 1)
                    art_html = pg.evaluate("a => art(a)", a)
                size = 46 if len(job["title"]) < 48 else 38 if len(job["title"]) < 80 else 32
                doc = (OG_TEMPLATE.replace("BASEURL", f"http://127.0.0.1:{port}").replace("{fonts}", FONTS).replace("TITLEpx", f"{size}px")
                       .replace("KICKER", esc(job["kicker"])).replace("TITLE", esc(job["title"])).replace("ART", art_html))
                pg.set_content(doc, wait_until="load")
                pg.wait_for_timeout(150)
                pg.screenshot(path=str(OUT / "assets/og" / f"{job['key']}.png"))
            browser.close()
    finally:
        httpd.shutdown()


# ---------------------------------------------------------------- articles
def load_articles():
    arts = []
    for f in sorted(Path(os.environ.get("ARTICLES_DIR", ROOT / "content/uitgelegd")).glob("*.md")):
        raw = f.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
        if not m:
            sys.exit(f"{f.name}: frontmatter ontbreekt")
        meta = yaml.safe_load(m.group(1)) or {}
        meta["body_md"] = m.group(2).strip()
        meta["slug"] = meta.get("slug") or f.stem
        meta["date"] = dt.date.fromisoformat(str(meta["date"]))
        if meta.get("updated"):
            meta["updated"] = dt.date.fromisoformat(str(meta["updated"]))
        if meta.get("status", "gepubliceerd") != "gepubliceerd" or meta["date"] > TODAY:
            continue
        arts.append(meta)
    arts.sort(key=lambda a: a["date"], reverse=True)
    return arts


def fmt_date(d):
    maanden = "januari februari maart april mei juni juli augustus september oktober november december".split()
    return f"{d.day} {maanden[d.month - 1]} {d.year}"


def src_date(v):
    """Brondatum als '10 juli 2025' (accepteert date of 'YYYY-MM-DD')."""
    try:
        return fmt_date(v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v)))
    except ValueError:
        return str(v)


def reading_time(md):
    return max(1, math.ceil(len(re.findall(r"\w+", md)) / 220))


def article_card(a):
    return article_tile(a)


def art_spec(a):
    """Artwork voor een artikel: omslag (boek) > beeld > pijler."""
    base = dict(PILLAR_ART.get(a["pillar"], {"motif": "fire", "tone": "#6b5f52"}))
    beeld = {k: v for k, v in (a.get("beeld") or {}).items() if k in ("motif", "tone", "light")}
    om = {k: v for k, v in (a.get("omslag") or {}).items() if k in ("motif", "tone", "light")}
    return {**base, **beeld, **(om if a["type"] == "boek" else {})}


def art_slot(spec, cls="tile-art-svg"):
    return (f'<span class="{cls} js-art" data-motif="{esc(spec.get("motif", "fire"))}" data-tone="{esc(spec.get("tone", "#6b5f52"))}"'
            f'{" data-light=\"1\"" if spec.get("light") else ""}></span>')


def short_date(d):
    m = "jan feb mrt apr mei jun jul aug sep okt nov dec".split()
    return f"{d.day} {m[d.month - 1]} {d.year}"


def article_tile(a, featured=False):
    """Kaart voor overzichten: artwork in huisstijl (geen deelafbeelding met tekst erin), label, titel, intro, auteur."""
    spec = art_spec(a)
    tone = spec.get("tone", "#6b5f52")
    visual = art_slot(spec)
    if a["type"] == "boek" and a.get("book"):
        visual += render_omslag(a).replace('class="omslag"', 'class="omslag omslag-tegel"', 1)
    elif a["type"] == "cijfers" and a.get("kerncijfer"):
        visual += f'<span class="tile-cijfer">{esc(str(a["kerncijfer"]))}</span>'
    au = SITE.get("author") or {}
    naam = au.get("kort") or au.get("name") or "Uitgelezen"
    foto = au.get("foto", "")
    avatar = (f'<img src="{esc(foto)}" alt="" width="24" height="24" loading="lazy">'
              if foto and (ROOT / foto.lstrip("/")).exists() else f'<span class="byline-init">{esc(naam[0])}</span>')
    kop = "h2" if featured else "h3"
    return (f'<li class="tile{" tile-featured" if featured else ""}" data-type="{esc(a["type"])}">'
            f'<a href="/uitgelegd/{a["slug"]}/">'
            f'<div class="tile-art" style="--tone:{esc(tone)}" aria-hidden="true">{visual}'
            f'<span class="tile-type">{esc(TYPES.get(a["type"], a["type"]))}</span></div>'
            f'<div class="tile-body"><p class="tile-pillar">{esc(PILLARS[a["pillar"]]["name"])}</p>'
            f'<{kop} class="tile-title">{esc(a["title"])}</{kop}><p class="tile-desc">{esc(a["description"])}</p>'
            f'<p class="tile-foot"><span class="tile-au">{avatar}{esc(naam)}</span><span>{short_date(a["date"])} · {reading_time(a["body_md"])} min</span>'
            f'<span class="tile-more">{"Lees het stuk" if featured else "Lees"} <span aria-hidden="true">→</span></span></p></div></a></li>')


def tile_grid(arts, featured_first=True):
    if not arts:
        return ""
    if featured_first:
        first, rest = arts[0], arts[1:]
        return (f'<ol class="tiles tiles-featured">{article_tile(first, featured=True)}</ol>'
                + (f'<ol class="tiles">{"".join(article_tile(a) for a in rest)}</ol>' if rest else ""))
    return f'<ol class="tiles">{"".join(article_tile(a) for a in arts)}</ol>'


GRAFIEK_RE = re.compile(r"^```grafiek\s*\n(.*?)\n```\s*$", re.S | re.M)


def fmt_num(v):
    if isinstance(v, (int, float)):
        s = f"{v:,.{0 if float(v).is_integer() else 1}f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return s
    return esc(str(v))


def render_grafiek(spec, sources):
    """Eigen grafiek of tabel in huisstijl (inline SVG/HTML, geen beeld van derden)."""
    kind = spec.get("type", "staaf")
    unit = spec.get("eenheid", "")
    src = ""
    if isinstance(spec.get("bron"), int) and 1 <= spec["bron"] <= len(sources):
        s = sources[spec["bron"] - 1]
        src = f'Bron: <a href="{esc(s["url"])}" rel="noopener">{esc(s.get("publisher") or s["title"])}</a>' + (f', {esc(src_date(s["date"]))}' if s.get("date") else "")
    cap = (f'<figcaption><strong>{esc(spec.get("titel", ""))}</strong>'
           f'<span>{src}{" · " if src else ""}bewerking Uitgelezen</span></figcaption>')
    if kind == "tabel":
        cols = spec.get("kolommen", [])
        rows = spec.get("rijen", [])
        inner = ('<div class="grafiek-tabel"><table><thead><tr>' + "".join(f"<th>{esc(str(c))}</th>" for c in cols) + "</tr></thead><tbody>" +
                 "".join("<tr>" + "".join(f"<td>{fmt_num(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")
        return f'<figure class="grafiek">{inner}{cap}</figure>'
    labels, vals = spec.get("labels", []), [float(v) for v in spec.get("waarden", [])]
    hi = max(vals + [0]) or 1
    if kind == "lijn":
        W, H, L, R, T, B = 640, 300, 16, 16, 40, 44
        n = max(len(vals) - 1, 1)
        vmin = min(vals) if vals else 0
        spread = (hi - vmin) or abs(hi) or 1
        lo = 0 if vmin <= 0 or vmin < spread else vmin - spread * 0.8
        hi = hi + spread * 0.25
        xs = [L + i * (W - L - R) / n for i in range(len(vals))]
        ys = [T + (H - T - B) * (1 - (v - lo) / ((hi - lo) or 1)) for v in vals]
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
        area = f"{L},{H - B} " + pts + f" {xs[-1]:.1f},{H - B}" if xs else ""
        step = max(1, len(labels) // 6)
        svg = (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(spec.get("titel", ""))}">'
               f'<line x1="{L}" y1="{H - B}" x2="{W - R}" y2="{H - B}" class="g-as"/>'
               f'<polygon points="{area}" class="g-vlak"/>' + (f'<text x="{L}" y="{H - B - 6}" class="g-label">as begint bij {fmt_num(round(lo, 1))}{esc(unit)}</text>' if lo else "") + f'<polyline points="{pts}" class="g-lijn"/>' +
               "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" class="g-punt"/>' for x, y in zip(xs, ys)) +
               "".join(f'<text x="{xs[i]:.1f}" y="{H - B + 24}" text-anchor="{"start" if i == 0 else "end" if i == len(xs) - 1 else "middle"}" class="g-label">{esc(str(labels[i]))}</text>'
                       for i in range(0, len(labels), step) if i < len(xs)) +
               "".join(f'<text x="{x:.1f}" y="{y - 12:.1f}" text-anchor="{"start" if i == 0 else "end" if i == len(xs) - 1 else "middle"}" '
                       f'class="g-waarde">{fmt_num(v)}{esc(unit)}</text>'
                       for i, (x, y, v) in enumerate(zip(xs, ys, vals)) if len(xs) <= 8 or i == len(xs) - 1) +
               "</svg>")
        return f'<figure class="grafiek">{svg}{cap}</figure>'
    bars = "".join(f'<div class="g-rij"><span class="g-naam">{esc(str(l))}</span><span class="g-balk"><i style="width:{max(v / hi * 100, 1.5):.1f}%"></i></span>'
                   f'<span class="g-getal">{fmt_num(v)}{esc(unit)}</span></div>' for l, v in zip(labels, vals))
    return f'<figure class="grafiek"><div class="g-staaf" role="img" aria-label="{esc(spec.get("titel", ""))}">{bars}</div>{cap}</figure>'


def render_omslag(a):
    """Eigen boekomslag in huisstijl: typografisch, met het artwork van de pijler (geen echte cover)."""
    b = a.get("book") or {}
    art = {**PILLAR_ART.get(a["pillar"], {}), **(a.get("omslag") or {})}
    return (f'<div class="omslag" aria-hidden="true" style="--omslag:{art.get("tone", "#6b5f52")}">'
            + art_slot(art, "omslag-art") +
            f'<span class="omslag-titel">{esc(b.get("title", ""))}</span>'
            f'<span class="omslag-auteur">{esc(b.get("author", ""))}</span></div>')


def byline():
    au = SITE.get("author") or {}
    naam = au.get("kort") or au.get("name")
    if not naam:
        return ""
    foto = au.get("foto", "")
    img = (f'<img src="{esc(foto)}" alt="" width="36" height="36" loading="lazy">'
           if foto and (ROOT / foto.lstrip("/")).exists() else f'<span class="byline-init">{esc(naam[0])}</span>')
    link = au.get("url") or "/over/"
    return f'<p class="byline">{img}<span>Door <a href="{esc(link)}">{esc(naam)}</a></span></p>'


def render_article(a, all_articles, episodes_by_pillar, chrome):
    src_list = a.get("sources") or []
    md_src = GRAFIEK_RE.sub(lambda m: "\n" + render_grafiek(yaml.safe_load(m.group(1)) or {}, src_list) + "\n", a["body_md"])
    body = markdown.markdown(md_src, extensions=["extra", "sane_lists", "toc"])
    path = f"/uitgelegd/{a['slug']}/"
    pillar = PILLARS[a["pillar"]]
    parts = [f'<article class="wrap uitleg">',
             f'<nav class="crumbs" aria-label="Kruimelpad"><a href="/uitgelegd/">Uitgelegd</a><span aria-hidden="true">/</span>'
             f'<a href="/thema/{pillar["slug"]}/">{esc(pillar["name"])}</a></nav>',
             f'<header class="uitleg-head"><p class="card-meta"><span>{esc(TYPES.get(a["type"], a["type"]))}</span>'
             f'<span class="sep"></span><span>{esc(pillar["name"])}</span></p>',
             f'<h1>{esc(a["title"])}</h1>',
             f'<p class="uitleg-date">{fmt_date(a["date"])}' + (f' · bijgewerkt {fmt_date(a["updated"])}' if a.get("updated") else "") +
             f' · {reading_time(a["body_md"])} min lezen</p>' + byline() + '</header>']
    if a["type"] == "boek" and a.get("book"):
        hi = next(i for i, s in enumerate(parts) if '<header class="uitleg-head">' in s)
        parts[hi] = parts[hi].replace('<header class="uitleg-head">', '<header class="uitleg-head heeft-omslag">' + render_omslag(a) + '<div>')
        parts[-1] = parts[-1].replace('</header>', '</div></header>')
    if a.get("waarom"):
        parts.append(f'<p class="uitleg-waarom"><span>Waarom dit ertoe doet</span>{esc(a["waarom"])}</p>')
    if a.get("video") and (not SITE.get("afleveringen_in_blogs_vanaf") or TODAY >= dt.date.fromisoformat(SITE["afleveringen_in_blogs_vanaf"])):
        parts.append(f'<div class="season-video uitleg-video"><iframe src="https://www.youtube-nocookie.com/embed/{esc(a["video"])}?rel=0" '
                     f'title="{esc(a["title"])}" loading="lazy" allowfullscreen></iframe></div>')
    if a.get("compliment"):
        parts.append(f'<aside class="uitleg-pluim"><span>Waarom dit boek de moeite waard is</span><p>{esc(a["compliment"])}</p></aside>')
    parts.append(f'<div class="uitleg-body">{body}</div>')
    if a["pillar"] in YMYL_PILLARS or a.get("ymyl"):
        parts.append('<aside class="uitleg-note"><strong>Let op:</strong> dit artikel is algemene uitleg en geen persoonlijk '
                     + ('financieel advies. Twijfel je over je eigen situatie? Vraag een onafhankelijk adviseur.'
                        if a["pillar"] == "geld-economie" else
                        'medisch of psychologisch advies. Heb je klachten? Praat met je huisarts of een psycholoog. '
                        'Denk je aan zelfdoding? Bel 113 of 0800-0113 (gratis).') + '</aside>')
    if a.get("faq"):
        parts.append('<section class="uitleg-faq" aria-labelledby="faq-h"><h2 id="faq-h">Veelgestelde vragen</h2>' + "".join(
            f'<details><summary>{esc(q["q"])}</summary><p>{esc(q["a"])}</p></details>' for q in a["faq"]) + '</section>')
    if a.get("sources"):
        parts.append('<section class="uitleg-sources" aria-labelledby="src-h"><h2 id="src-h">Bronnen</h2><ol>' + "".join(
            f'<li><a href="{esc(s["url"])}" rel="noopener">{esc(s["title"])}</a>, {esc(s.get("publisher", ""))}'
            f'{", " + esc(src_date(s["date"])) if s.get("date") else ""}</li>' for s in a["sources"]) + '</ol></section>')
    related = [x for x in all_articles if x["pillar"] == a["pillar"] and x["slug"] != a["slug"]][:3]
    vanaf = SITE.get("afleveringen_in_blogs_vanaf")
    eps = episodes_by_pillar.get(a["pillar"], [])[:2] if not vanaf or TODAY >= dt.date.fromisoformat(vanaf) else []
    if related or eps:
        parts.append(f'<section class="uitleg-related"><h2>{"Verder lezen en kijken" if eps else "Verder lezen"}</h2><ul>' +
                     "".join(f'<li><a href="/uitgelegd/{x["slug"]}/">{esc(x["title"])}</a></li>' for x in related) +
                     "".join(f'<li><a href="/aflevering/{s}/">Aflevering: {esc(e["title"])}</a></li>' for s, e in eps) +
                     '</ul></section>')
    parts.append('</article>')

    ld = [{"@type": "Article", "headline": a["title"], "description": a["description"], "inLanguage": "nl-NL",
           "datePublished": a["date"].isoformat(), "dateModified": (a.get("updated") or a["date"]).isoformat(),
           "author": author_ld(), "publisher": {"@id": BASE + "/#organisatie"}, "mainEntityOfPage": BASE + path,
           "image": BASE + "/assets/img/og-default.png", "about": pillar["name"]},
          crumbs_ld([("Uitgelegd", "/uitgelegd/"), (pillar["name"], f"/thema/{pillar['slug']}/"), (a["title"], path)])]
    if a.get("faq"):
        ld.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["q"],
                   "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in a["faq"]]})
    if a.get("book"):
        b = a["book"]
        book = {"@type": "Book", "name": b["title"], "author": {"@type": "Person", "name": b["author"]}}
        if b.get("year"):
            book["datePublished"] = str(b["year"])
        if b.get("isbn"):
            book["isbn"] = str(b["isbn"])
        ld[0]["about"] = book
    if a.get("video") and a.get("video_upload_date"):
        ld.append({"@type": "VideoObject", "name": a["title"], "description": a["description"],
                   "thumbnailUrl": f"https://i.ytimg.com/vi/{a['video']}/hqdefault.jpg",
                   "uploadDate": str(a["video_upload_date"]), "embedUrl": f"https://www.youtube.com/embed/{a['video']}"})
    PAGE_DATES[path] = (a.get("updated") or a["date"]).isoformat()
    beeld = a.get("beeld") or {}
    photo = beeld.get("foto") if str(beeld.get("foto", "")).startswith("/assets/") else None
    art_spec = {k: beeld[k] for k in ("motif", "tone", "light") if k in beeld} or PILLAR_ART.get(a["pillar"])
    img = og(f"uitgelegd-{a['slug']}", TYPES.get(a["type"], a["type"]), a["title"], art_spec, photo)
    ld[0]["image"] = img
    page(path, a.get("seo_title") or a["title"], a["description"], "".join(parts), view="article",
         ld=ld, og_type="article", **{**chrome, "image": img})


# ---------------------------------------------------------------- build
def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / "assets/site.css").write_text(CSS_ALL, encoding="utf-8")
    (OUT / "assets/site.js").write_text(JS, encoding="utf-8")
    (OUT / "CNAME").write_text((ROOT / "CNAME").read_text())
    (OUT / ".nojekyll").write_text("")

    eps_all = [(s, e, slug_of(s, e)) for s in SEASONS for e in s["episodes"]]
    routes = ["/", "/__404/"] + [f"/seizoen/{s['number']}/" for s in SEASONS] + [f"/aflevering/{sl}/" for _, _, sl in eps_all]
    pre, pre_dir = prerender(routes)
    chrome = {"nav_html": pre["/"]["nav"], "foot_html": pre["/"]["foot"]}

    # Home + sectie-adressen (zelfde inhoud, canonical naar home)
    home_ld = [{"@type": "CreativeWorkSeries", "name": SITE["name"], "description": SITE["description"],
                "inLanguage": "nl-NL", "publisher": {"@id": BASE + "/#organisatie"}}]
    chrome["image"] = og("standaard", SITE["tagline"], "De beste boeken over hoe de wereld en jijzelf werken",
                         {"motif": "fire", "tone": "#6b5f52"})
    page("/", f"{SITE['name']} — {SITE['tagline'].lower()}", SITE["description"], pre["/"]["main"], view="home", ld=home_ld, **chrome)
    for sec in ("series", "over", "nieuwsbrief"):
        page(f"/{sec}/", f"{SITE['name']} — {SITE['tagline'].lower()}", SITE["description"], pre["/"]["main"], view="home", **chrome)
        SITEMAP.pop()  # sectie-adressen niet in de sitemap; canonical hieronder naar home
        f = OUT / sec / "index.html"
        f.write_text(f.read_text(encoding="utf-8").replace(f'href="{BASE}/{sec}/"', f'href="{BASE}/"', 1), encoding="utf-8")

    for s in SEASONS:
        path = f"/seizoen/{s['number']}/"
        ld = [{"@type": "CreativeWorkSeason", "name": f"Seizoen {s['number']}: {s['title']}", "seasonNumber": s["number"],
               "description": s.get("intro", ""), "numberOfEpisodes": len(s["episodes"]),
               "partOfSeries": {"@type": "CreativeWorkSeries", "name": SITE["name"]}},
              crumbs_ld([("Series & afleveringen", "/series/"), (f"Seizoen {s['number']}", path)])]
        v = s.get("video") or {}
        if v.get("youtube") and v.get("uploadDate"):
            ld.append({"@type": "VideoObject", "name": v.get("title", s["title"]), "description": s.get("intro", ""),
                       "thumbnailUrl": f"https://i.ytimg.com/vi/{v['youtube']}/hqdefault.jpg", "uploadDate": v["uploadDate"],
                       "embedUrl": f"https://www.youtube.com/embed/{v['youtube']}"})
        e1 = s["episodes"][0]
        img = og(f"seizoen-{s['number']}", f"Seizoen {s['number']}", s["title"],
                 {"motif": e1["motif"], "tone": e1["tone"], "light": e1.get("light", False), "n": 1})
        page(path, f"Seizoen {s['number']}: {s['title']}",
             f"{s.get('intro', '')} {len(s['episodes'])} afleveringen van 15–20 minuten.".strip(),
             pre[path]["main"], view="season", ld=ld, **{**chrome, "image": img})

    for s, e, sl in eps_all:
        path = f"/aflevering/{sl}/"
        rd = release_date(s, e)
        ep_ld = {"@type": "Episode", "name": e["title"], "episodeNumber": e["n"], "description": e["question"],
                 "inLanguage": "nl-NL", "partOfSeason": {"@type": "CreativeWorkSeason", "seasonNumber": s["number"],
                                                        "name": s["title"]},
                 "partOfSeries": {"@type": "CreativeWorkSeries", "name": SITE["name"]},
                 "about": {"@type": "Book", "name": e["book"]["title"], "author": {"@type": "Person", "name": e["book"]["author"]},
                           "datePublished": str(e["book"]["year"])}}
        if rd:
            ep_ld["datePublished"] = rd.isoformat()
        img = og(sl, f"Seizoen {s['number']} · Aflevering {e['n']:02d}", e["title"],
                 {"motif": e["motif"], "tone": e["tone"], "light": e.get("light", False), "n": e["n"]})
        page(path, f"{e['title']} — {e['book']['title']} uitgelegd", e["question"], pre[path]["main"], view="episode", image=img,
             ld=[ep_ld, crumbs_ld([("Series & afleveringen", "/series/"), (f"Seizoen {s['number']}", f"/seizoen/{s['number']}/"),
                                   (e["title"], path)])], **{k: v for k, v in chrome.items() if k != "image"})

    # Uitgelegd: artikelen, overzicht en pijlerpagina's
    arts = load_articles()
    eps_by_pillar = {}
    for s, e, sl in eps_all:
        eps_by_pillar.setdefault(e.get("pillar"), []).append((sl, e))
    for a in arts:
        render_article(a, arts, eps_by_pillar, chrome)

    def n_stukken(slug):
        n = sum(1 for a in arts if a["pillar"] == slug)
        return f"{n} {'stuk' if n == 1 else 'stukken'}" if n else "Binnenkort"
    thema_strip = ('<section class="thema-strip" aria-labelledby="thema-strip-h"><h2 id="thema-strip-h">Ontdek per thema</h2><ul>' +
                   "".join(f'<li><a href="/thema/{p["slug"]}/" style="--tone:{PILLAR_ART.get(p["slug"], {}).get("tone", "#6b5f52")}">'
                           f'{art_slot(PILLAR_ART.get(p["slug"], {}), "thema-strip-art")}'
                           f'<span class="thema-strip-name">{esc(p["name"])}</span><span class="thema-strip-n">{n_stukken(p["slug"])}</span></a></li>'
                           for p in SITE["pillars"]) + '</ul></section>')
    types_present = [t for t in TYPES if any(a["type"] == t for a in arts)]
    filters = ('<div class="tile-filter" role="group" aria-label="Filter op soort">'
               '<button type="button" aria-pressed="true" data-filter="alle">Alles</button>' +
               "".join(f'<button type="button" aria-pressed="false" data-filter="{t}">{esc(TYPES[t])}</button>' for t in types_present) +
               '</div>') if len(types_present) > 1 else ""
    listing = (filters + tile_grid(arts, featured_first=False)) if arts else (
        '<div class="reviews-empty"><p class="card-meta"><span>Binnenkort</span></p>'
        '<p>Hier verschijnen straks de eerste stukken: boeken, thema\'s en cijfers, helder uitgelegd.</p>'
        '<a class="link-arrow" href="/nieuwsbrief/">Houd me op de hoogte</a></div>')
    main_html = ('<div class="wrap reviews-page"><nav class="crumbs" aria-label="Kruimelpad"><a href="/">Home</a>'
                 '<span aria-hidden="true">/</span><span>Uitgelegd</span></nav><header class="reviews-head">'
                 '<p class="season-kicker" style="--accent:#8a5f12">Boek · Thema · Cijfers</p><h1 class="uitgelegd-h1">Uitgelegd</h1>'
                 '<p class="season-intro">De beste boeken, grote thema\'s en lastige cijfers, helder uitgelegd en vertaald naar Nederland.</p>'
                 f'</header>{listing}{thema_strip}</div>')
    page("/uitgelegd/", "Uitgelegd: boeken, thema's en cijfers",
         "Boeken, thema's en cijfers helder uitgelegd en vertaald naar Nederland: samenleving, mentaal welzijn, geld, technologie en werk.",
         main_html, view="list", ld=[crumbs_ld([("Uitgelegd", "/uitgelegd/")])], **chrome)

    for p in SITE["pillars"]:
        path = f"/thema/{p['slug']}/"
        pa = [a for a in arts if a["pillar"] == p["slug"]]
        pe = eps_by_pillar.get(p["slug"], [])
        main_html = (f'<div class="wrap reviews-page"><nav class="crumbs" aria-label="Kruimelpad"><a href="/uitgelegd/">Uitgelegd</a>'
                     f'<span aria-hidden="true">/</span><span>{esc(p["name"])}</span></nav><header class="reviews-head">'
                     f'<p class="season-kicker" style="--accent:#8a5f12">Thema</p><h1>{esc(p["name"])}</h1>'
                     f'<p class="season-intro">{esc(p["intro"])}</p></header>'
                     + (('<h2 class="thema-h">Uitgelegd</h2>' + tile_grid(pa, featured_first=False)) if pa else
                        '<p class="thema-empty">De eerste stukken over dit thema verschijnen binnenkort.</p>')
                     + (('<h2 class="thema-h">Afleveringen</h2><ul class="thema-eps">' + "".join(
                         f'<li><a href="/aflevering/{sl}/">{esc(e["title"])}</a> <span>— {esc(e["book"]["title"])}</span></li>' for sl, e in pe) + '</ul>') if pe else "")
                     + '</div>')
        img = og(f"thema-{p['slug']}", "Thema", p["name"], PILLAR_ART.get(p["slug"]))
        page(path, f"{p['name']}: de beste boeken en uitleg", p["intro"], main_html, view="list", image=img,
             ld=[{"@type": "CollectionPage", "name": p["name"], "description": p["intro"], "url": BASE + path},
                 crumbs_ld([("Uitgelegd", "/uitgelegd/"), (p["name"], path)])], **{k: v for k, v in chrome.items() if k != "image"})

    page("/404/", "Pagina niet gevonden", "Deze pagina bestaat niet.", pre["/__404/"]["main"], view="notfound", **chrome)

    # sitemap, robots, llms.txt
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"  <url><loc>{BASE}{p}</loc><lastmod>{d}</lastmod></url>\n" for p, d in SITEMAP) + "</urlset>\n", encoding="utf-8")
    bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-User", "Claude-SearchBot", "PerplexityBot",
            "Perplexity-User", "Google-Extended", "Applebot-Extended", "Googlebot", "Bingbot"]
    (OUT / "robots.txt").write_text("".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots) +
                                    "User-agent: *\nAllow: /\n\n" + f"Sitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    llms = [f"# {SITE['name']}", "", f"> {SITE['description']} Tagline: \"{SITE['tagline']}.\"", "",
            "Uitgelezen (uit-gelezen.nl) is een Nederlands videokanaal en website die per aflevering één boek gebruikt om een "
            "maatschappelijk of persoonlijk vraagstuk uit te leggen. Niet te verwarren met andere publicaties met dezelfde naam.", "",
            "## Seizoenen"] + [f"- [Seizoen {s['number']}: {s['title']}]({BASE}/seizoen/{s['number']}/): {s.get('intro', '')}" for s in SEASONS] + [
            "", "## Thema's"] + [f"- [{p['name']}]({BASE}/thema/{p['slug']}/): {p['intro']}" for p in SITE["pillars"]] + [
            "", "## Uitgelegd"] + ([f"- [{a['title']}]({BASE}/uitgelegd/{a['slug']}/): {a['description']}" for a in arts[:50]] or
                                   [f"- [Uitgelegd]({BASE}/uitgelegd/): boeken, thema's en cijfers uitgelegd."]) + [
            "", "## Afleveringen"] + [f"- [{e['title']}]({BASE}/aflevering/{sl}/): {e['question']} (boek: {e['book']['title']}, {e['book']['author']})"
                                      for s, e, sl in eps_all]
    (OUT / "llms.txt").write_text("\n".join(llms) + "\n", encoding="utf-8")
    render_og(pre_dir)
    shutil.rmtree(pre_dir, ignore_errors=True)
    doorverwijzingen = {f"thema/{o}": f"/thema/{n}/" for o, n in (SITE.get("oude_themas") or {}).items()}
    doorverwijzingen["boekreviews"] = "/uitgelegd/"
    for oud, doel in doorverwijzingen.items():
        nieuw = doel.strip("/")
        d = OUT / oud
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(
            f'<!doctype html><meta charset="utf-8"><title>Verhuisd</title><link rel="canonical" href="{BASE}/{nieuw}/">'
            f'<meta http-equiv="refresh" content="0; url=/{nieuw}/"><meta name="robots" content="noindex">'
            f'<a href="/{nieuw}/">Deze pagina is verhuisd</a>', encoding="utf-8")
    print(f"Klaar: {len(SITEMAP)} pagina's in de sitemap, {len(arts)} artikelen gepubliceerd (peildatum {TODAY}).")


if __name__ == "__main__":
    main()
