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
- **Elk cijfer met bron + datum** en een `claims`-regel, gecontroleerd in een live bron (CBS, CPB, RIVM, DNB, SCP, Trimbos, ministeries, Eurostat, peer-reviewed onderzoek). Geen cijfer uit je geheugen.
- **Niets verzinnen:** geen citaten, onderzoeken, namen of cijfers die je niet live hebt gevonden. Bij twijfel weglaten.
- Zet alle gebruikte bronnen in `sources` (titel, uitgever, url, datum).

## Auteursrecht (geen claims, geen licentiekosten)
- **Alles in eigen woorden.** Geen citaten uit boeken, artikelen of rapporten: ook niet kort, ook niet met bronvermelding. Feiten en cijfers zijn vrij; de formulering van een ander niet.
- **Nooit meer dan een paar woorden achter elkaar overnemen** uit een bron. De bronnencheck keurt 12 of meer overgenomen woorden automatisch af.
- **Geen beeld van anderen:** geen foto's, boekomslagen, grafieken, screenshots, logo's of illustraties van internet, ook niet "rechtenvrij" of met bronvermelding. Elk artikel krijgt automatisch een eigen deelafbeelding in de huisstijl van de site. Een foto mag alleen als Sander hem zelf heeft gemaakt en in `/assets/img/eigen/` heeft gezet.
- **Grafieken en tabellen:** maak ze zelf, met de cijfers uit de bron, als Markdown-tabel. Nooit een grafiek overnemen.
- **Boeken:** geen samenvatting die het boek vervangt (geen hoofdstuk-voor-hoofdstuk naverteling). Geef de kernideeën in eigen woorden, eigen analyse, kritiek en de vertaling naar Nederland. Vul `book` in (titel, auteur, jaar; isbn als bekend).
- Noem bij boeken en onderzoek altijd de maker (auteur, instituut) en link naar de bron.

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
claims:                       # één regel per cijfer in de tekst (wordt niet gepubliceerd)
  - zin: "De zin precies zoals in de tekst, met het cijfer."
    cijfer: "396.000"
    bron: 1                   # nummer in sources
    bewijs: "letterlijke zinsnede uit de bronpagina met het cijfer (max 30 woorden)"
beeld: {motif: fire, tone: "#6b5f52"}   # optioneel: kies het artwork van de deelafbeelding
social:
  linkedin: "..."
  instagram: ["slide 1", "slide 2", "..."]
  nieuwsbrief: "..."
---
```
