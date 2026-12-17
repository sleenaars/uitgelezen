# Uitgelezen

Website van [uit-gelezen.nl](https://uit-gelezen.nl): de beste boeken over hoe de wereld en jijzelf werken, vertaald naar Nederland.

- `build.py` bouwt de statische site in `_site/` (vooraf gerenderde HTML, SEO/GEO-metadata, sitemap, robots.txt, llms.txt).
- GitHub Actions bouwt en publiceert bij elke wijziging en elke ochtend (`.github/workflows/publiceer.yml`).
- De contentpipeline staat in `pipeline/`: zie **[pipeline/HANDLEIDING.md](pipeline/HANDLEIDING.md)**.

De mappen `aflevering/`, `seizoen/` enz. en `index.html` in de hoofdmap zijn de oude handmatige versie; ze verdwijnen zodra GitHub Pages op "GitHub Actions" staat.
