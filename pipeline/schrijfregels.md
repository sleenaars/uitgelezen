# Schrijfregels Uitgelezen

## Merk
- **Uitgelezen**: de beste boeken over hoe de wereld en jijzelf werken, vertaald naar Nederland. Tagline: *Een ander perspectief.*
- **Doelgroep:** lezers van De Correspondent (25–55, hoogopgeleid, maatschappelijk betrokken, allergisch voor sensatie) én gebruikers van samenvattingsapps (20–40, zelfontwikkeling, weinig tijd). Gedeelde behoefte: *de wereld en mezelf beter begrijpen zonder tien boeken per maand te lezen.*
- **Toon:** helder, nuchter, nieuwsgierig. Geen clickbait, geen uitroeptekens in titels. Gebruik de woorden die mensen zelf typen.
- **Altijd een eigen invalshoek:** wat betekent dit voor Nederland, en wat betekent het voor jou?
- Noem het merk consequent **Uitgelezen** (met hoofdletter, één woord) en verwijs waar logisch naar de video's.

## Opbouw van elk stuk
1. **Antwoord eerst.** De eerste alinea (1–3 zinnen) beantwoordt de zoekvraag direct en noemt het zoekwoord.
2. **H2's als echte vragen** ("Waarom bouwt Nederland zo traag?"). Minimaal 3. Geen H1 in de tekst: de titel is de H1.
3. Korte alinea's (2–4 zinnen), opsommingen waar het helpt, gemiddelde zinslengte onder 20 woorden.
4. Een vaste sectie **"Wat betekent dit voor Nederland?"** en/of **"Wat betekent dit voor jou?"**.
5. **FAQ** in de frontmatter (3–5 vragen, korte antwoorden van 1–3 zinnen). Niet nog eens in de tekst.
6. 900–2.600 woorden. Liever korter en beter dan lang.
7. Minimaal **3 interne links** (afleveringen, thema's, andere stukken) en relevante externe bronnen.

## Feiten en bronnen
- **Elk cijfer met bron + datum**, gecontroleerd in een live bron (CBS, CPB, RIVM, DNB, SCP, Trimbos, ministeries, Eurostat, peer-reviewed onderzoek). Geen cijfer uit je geheugen.
- **Niets verzinnen:** geen citaten, onderzoeken, namen of cijfers die je niet live hebt gevonden. Bij twijfel weglaten.
- Zet alle gebruikte bronnen in `sources` (titel, uitgever, url, datum).

## Boeken
- Alles in **eigen woorden**. Hooguit **één kort citaat** (max 40 woorden, als `> citaat`) en alleen als de exacte woorden ertoe doen.
- Geen hoofdstuk-voor-hoofdstuk naverteling: geef de kernidee(ën), eigen analyse, kritiek en de vertaling naar Nederland.
- Vul `book` in (titel, auteur, jaar; isbn als bekend).

## Geld en gezondheid (YMYL)
- Pijlers `geld` en `mentaal-welzijn`: voorzichtig formuleren, extra (officiële) bronnen, geen persoonlijk advies. De disclaimer wordt automatisch toegevoegd.
- Nooit: beleggingsadvies voor specifieke producten, doseringen, diagnoses.

## SEO/GEO
- `seo_title` ≤ 60 tekens, zoekwoord vooraan. `description` 120–160 tekens, met de kern van het antwoord.
- Schrijf **citeerbare definities**: één heldere zin die een begrip uitlegt ("De manosfeer is ...").
- Geen kannibalisatie: één zoekwoord = één stuk. Check bestaande stukken en de kalender.
- Elk stuk moet origineel en echt nuttig zijn (geen 'scaled content'). Twijfel je of een stuk iets toevoegt? Niet publiceren.

## Frontmatter-sjabloon
```yaml
---
title: "Leesbare titel (H1)"
seo_title: "Zoekwoord vooraan, max 60 tekens"
description: "120–160 tekens met het antwoord in het kort."
slug: kort-met-streepjes
type: boek            # boek | thema | cijfers
pillar: samenleving   # samenleving | mentaal-welzijn | geld | technologie-ai | werk-gewoontes
date: 2027-01-04
keyword: hoofdzoekwoord
book: {title: ..., author: ..., year: ...}   # alleen bij boeken
video: YOUTUBE_ID                             # optioneel
faq:
  - {q: "Vraag?", a: "Kort antwoord."}
sources:
  - {title: "...", publisher: CBS, url: "https://...", date: "2026-11-01"}
social:
  linkedin: "..."
  instagram: ["slide 1", "slide 2", "..."]
  nieuwsbrief: "..."
---
```
