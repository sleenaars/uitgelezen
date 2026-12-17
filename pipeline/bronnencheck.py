#!/usr/bin/env python3
"""Bronnencheck: controleert zelfstandig of de cijfers in een artikel kloppen met de bron.

Elk cijfer in de tekst hoort bij een `claims`-regel in de frontmatter:

  claims:
    - zin: "Nederland had in 2025 een tekort van 396.000 woningen."   # de zin zoals in de tekst
      cijfer: "396.000"                                              # het cijfer uit die zin
      bron: 1                                                        # nummer in `sources` (1 = eerste)
      bewijs: "het woningtekort bedroeg 396 duizend woningen"        # letterlijke zinsnede uit de bron

Per claim haalt dit script de bronpagina live op en controleert:
  1. staat de zin (nog) in de tekst, en staat het cijfer in die zin?
  2. is de bron bereikbaar?
  3. staat de bewijs-zinsnede echt in de bron?
  4. komt het cijfer overeen met het cijfer in de bron? (ook 396.000 ≈ 396 duizend ≈ 0,396 miljoen)
Daarnaast: is er ergens een stuk tekst van 12+ woorden letterlijk uit een bron overgenomen?
(Dat mag niet: alles in eigen woorden, i.v.m. auteursrecht.)

Gebruik:  python pipeline/bronnencheck.py content/uitgelegd/a.md [b.md ...] [--rapport pad.md]
Exitcode 0 = alles klopt, 1 = minstens één fout (zie het rapport).
Draait automatisch in GitHub Actions bij elke pull request met concepten.
"""
from __future__ import annotations

import difflib
import html
import io
import re
import sys
from pathlib import Path

import requests
import yaml

UA = "Mozilla/5.0 (compatible; UitgelezenBronnencheck/1.0; +https://uit-gelezen.nl)"
SCALE = {"duizend": 1e3, "miljoen": 1e6, "mln": 1e6, "miljard": 1e9, "mld": 1e9, "biljoen": 1e12}
_cache: dict[str, str | Exception] = {}


def parse(path: Path):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", path.read_text(encoding="utf-8"), re.S)
    return (yaml.safe_load(m.group(1)) or {}, m.group(2)) if m else (None, "")


def norm(s: str) -> str:
    s = html.unescape(str(s)).lower()
    s = re.sub(r"[\u00a0\u2009\u202f]", " ", s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)  # markdown-links -> tekst
    s = re.sub(r"[*_`#>]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def page_text(url: str) -> str:
    if url in _cache:
        if isinstance(_cache[url], Exception):
            raise _cache[url]
        return _cache[url]
    try:
        r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "nl,en;q=0.8"}, timeout=25)
        r.raise_for_status()
        if "pdf" in r.headers.get("content-type", "") or url.lower().endswith(".pdf"):
            from pypdf import PdfReader
            text = " ".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(r.content)).pages)
        else:
            t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", r.text)
            text = re.sub(r"<[^>]+>", " ", t)
        _cache[url] = norm(text)
    except Exception as e:  # noqa: BLE001
        _cache[url] = e
        raise
    return _cache[url]


def to_number(tok: str) -> float | None:
    t = tok.replace(" ", "")
    if not re.search(r"\d", t):
        return None
    if "," in t and "." in t:                      # 1.234,5 (NL) of 1,234.5 (EN)
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:                                 # 12,5 of 1,234
        t = t.replace(",", ".") if not re.fullmatch(r"\d{1,3}(,\d{3})+", t) else t.replace(",", "")
    elif "." in t:                                 # 1.234 (NL duizendtal) of 1.5
        t = t.replace(".", "") if re.fullmatch(r"\d{1,3}(\.\d{3})+", t) else t
    try:
        return float(t)
    except ValueError:
        return None


def numbers_in(text: str) -> set[float]:
    """Alle getallen in een tekst, ook met schaalwoorden (3,4 miljoen -> 3400000)."""
    out = set()
    for m in re.finditer(r"(\d[\d.,]*\d|\d)(\s?(?:%|procent))?(\s(duizend|miljoen|mln|miljard|mld|biljoen))?", text):
        v = to_number(m.group(1))
        if v is None:
            continue
        out.add(v)
        if m.group(4):
            out.add(v * SCALE[m.group(4)])
    return out


def same(a: float, b: float) -> bool:
    return abs(a - b) <= max(1e-9, 1e-6 * max(abs(a), abs(b)))


def check_claims(path: Path) -> tuple[list[str], list[str]]:
    meta, body = parse(path)
    if meta is None:
        return [f"{path.name}: geen frontmatter"], []
    errs, oks = [], []
    text = norm(body)
    sources = meta.get("sources") or []
    for i, c in enumerate(meta.get("claims") or [], 1):
        tag = f"claim {i} ('{c.get('cijfer')}')"
        zin, cijfer, bewijs = norm(c.get("zin", "")), str(c.get("cijfer", "")), norm(c.get("bewijs", ""))
        if not (zin and cijfer and bewijs and isinstance(c.get("bron"), int)):
            errs.append(f"{tag}: zin, cijfer, bron (nummer) en bewijs zijn allemaal verplicht")
            continue
        if zin not in text:
            errs.append(f"{tag}: deze zin staat niet (letterlijk) in de tekst: \"{c['zin']}\"")
        want = numbers_in(norm(cijfer))
        if not want:
            errs.append(f"{tag}: '{cijfer}' is geen herkenbaar getal")
            continue
        if not any(same(w, z) for w in want for z in numbers_in(zin)):
            errs.append(f"{tag}: het cijfer staat niet in de bijbehorende zin")
        if not 1 <= c["bron"] <= len(sources):
            errs.append(f"{tag}: bron {c['bron']} bestaat niet in sources")
            continue
        url = sources[c["bron"] - 1].get("url", "")
        try:
            page = page_text(url)
        except Exception as e:  # noqa: BLE001
            errs.append(f"{tag}: bron onbereikbaar ({url}): {e.__class__.__name__}. Kies een bereikbare bron.")
            continue
        if bewijs in page:
            found = True
        else:
            sm = difflib.SequenceMatcher(None, page, bewijs, autojunk=False)
            m = sm.find_longest_match(0, len(page), 0, len(bewijs))
            found = m.size >= 0.85 * len(bewijs)
        if not found:
            errs.append(f"{tag}: de bewijs-zinsnede staat niet in de bron ({url}). Neem een letterlijke zinsnede over "
                        f"uit de tekst van de pagina (geen tabel die via JavaScript laadt), of kies een andere bron.")
            continue
        have = numbers_in(bewijs)
        if not any(same(w, h) for w in want for h in have):
            errs.append(f"{tag}: CIJFER WIJKT AF. In de tekst: {cijfer}; in de bron: "
                        f"{', '.join(sorted({f'{h:g}' for h in have})) or 'geen getal'} ({url})")
        else:
            oks.append(f"{tag}: klopt met {url}")

    # eigen grafieken/tabellen: elk getal moet in de bron staan
    for blok in re.findall(r"^```grafiek\s*\n(.*?)\n```", body, re.S | re.M):
        try:
            g = yaml.safe_load(blok) or {}
        except Exception:  # noqa: BLE001
            continue
        tag = f"grafiek '{g.get('titel', '?')}'"
        b = g.get("bron")
        if not (isinstance(b, int) and 1 <= b <= len(sources)):
            errs.append(f"{tag}: geen geldige bron")
            continue
        url = sources[b - 1].get("url", "")
        try:
            have = numbers_in(page_text(url))
        except Exception as e:  # noqa: BLE001
            errs.append(f"{tag}: bron onbereikbaar ({url}): {e.__class__.__name__}")
            continue
        vals = list(g.get("waarden") or []) + [c for r in (g.get("rijen") or []) for c in r[1:]]
        mis = [v for v in vals if isinstance(v, (int, float)) and not any(same(float(v), h) for h in have)]
        if mis:
            errs.append(f"{tag}: CIJFER(S) NIET IN BRON: {', '.join(f'{v:g}' for v in mis[:8])} ({url})")
        else:
            oks.append(f"{tag}: alle {len(vals)} waarden gevonden in {url}")

    # letterlijke overname uit bronnen (auteursrecht)
    words = re.findall(r"[a-zà-ÿ0-9']+", text)
    grams = {" ".join(words[i:i + 12]) for i in range(max(0, len(words) - 11))}
    for s in sources:
        url = s.get("url", "")
        try:
            page = page_text(url)
        except Exception:  # noqa: BLE001
            continue
        pw = re.findall(r"[a-zà-ÿ0-9']+", page)
        hits = [g for g in (" ".join(pw[i:i + 12]) for i in range(max(0, len(pw) - 11))) if g in grams]
        if hits:
            errs.append(f"letterlijke overname (12+ woorden) uit {url}: \"{hits[0]}…\". Herschrijf in eigen woorden.")
    return errs, oks


def main(argv):
    args = argv[1:]
    report_path = None
    if "--rapport" in args:
        i = args.index("--rapport")
        report_path = Path(args[i + 1])
        del args[i:i + 2]
    if not args:
        print(__doc__)
        return 0
    lines, failed = ["# Bronnencheck", ""], 0
    for a in args:
        p = Path(a)
        errs, oks = check_claims(p)
        failed += bool(errs)
        lines.append(f"## {'❌' if errs else '✅'} {p.name}")
        lines += [f"- ✗ {e}" for e in errs] + [f"- ✓ {o}" for o in oks] + [""]
    lines.append(f"**{len(args) - failed}/{len(args)} artikelen zonder fouten.**")
    out = "\n".join(lines)
    print(out)
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(out + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
