# Handleiding contentpipeline Uitgelezen

## Hoe het werkt
1. **Elke donderdag** schrijft een geplande Claude-taak de 3 stukken voor de week erna. Hij volgt `pipeline/wekelijkse-taak.md`: zoekwoorden, schrijven, bronnen live controleren en kwaliteitspoorten. Daarna opent hij een **pull request** in GitHub.
2. **Automatische bronnencheck:** GitHub haalt elke bron live op en controleert of elk cijfer klopt en of er niets letterlijk is overgenomen. Fouten gaan als rapport terug naar de taak, die de zinnen herschrijft (max. 2 rondes). Wat dan nog faalt, gaat naar de wachtrij en wordt nooit gepubliceerd.
3. **Jij krijgt daar van GitHub een mail over.** Lees de stukken in de PR. Goed? Klik op **Merge**. Iets aanpassen? Zet een opmerking in de PR, of pas de tekst direct in GitHub aan.
4. **Elke ochtend** bouwt GitHub Actions de site opnieuw (`.github/workflows/publiceer.yml`). Artikelen met de datum van vandaag gaan dan vanzelf live, met sitemap, llms.txt en JSON-LD bijgewerkt. Het slotje van afleveringen verdwijnt op hun datum.
5. **Eens per maand** werkt de taak verouderde cijfers bij, doet een GEO-check en schrijft een kort rapport in `pipeline/rapporten/`.

## Waar staat wat
| Wat | Bestand |
|---|---|
| Seizoenen en afleveringen | `content/seasons.json` |
| Merk, pijlers, sameAs-profielen | `content/site.json` |
| Artikelen (Uitgelegd) | `content/uitgelegd/*.md` |
| Contentkalender | `pipeline/kalender.yaml` |
| Schrijfregels en toon | `pipeline/schrijfregels.md` |
| Instructies van de wekelijkse taak | `pipeline/wekelijkse-taak.md` |
| Kwaliteitspoorten | `pipeline/check.py` |
| Bronnencheck (cijfers live controleren) | `pipeline/bronnencheck.py` |
| Opmaak en gedrag van de site | `src/app.html`, `src/extra.css` |
| Bouwen | `build.py` |

## Aanpassen
- **Frequentie of dagen:** pas de kalender aan en zeg het in de chat, dan pas ik het schema van de taak aan.
- **Pijler erbij:** voeg hem toe in `content/site.json` (slug, naam, intro). De thema-pagina en de checks nemen hem automatisch mee.
- **Nieuw seizoen:** voeg het toe in `content/seasons.json`. Pagina's, sitemap en llms.txt komen vanzelf.

## Kosten
- GitHub Pages en Actions: gratis bij een publieke repository.
- Schrijven: via je Claude-abonnement (geplande taak), geen aparte API-kosten.
- Zoekwoorden: gratis bronnen. Wil je later volumedata, dan kan DataForSEO erbij (betalen per gebruik). Zet dan een maandlimiet in hun account.

## Nog te doen (aanraders)
1. **Google Search Console** (gratis) koppelen aan uit-gelezen.nl en de sitemap `https://uit-gelezen.nl/sitemap.xml` indienen.
2. **Plausible of Google Analytics** toevoegen, om verkeer te meten, ook vanuit chatgpt.com en perplexity.ai.
3. **`content/site.json` → `sameAs`:** vul de URL's in van je YouTube-kanaal en andere profielen. Dat versterkt het merk "Uitgelezen" tegenover het gelijknamige tijdschrift en de rubriek.
4. **Deelafbeeldingen** worden automatisch gemaakt in de stijl van de site (espresso, crème, goud, met het artwork van de afleveringen). Per artikel kies je het artwork met `beeld:` of zet je een **eigen** foto in `/assets/img/eigen/`.

## Handmatig lokaal bouwen (optioneel)
```
pip install -r requirements.txt
python -m playwright install chromium
python pipeline/check.py --alles
python build.py        # resultaat in _site/
```

## Als iets niet live komt
- Na een merge bouwt GitHub de site opnieuw (tab **Actions** → **Bouw en publiceer**). Merget Claude zelf via de API, dan start die run niet vanzelf: start hem dan met **Run workflow** of laat Claude dat doen.
- Ingeplande stukken gaan elke ochtend vanzelf live (drie momenten per dag, voor het geval GitHub er een overslaat).
