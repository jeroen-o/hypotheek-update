# Hypotheken Update — projectcontext

Werkplaats voor de consumentennieuwsbrief **Hypotheken Update** van DFO: artikelen
schrijven, edities samenstellen, publiceren en promoten. Alles draait in de browser
of via één Python-script. Live op <https://jeroen-o.github.io/hypotheek-update/>.

Eigenaar: Jeroen Oversteegen. Werktaal Nederlands — code, commits, comments en
interface allemaal in het Nederlands.

## Uitgangspunten

- **Standalone HTML in één bestand per pagina.** Geen build-step, geen bundler,
  geen framework. Externe scripts alleen van cdnjs (jsPDF, QRious, Mammoth).
- **Geen localStorage** in iets dat in een Google Site ingesloten kan worden.
  De bibliotheekpagina gebruikt het wel, met try/catch, want die draait zelfstandig.
- Nederlandse getalsnotatie in UI's (€ 1.234,56).
- Tegels en blokken horizontaal én verticaal uitlijnen: gelijke rijhoogtes,
  kolomranden op één lijn.
- Is een tarief of prijs onbekend, zet dan "op aanvraag" in plaats van een schatting.
- AFM- of compliancegevoelige claims expliciet markeren en het risico benoemen.

## Structuur

```
index.html          nieuwsbriefgenerator (preview, personalisatie, export, insluitcode)
artikel.html        artikel schrijven met B1-check en jargonsignalering
bibliotheek.html    archief doorzoeken, Word importeren, zelf toevoegen
edities.html        overzicht van alle edities, gevoed door edities/overzicht.json
huisstijl.html      logo, favicon, kleuren, contrastmatrix, deeliconen
marketing.html      deelteksten, LinkedIn-carrousel, story, A5-flyer, handtekeningbanner
nieuw-design.html   onderbouwing van het ontwerp van de nieuwsbrief, met WCAG-toets
voorstel/           voorbeeldbestanden bij die pagina: nieuw ontwerp en vorige opmaak
site/index.html     publieke homepage
site/nieuws.html    publiek nieuwsoverzicht, in te sluiten met ?embed=1
site/site.css       gedeelde stijl van de publieke site
site/nieuws-data.js voorbeeldartikelen van de nieuwssite
build.py            bouwt edities vanaf de opdrachtregel
edities/*.json      contentbestanden per editie
edities/<nr>_<code>/foto's/  img1.jpg t/m img4.jpg
artikelen/*.json    artikelen per editie plus archief.json
assets/             logo, favicon, deelafbeelding, kantoorlogo, deeliconen, fotobank
dist/hypnwkr/       bouwresultaat, wordt meegecommit zodat Pages het serveert
```

## Twee implementaties, één uitkomst

`index.html` (JavaScript) en `build.py` (Python) bouwen allebei de nieuwsbrief-HTML.
Ze moeten dezelfde uitkomst geven. **Wijzig je de opbouw in de een, pas de ander
dan in dezelfde commit aan.** Dat geldt voor `deel_regel`/`deelRegel`,
`kantoor_balk`/`kantoorBalk`, `kantoor_footer`/`kantoorFooter`,
`register_regels`/`registerRegels`, `teaser_html`/`teaserHtml`, `label`, `knop`,
`stijl`, `body`, en de kleurberekening `palet`. Bekend verschil: Python schrijft
een apostrof in een attribuut als `&#x27;`, JavaScript laat hem staan.

## Toegankelijkheid

De opmaak is ontworpen langs WCAG 2.2 A en AA: `lang="nl"`, één h1 en een h2 per
artikel, onderstreepte links, tekst van minstens 14 px, knoppen van 52 px hoog,
deeliconen van 32 px met een alt-tekst die de actie noemt, en opmaaktabellen met
`role="presentation"`. Sfeerfoto's houden een lege alt-tekst. Houd dit aan bij
wijzigingen. `nieuw-design.html` beschrijft de keuzes en de toets; het is geen
formele audit.

## Kleuren

Hoofdkleur en accentkleur komen per kantoor uit het formulier of uit het logo.
De hoofdkleur wordt automatisch verdonkerd tot minstens 4,5:1 contrast op wit en
is dan de kleur van koppen, links, knoppen en het contactblok. Het introblok is
het accent op 82% wit; onderwerplabels staan op de hoofdkleur op 90% wit. De
kopbalk met het woordmerk is altijd diepblauw met goud. De huisstijl zelf is
diepblauw `#003664`, donkerblauw `#002b4e` en goud `#ddb743`, verdeeld volgens
60-30-10. Zonder eigen kleuren is diepblauw de hoofdkleur.

De donkere modus (`prefers-color-scheme: dark`) heeft een eigen kleurenset;
links en knoppen worden daarvoor opgelicht tot voldoende contrast.

De oorspronkelijke linkkleuren `#2ba6cb` en `#3aaee0` halen maar 2,83:1 en 2,53:1
op wit en zijn daarom vervangen. Voer ze niet opnieuw in.

## Bouwen en controleren

```bash
python3 build.py edities/117_fun.json --mailchimp
python3 build.py --all --mailchimp
```

De build waarschuwt bij ontbrekende artikellinks, ontbrekend AFM- of KvK-nummer,
ontbrekende afmeldlink of disclaimer, en bij garantie- en superlatiefwoorden
("gegarandeerd", "goedkoopste", "beste rente", "risicoloos"). Dat is signalering,
geen goedkeuring — de redactionele AFM-toets blijft mensenwerk.

Na een wijziging in een pagina: controleer de JavaScript met
`node --check` op het uitgepakte script, en `python3 -c "import ast; ast.parse(open('build.py').read())"`.

## Werkwijze nieuwe editie

1. Word-bestand met de artikelen importeren via `bibliotheek.html`, of handmatig
   een JSON kopiëren van de vorige editie.
2. Editienummer, drieletterige code, intro en de vier artikelen invullen.
3. Foto's in `edities/<nr>_<code>/foto's/` als img1 t/m img4
   (hoofdartikel 248×165, teasers 176×117; lever ze op dubbele grootte aan).
4. `python3 build.py edities/<nr>_<code>.json --mailchimp`
5. `edities/overzicht.json` bijwerken zodat de editie op `edities.html` verschijnt.
6. Committen en pushen; GitHub Pages publiceert automatisch.

## Word-import

Artikelkoppen hebben in de aangeleverde documenten de alineastijl **Intense Quote**.
De eerste gewone alinea erna is de lead, vetgedrukte alinea's zijn tussenkoppen,
List Paragraph-alinea's zijn opsommingen. Die mapping zit in `bibliotheek.html`
via Mammoth styleMap.

## Open punten

- De intro's van de edities 102 tot en met 113 zijn gereconstrueerd, niet
  origineel; de foto's komen uit de eigen fotobank. De originelen staan op hypotheken-update.nl.
- `artikelen/archief.json` bevat alle 470 artikelen van hypotheken-update.nl
  (opgehaald via `?rest_route=/wp/v2/posts`), met categorie, lead en trefwoorden.
  De categorieën van de artikelen vóór editie 102 zijn automatisch toegekend.
- De edities 1 tot en met 101 zijn automatisch herbouwd uit dat archief: koppen,
  leads, links en datums zijn origineel, de intro is een standaardtekst. De
  foto's komen uit de eigen fotobank (`assets/fotobank/`, 424×282), op onderwerp
  gekozen aan de hand van de bestandsnaam. Ze hebben geen eigen fotomap.
- De editienummering is afgeleid door terug te tellen vanaf 114, 115 en 116. Het
  archief telt precies 101 groepen van vier artikelen vóór editie 102, wat de
  nummering ondersteunt. Controleer dit tegen de eigen administratie.
- De fotobank staat in Google Drive (map "Hypotheek-update.nl", 346 foto's);
  in `assets/fotobank/` staan alleen de 108 die nu gebruikt worden, in de
  edities 1 tot en met 113. Alleen 114 tot en met 117 hebben een eigen fotomap.
