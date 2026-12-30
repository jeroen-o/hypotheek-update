# Hypotheken Update

Werkplaats voor de consumentennieuwsbrief **Hypotheken Update**: artikelen schrijven,
edities samenstellen, publiceren en promoten. Alles draait in de browser, zonder
installatie, op <https://jeroen-o.github.io/hypotheek-update/>.

## Pagina's

| Pagina | Waarvoor |
|---|---|
| `site/` | Publieke homepage en nieuwssite voor particulieren |
| `index.html` | Nieuwsbrief samenstellen, personaliseren en exporteren |
| `artikel.html` | Artikel schrijven met B1-check en AFM-signalering |
| `bibliotheek.html` | Artikelen uit Word importeren of zelf toevoegen |
| `edities.html` | Voorbeeldedities 114 tot en met 117 |
| `huisstijl.html` | Logo, favicon, kleuren en contrastwaarden |
| `marketing.html` | Deelteksten, carrousel, story, flyer en handtekeningbanner |

## Edities bouwen vanaf de opdrachtregel

```bash
python3 build.py edities/117_fun.json              # één editie
python3 build.py --all --mailchimp                 # alles, inclusief Mailchimp-template
```

Resultaat: `dist/hypnwkr/<nr>_<code>/index.html` plus `mailchimp.html` en de foto's.
Alleen de Python-standaardbibliotheek, geen dependencies. De opbouw en de
kleurberekening zijn identiek aan die van de browsertool, dus preview en build
leveren dezelfde pagina.

### Contentbestand

```jsonc
{
  "editie": 117, "code": "fun", "titel": "Hypotheek update 117",
  "header_src": "https://jeroen-o.github.io/hypotheek-update/assets/header-hypotheken-update@2x.png",
  "kantoor": { "naam": "...", "adres": "...", "postcode": "...", "plaats": "...",
               "telefoon": "...", "email": "...", "website": "...", "logo": "https://..." },
  "kleuren": { "primair": "#1d4e46", "accent": "#c8872f" },
  "intro": { "kop": "...", "alineas": ["...", "..."] },
  "hoofdartikel": { "kop": "...", "tekst": "...", "link": "...", "afbeelding": "foto's/img1.jpg" },
  "teasers": [ { "kop": "...", "tekst": "...", "link": "...", "afbeelding": "foto's/img2.jpg" } ],
  "delen": { "whatsapp": true, "linkedin": true, "facebook": true, "email": false },
  "cta": { "voor": "...", "linktekst": "...", "na": "..." },
  "afmeld_link": "...", "disclaimer": "..."
}
```

Foto's horen in `edities/<nr>_<code>/foto's/` als `img1.jpg` tot en met `img4.jpg`
(hoofdartikel 200x133, teasers 212x141). In teksten zijn alleen `<strong>`, `<em>`,
`<b>`, `<i>` en `<br />` toegestaan; de rest wordt ge-escaped.

## Nieuwe editie toevoegen

1. Kopieer het laatste JSON-bestand naar `edities/<nr>_<code>.json`.
2. Vul editienummer, code, intro en de vier artikelen in.
3. Zet de foto's klaar in `edities/<nr>_<code>/foto's/`.
4. `python3 build.py edities/<nr>_<code>.json --mailchimp`
5. Upload `dist/hypnwkr/<nr>_<code>/` naar de webserver.

Of doe stap 1 tot en met 4 in de browser op `index.html` en kopieer daar het
resultaat; de JSON die je daar exporteert past precies in `edities/`.

## Op de site van een adviseur

Het nieuwsoverzicht is in te sluiten met de kantoorgegevens in de URL:

```
site/nieuws.html?embed=1&kantoor=Naam&logo=https://…&tel=033-1234567&mail=info@…&web=https://…&kleur=%231d4e46&accent=%23c8872f
```

Met `embed=1` vervallen de sitekop en de navigatie, en verschijnt in plaats daarvan
een balk met het logo en de contactgegevens van het kantoor. De generator maakt de
insluitcode kant-en-klaar: iframe met het nieuwsoverzicht, iframe met één editie, of
een knop die naar het nieuws linkt.

## Deelknoppen

De knoppen onder elk artikel zijn pillen met de kanaalnaam: WhatsApp gevuld in het
groen van dat kanaal, de rest wit met een rand. Er zitten bewust geen merklogo's in —
die mag ik niet namaken. Wil je de officiële iconen gebruiken, haal ze dan op bij de
merken zelf (WhatsApp Brand Center, LinkedIn Brand Resources, Meta Brand Resources),
zet ze als `whatsapp.png`, `linkedin.png`, `facebook.png` en `email.png` van 48x48 in
`assets/deel/`, en zet `gebruikIconen` in `index.html` en `GEBRUIK_ICONEN` in
`build.py` op `true`. Lees daarbij hun voorwaarden; die stellen eisen aan grootte,
witruimte en vervorming.

## Huisstijl

Diepblauw `#003664`, donkerblauw `#002b4e` en goud `#ddb743`, verdeeld volgens
60-30-10. Logo en favicon staan als vectorpaden in `assets/`, zodat ze overal
gelijk renderen. De volledige set met contrastwaarden staat op `huisstijl.html`.

Per kantoor kunnen de kleuren meebewegen met het kantoorlogo. De generator leidt
een hoofd- en accentkleur uit het logo af en verdonkert linkkleuren automatisch
tot ze minstens 4,5:1 contrast halen op wit.

## Compliance

Zowel de browsertool als `build.py` signaleert garantie- en superlatiefwoorden
("gegarandeerd", "goedkoopste", "beste rente", "risicoloos") en ontbrekende
artikellinks, afmeldlink of disclaimer. Dat is signalering, geen goedkeuring: de
redactionele AFM-toets blijft mensenwerk. Disclaimer, AFM-registratievermelding,
KiFiD-aansluiting en afmeldlink zitten vast in elke editie.
