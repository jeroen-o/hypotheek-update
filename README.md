# Hypotheek Update — editiegenerator

Bouwt een complete nieuwsbriefeditie (`index.html`) voor
`hypotheken-update.nl/hypnwkr/<nr>_<code>/` uit één JSON-contentbestand.
Pure Python-standaardbibliotheek, geen dependencies, geen externe API's.

## Werkwijze

```bash
python3 build.py edities/116_nty.json      # één editie
python3 build.py --all                     # alle edities in edities/
```

Resultaat: `dist/hypnwkr/<nr>_<code>/index.html` (plus `foto's/` als die
naast het JSON-bestand staan).

## Mappenstructuur

```
index.html                de nieuwsbrieftool (GitHub Pages)
templates/editie.html     volledige editiepagina met {{PLACEHOLDERS}}
templates/teaser.html     herhaalblok voor de drie teasers
edities/116_nty.json      content van editie 116
edities/116_nty/foto's/   img1.jpg t/m img4.jpg (optioneel, wordt meegekopieerd)
build.py                  generator
dist/                     bouwresultaat (niet handmatig bewerken)
```

## Contentbestand

```jsonc
{
  "editie": 116,
  "code": "nty",                  // drieletterige editiecode uit de URL
  "titel": "Hypotheek update 116",
  "intro": { "kop": "...", "alineas": ["...", "..."] },
  "hoofdartikel": { "kop": "...", "tekst": "...", "link": "...", "afbeelding": "foto's/img1.jpg" },
  "teasers": [ { "kop": "...", "tekst": "...", "link": "...", "afbeelding": "foto's/img2.jpg" } ],
  "cta": { "voor": "...", "linktekst": "...", "mail": "...", "na": "..." },
  "afmeld_link": "..."
}
```

In `kop`, `tekst` en `alineas` zijn alleen `<strong>`, `<em>`, `<b>`, `<i>`
en `<br />` toegestaan; al het overige wordt ge-escaped.

## Nieuwe editie toevoegen

1. Kopieer het laatste JSON-bestand naar `edities/<nr>_<code>.json`.
2. Pas editienummer, code, titel, intro en de vier artikelen aan.
3. Zet de foto's in `edities/<nr>_<code>/foto's/` als `img1.jpg` t/m `img4.jpg`
   (hoofdartikel 200×133, teasers 212×141).
4. `python3 build.py edities/<nr>_<code>.json`
5. Upload `dist/hypnwkr/<nr>_<code>/` naar de webserver.

## Huisstijl (afgeleid van de live edities)

| Element | Waarde |
|---|---|
| Container | 700 px, wit op `#f9f9f9` |
| Koppen H1/H2 | `#2c384e`, Helvetica/Arial, uppercase, 28 px / 22 px |
| Introblok | achtergrond `#faecc1` |
| Knop "Lees verder" | achtergrond `#ddb743`, tekst `#2c384e`, 16 px |
| Teaserkop | `#333333`, Arial bold, 20 px |
| Link "Lees verder >>" | `#3aaee0`, bold |
| Overige links | `#2ba6cb` |
| Bodytekst | `#333333`, Arial 14 px / 21 px |
| Footer | `#8d8d8d`, Arial 11 px |
| Header-afbeelding | `../header-hypotheken-nieuwsbrief.jpg`, 700×137 |

## Compliance

`build.py` signaleert bij elke build mogelijke garantie- en superlatiefwoorden
("gegarandeerd", "goedkoopste", "beste rente", "risicoloos", …) in de content.
Dat is een hulpmiddel, geen goedkeuring: de redactionele AFM-toets blijft
mensenwerk. De vaste disclaimer, de AFM-registratievermelding, de
KiFiD-aansluiting en de afmeldlink staan in de template en moeten in elke
editie blijven staan.

## Nieuwsbrieftool (browser)

De tool draait live op **https://jeroen-o.github.io/hypotheek-update/** en staat
als `index.html` in de root van deze repo: één standalone HTML-bestand, geen
installatie of build-step nodig. Je vult de editie in, ziet links
het formulier en rechts een live preview, en kopieert daarna de volledige
`index.html` of het JSON-contentbestand voor `build.py`.

De tool controleert tijdens het typen op ontbrekende artikellinks, een
ongeldig e-mailadres, een ontbrekende afmeldlink of disclaimer, te lange
teaserteksten en mogelijke garantie- en superlatiefwoorden.

De tool slaat niets op (geen localStorage): wat je invult is weg bij het
sluiten van het tabblad. Bewaar een editie door het JSON te kopiëren en als
`edities/<nr>_<code>.json` in deze repo te zetten. Met "JSON laden" haal je
een bestaande editie weer terug in het formulier.
