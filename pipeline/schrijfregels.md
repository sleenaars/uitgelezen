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
- **Alles in eigen woorden.** Geen citaten uit boeken, artikelen of rapporten, ook niet kort. Feiten en cijfers zijn vrij; de formulering van een ander niet. De bronnencheck keurt 12+ overgenomen woorden af.
- **Beeld: alleen zelfgemaakt, in de stijl van de site.** Nooit foto's, omslagen, grafieken of screenshots van anderen.
  - **Grafieken en tabellen** maak je zelf met een `grafiek`-blok (zie hieronder). De site tekent ze in huisstijl, met bronvermelding. Elk getal erin wordt tegen de bron gecontroleerd.
  - **Boekomslag:** boekartikelen krijgen automatisch een eigen omslag in huisstijl (titel, auteur, artwork). Gebruik nooit de echte cover.
  - Foto's alleen van Sander zelf, in `/assets/img/eigen/`.
- **Boeken:** geen hoofdstuk-voor-hoofdstuk naverteling. Kernideeën in eigen woorden, eigen analyse en de vertaling naar Nederland. Noem altijd auteur en bron.

## Toon: wat het boek ons te bieden heeft
- Uitgelezen laat zien wat een boek ons **leert**. Geen aparte kritiekparagraaf ("zwakke kanten", "nadelen", "kritiek"). Een nuance mag in hooguit één zin, als die de lezer echt helpt.
- **Nooit** schrijven dat een boek moeilijk toepasbaar is op Nederland of dat de context te anders is. De vertaling naar Nederland is juist de kern van Uitgelezen: laat zien hóé het wel toepasbaar is.
- Sluit af met waarom het de moeite is om het boek te lezen.

## Afleveringen
- Tot de datum `afleveringen_in_blogs_vanaf` in `content/site.json` (nu 1 februari 2027) noemen blogs **geen afleveringen**: geen links naar /aflevering/, /seizoen/ of /series/, het woord "aflevering" niet, en geen `video`. Link naar thema's, andere stukken in /uitgelegd/ en /over/.
- Vanaf die datum mag het wel, en verschijnen onder elke blog automatisch links naar de afleveringen van hetzelfde thema.

## Eigen omslag (boekartikelen)
- Kies in de frontmatter `omslag: {motif, tone}`. Baseer dat op het **onderwerp** van het boek, niet op de echte kaft: geen kleuren, vormen of beelden van de echte cover overnemen.
- Motieven: paths, compass, blocks, flame, habits, threads, weeks, scale, fire, dots, bars, lane, spiral, divide, eye, sunrise. Tone: een gedempte kleur die past bij espresso en crème (bijv. #7a5a2e, #5e4c3b, #3f4a41, #6b5f52).

## Compliment en waarom-intro
- **Elk boekartikel** krijgt in de frontmatter een `compliment`: 1-2 zinnen, als een korte, positieve recensie. Benoem wat het boek bijzonder of eerlijk maakt, concreet en specifiek. Voorbeeld voor *Abundance*: "Klein en Thompson schrijven vanuit links, maar zijn het scherpst over hun eigen kamp: zelden lees je zulke eerlijke kritiek op het eigen hachje." Geen holle superlatieven ("meesterwerk", "must-read").
- **Elk cijferartikel** krijgt een `waarom`: 1-2 zinnen over waarom dit onderwerp nu speelt of ertoe doet (aanleiding, wie het raakt). Daarna volgt het antwoord met de cijfers.

## Kerncijfer (cijferartikelen)
- Geef elk cijferartikel een `kerncijfer`: het belangrijkste getal, kort (max. 8 tekens, bijv. `4,6%` of `396.000`). Het staat groot op de tegel in het overzicht. Het getal moet ook als `claims`-regel met bron in de frontmatter staan.

## Overzichtspagina
- De overzichten (/uitgelegd/ en /thema/...) tonen tegels met het artwork van de site; het nieuwste stuk staat groot bovenaan. Je hoeft daar niets voor te doen, behalve: een `description` die als korte teaser werkt (wat leer je, in 1-2 zinnen), een `omslag` bij boeken en een `kerncijfer` bij cijfers.

## Grafiek- en tabelblok
Zet in de tekst:

```grafiek
titel: Woningtekort in Nederland
type: lijn            # staaf | lijn | tabel
eenheid: ""           # bijv. "%" of " mln"
labels: [2020, 2021, 2022, 2023, 2024]
waarden: [331000, 279000, 315000, 390000, 401000]
bron: 1               # nummer in sources
```

Voor een tabel: `type: tabel`, `kolommen: [...]` en `rijen: [[label, getal, getal], ...]`. Getallen in een blok hoeven geen `claims`-regel; ze worden direct tegen de bron gecontroleerd.

## Geld en gezondheid (YMYL)
- Pijlers `geld-economie` en `mentale-gezondheid`: voorzichtig formuleren, extra (officiële) bronnen, geen persoonlijk advies. De disclaimer wordt automatisch toegevoegd.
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
pillar: samenleving   # samenleving | mentale-gezondheid | geld-economie | technologie-ai | productiviteit-gewoontes
date: 2027-01-04
keyword: hoofdzoekwoord
book: {title: ..., author: ..., year: ...}   # alleen bij boeken
video: YOUTUBE_ID                             # optioneel
faq:
  - {q: "Vraag?", a: "Kort antwoord."}
sources:
  - {title: "...", publisher: CBS, url: "https://...", date: "2026-11-01"}
compliment: "..."             # boek: 1-2 zinnen positieve recensie (verplicht)
waarom: "..."                 # cijfers: 1-2 zinnen waarom dit speelt (verplicht)
kerncijfer: "4,6%"            # cijfers: getal groot op de tegel (ook als claim)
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
