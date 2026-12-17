#!/usr/bin/env python3
"""Kwaliteitspoorten voor Uitgelezen-artikelen. Draait vóór elke publicatie.

Gebruik:  python pipeline/check.py content/uitgelegd/mijn-artikel.md [meer.md ...]
          python pipeline/check.py --alles
Exitcode 0 = alles geslaagd, 1 = minstens één stuk faalt (zie de melding per regel).

Wat automatisch gecontroleerd wordt (de inhoudelijke feitencheck doet de schrijftaak zelf,
tegen live bronnen; dit script bewaakt de harde regels):
  - frontmatter compleet; type, pijler en slug geldig; datum geldig
  - SEO: seo_title ≤ 60 tekens met het zoekwoord vooraan, description 120–160 tekens
  - antwoord-eerst: eerste alinea 1–3 zinnen en noemt het onderwerp
  - structuur: ≥ 3 H2's, waarvan de meeste als vraag; FAQ met ≥ 3 vragen
  - lengte 900–2.600 woorden; gemiddelde zinslengte ≤ 22 woorden
  - ≥ 3 interne links naar bestaande pagina's; ≥ 2 externe bronnen met datum
  - cijfers in de tekst → er moeten bronnen met datum zijn
  - auteursrecht: geen citaten, geen beeld van buiten de site; grafieken, tabellen en omslagen alleen zelfgemaakt
  - boek: compliment verplicht; cijfers: waarom-intro verplicht; grafiekblokken geldig met bron
  - elk cijfer in de tekst heeft een claim met bron (de bronnencheck controleert die live)
  - boekartikelen: boekgegevens compleet
  - geen kannibalisatie: geen ander artikel met hetzelfde zoekwoord of bijna dezelfde titel
  - geen duplicaat: < 25% overlap (5-woordreeksen) met andere artikelen
  - geen clickbait-woorden in titels
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ART_DIR = ROOT / "content/uitgelegd"
SITE = json.loads((ROOT / "content/site.json").read_text(encoding="utf-8"))
SEASONS = json.loads((ROOT / "content/seasons.json").read_text(encoding="utf-8"))
PILLARS = {p["slug"] for p in SITE["pillars"]}
TYPES = set(SITE["types"])
CLICKBAIT = ["schokkend", "je gelooft nooit", "dit moet je", "ongelooflijk", "geheim dat", "niemand vertelt",
             "nummer 7", "verbijsterend", "must-read", "shocking"]


def parse(path: Path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m:
        return None, raw
    return (yaml.safe_load(m.group(1)) or {}), m.group(2).strip()


def known_paths():
    paths = {"/", "/uitgelegd/", "/series/", "/over/", "/nieuwsbrief/"}
    paths |= {f"/thema/{p}/" for p in PILLARS}
    for s in SEASONS:
        paths.add(f"/seizoen/{s['number']}/")
        paths |= {f"/aflevering/s{s['number']}-{e['n']:02d}/" for e in s["episodes"]}
    for f in ART_DIR.glob("*.md"):
        meta, _ = parse(f)
        if meta:
            paths.add(f"/uitgelegd/{meta.get('slug') or f.stem}/")
    return paths


def words(text):
    return re.findall(r"[A-Za-zÀ-ÿ0-9']+", text.lower())


def shingles(text, n=5):
    w = words(text)
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def plain(md):
    md = re.sub(r"```.*?```", " ", md, flags=re.S)
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)
    return re.sub(r"[#>*_`|-]", " ", md)


def check(path: Path, others: list[Path], paths: set[str]):
    errs, warns = [], []
    meta, body = parse(path)
    if meta is None:
        return ["geen frontmatter (--- ... ---) gevonden"], []
    req = ["title", "seo_title", "description", "type", "pillar", "date", "keyword", "faq", "sources"]
    for k in req:
        if not meta.get(k):
            errs.append(f"veld ontbreekt: {k}")
    if errs:
        return errs, warns
    slug = meta.get("slug") or path.stem
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug) or len(slug) > 70:
        errs.append(f"slug '{slug}' moet kort zijn, kleine letters, cijfers en streepjes")
    if meta["type"] not in TYPES:
        errs.append(f"type '{meta['type']}' moet een van {sorted(TYPES)} zijn")
    if meta["pillar"] not in PILLARS:
        errs.append(f"pijler '{meta['pillar']}' moet een van {sorted(PILLARS)} zijn")
    try:
        dt.date.fromisoformat(str(meta["date"]))
    except ValueError:
        errs.append("date moet JJJJ-MM-DD zijn")

    kw = str(meta["keyword"]).lower()
    st = str(meta["seo_title"])
    if len(st) > 60:
        errs.append(f"seo_title is {len(st)} tekens (max 60)")
    if kw.split()[0] not in st.lower()[: max(25, len(kw) + 10)]:
        warns.append("zoekwoord staat niet vooraan in seo_title")
    d = str(meta["description"])
    if not 120 <= len(d) <= 160:
        errs.append(f"description is {len(d)} tekens (120–160)")
    for t in (meta["title"], st):
        if any(c in t.lower() for c in CLICKBAIT) or t.count("!") > 0:
            errs.append(f"clickbait-taal in titel: '{t}'")

    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    first = next((p for p in paras if not p.startswith(("#", ">", "-", "*", "|"))), "")
    sents = [s for s in re.split(r"(?<=[.!?])\s+", plain(first).strip()) if s]
    if not 1 <= len(sents) <= 3:
        errs.append(f"antwoord-eerst: eerste alinea heeft {len(sents)} zinnen (1–3)")
    if not set(words(kw)) & set(words(first)):
        warns.append("eerste alinea noemt het zoekwoord niet")

    h2 = re.findall(r"^## (.+)$", body, re.M)
    if len(h2) < 3:
        errs.append(f"{len(h2)} H2's (minimaal 3)")
    elif sum(h.strip().endswith("?") for h in h2) < len(h2) / 2:
        errs.append("minder dan de helft van de H2's is een echte vraag")
    if re.search(r"^# ", body, re.M):
        errs.append("gebruik geen H1 in de tekst; de titel is de H1")
    faq = meta.get("faq") or []
    if len(faq) < 3 or not all(isinstance(q, dict) and q.get("q") and q.get("a") for q in faq):
        errs.append("FAQ moet ≥ 3 items hebben met q en a")

    text = plain(body)
    n = len(words(text))
    if not 900 <= n <= 2600:
        errs.append(f"{n} woorden (900–2.600)")
    all_s = [s for s in re.split(r"(?<=[.!?])\s+", text) if len(words(s)) > 2]
    avg = sum(len(words(s)) for s in all_s) / max(1, len(all_s))
    if avg > 22:
        errs.append(f"gemiddelde zinslengte {avg:.0f} woorden (max 22): schrijf korter")

    links = re.findall(r"\]\((/[^)\s]*)\)", body)
    internal = {l if l.endswith("/") else l + "/" for l in links}
    bad = [l for l in internal if l not in paths]
    if bad:
        errs.append(f"interne links naar niet-bestaande pagina's: {bad}")
    if len(internal - set(bad)) < 3:
        errs.append(f"{len(internal - set(bad))} geldige interne links (minimaal 3)")
    # afleveringen pas noemen vanaf de ingestelde datum
    site = json.loads((ROOT / "content/site.json").read_text(encoding="utf-8"))
    vanaf = site.get("afleveringen_in_blogs_vanaf")
    datum = meta.get("date")
    if vanaf and datum and str(datum) < vanaf:
        if [l for l in internal if re.match(r"/(aflevering|seizoen|series)/", l)] or re.search(r"\baflevering", text, re.I) or meta.get("video"):
            errs.append(f"vóór {vanaf} geen verwijzingen naar afleveringen (geen links naar /aflevering/, /seizoen/ of /series/, "
                        "het woord 'aflevering' en geen video). Link naar thema's, /uitgelegd/ of /over/.")
    # geen kritiekparagraaf
    kritiek = [h for h in h2 if re.search(r"zwak|kritiek|nadel|minpunt|beperking|toepasbaar", h, re.I)]
    if kritiek:
        errs.append(f"geen aparte kritiekparagraaf ({kritiek[0]!r}): Uitgelezen belicht wat een boek ons te bieden heeft")
    if re.search(r"(minder|moeilijk|niet|lastig)\s+(toepasbaar|van toepassing|te vertalen|over te zetten)", text, re.I):
        errs.append("geen kritiek dat het boek moeilijk toepasbaar is op Nederland: de vertaling naar Nederland is juist de kern")
    srcs = meta.get("sources") or []
    good_src = [s for s in srcs if isinstance(s, dict) and str(s.get("url", "")).startswith("http") and s.get("date")]
    if len(good_src) < 2:
        errs.append("minimaal 2 bronnen met url en datum nodig")
    if re.search(r"\b\d{1,3}([.,]\d+)?\s?(%|procent|miljoen|miljard|duizend)", text) and len(good_src) < 2:
        errs.append("er staan cijfers in de tekst zonder voldoende bronnen")

    # auteursrecht: geen citaten, geen overgenomen beeld
    if re.findall(r"^\s*>", body, re.M):
        errs.append("geen citaten (blockquotes) gebruiken: alles in eigen woorden")
    if re.search(r'[„"“][^"”„]{60,}["”]', body):
        errs.append("lang stuk tussen aanhalingstekens gevonden: herschrijf in eigen woorden")
    for src in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", body) + re.findall(r'<img[^>]+src="([^"]+)"', body):
        if not src.startswith("/assets/"):
            errs.append(f"afbeelding van buiten de site ({src}): alleen eigen beeld uit /assets/ toegestaan")
    foto = str((meta.get("beeld") or {}).get("foto", ""))
    if foto and not foto.startswith("/assets/img/eigen/"):
        errs.append("beeld.foto mag alleen een eigen foto zijn uit /assets/img/eigen/")

    # elk cijfer moet herleidbaar zijn naar een claim (de bronnencheck controleert die live)
    claims = meta.get("claims") or []
    claim_nums = set()
    missing = []
    for c in claims:
        if isinstance(c, dict):
            claim_nums |= set(re.findall(r"\d[\d.,]*", str(c.get("cijfer", ""))))
    for m in re.finditer(r"(\d[\d.,]*\d|\d)\s?(%|procent|miljoen|miljard|duizend|euro|keer)|€\s?(\d[\d.,]*)|\b(\d{1,3}(?:\.\d{3})+|\d{4,})\b", text):
        num = m.group(1) or m.group(3) or m.group(4)
        if m.group(4) and re.fullmatch(r"(1[89]|20|21)\d\d", num):
            continue  # jaartal
        if num not in claim_nums:
            missing.append(m.group(0).strip())
    if missing:
        errs.append(f"{len(missing)} cijfer(s) zonder claim met bron: {', '.join(dict.fromkeys(missing[:8]))}"
                    + (" …" if len(missing) > 8 else "") + " (voeg claims toe in de frontmatter)")
    # eigen grafieken/tabellen
    for blok in re.findall(r"^```grafiek\s*\n(.*?)\n```", body, re.S | re.M):
        try:
            g = yaml.safe_load(blok) or {}
        except Exception:  # noqa: BLE001
            errs.append("grafiek-blok is geen geldige YAML")
            continue
        n_src = len(meta.get("sources") or [])
        if not g.get("titel"):
            errs.append("grafiek mist een titel")
        if not (isinstance(g.get("bron"), int) and 1 <= g["bron"] <= n_src):
            errs.append(f"grafiek '{g.get('titel', '?')}': bron moet een nummer uit sources zijn")
        if g.get("type", "staaf") in ("staaf", "lijn") and len(g.get("labels") or []) != len(g.get("waarden") or [1]):
            errs.append(f"grafiek '{g.get('titel', '?')}': labels en waarden moeten even lang zijn")
        if g.get("type") == "tabel" and not g.get("rijen"):
            errs.append(f"tabel '{g.get('titel', '?')}' heeft geen rijen")
    if meta["type"] == "boek" and len(str(meta.get("compliment", "")).split()) < 12:
        errs.append("boekartikel mist 'compliment': 1-2 zinnen over waarom het boek de moeite waard is (bijv. wat het eerlijk of verrassend maakt)")
    if meta.get("kerncijfer"):
        kc = re.sub(r"\s", "", str(meta["kerncijfer"]))
        if len(kc) > 8:
            errs.append("kerncijfer is te lang voor de tegel (max. 8 tekens, bijv. '4,6%' of '396.000')")
        if not any(re.sub(r"[^\d,.]", "", kc) and re.sub(r"[^\d,.]", "", kc) in re.sub(r"\s", "", str(c.get("cijfer", ""))) for c in (meta.get("claims") or [])):
            errs.append("kerncijfer moet ook als claim (met bron) in de frontmatter staan")
    if meta["type"] == "cijfers" and len(str(meta.get("waarom", "")).split()) < 12:
        errs.append("cijferartikel mist 'waarom': 1-2 zinnen over waarom dit onderwerp nu speelt of ertoe doet")
    if meta["type"] == "boek":
        b = meta.get("book") or {}
        if not (b.get("title") and b.get("author") and b.get("year")):
            errs.append("boekartikel mist book.title, book.author of book.year")

    mine = shingles(text)
    for o in others:
        om, ob = parse(o)
        if not om:
            continue
        if str(om.get("keyword", "")).lower() == kw:
            errs.append(f"kannibalisatie: {o.name} heeft hetzelfde zoekwoord '{kw}'")
        a, b = set(words(meta["title"])), set(words(om.get("title", "")))
        if a and len(a & b) / len(a | b) > 0.7:
            errs.append(f"titel lijkt te veel op {o.name}")
        theirs = shingles(plain(ob))
        if mine and theirs and len(mine & theirs) / len(mine) > 0.25:
            errs.append(f"duplicaat: >25% overlap met {o.name}")
    return errs, warns


def main(argv):
    if argv[1:] == ["--alles"]:
        files = sorted(ART_DIR.glob("*.md"))
        if not files:
            print("Nog geen artikelen om te controleren.")
            return 0
    else:
        files = [Path(a) for a in argv[1:]]
    if not files:
        print(__doc__)
        return 0
    paths = known_paths()
    failed = 0
    for f in files:
        others = [o for o in ART_DIR.glob("*.md") if o.resolve() != f.resolve()]
        errs, warns = check(f, others, paths)
        status = "FAALT" if errs else "OK"
        print(f"[{status}] {f.name}")
        for e in errs:
            print(f"   ✗ {e}")
        for w in warns:
            print(f"   ! {w}")
        failed += bool(errs)
    print(f"\n{len(files) - failed}/{len(files)} geslaagd")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
