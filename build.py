#!/usr/bin/env python3
"""
Bouwt een Hypotheken Update-editie (index.html) uit een JSON-contentbestand.

Gebruik:
    python3 build.py edities/116_nty.json          # bouwt dist/hypnwkr/116_nty/index.html
    python3 build.py --all                         # bouwt alle edities in edities/
    python3 build.py edities/116_nty.json --open   # toont het pad na bouwen

Geen externe dependencies: alleen de Python-standaardbibliotheek.
"""

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TPL_DIR = ROOT / "templates"
EDITIES_DIR = ROOT / "edities"
DIST_DIR = ROOT / "dist" / "hypnwkr"

DEFAULTS = {
    "header_src": "https://hypotheken-update.nl/hypnwkr/header-hypotheken-nieuwsbrief.jpg",
    "afmeld_link": "#",
    "disclaimer": (
        "Wij hebben de Hypotheken Update met veel zorg samengesteld. Wij houden ons echter "
        "niet aansprakelijk voor schade die is ontstaan als gevolg van onjuistheid of "
        "onvolledigheid van de verstrekte informatie en sluiten iedere aansprakelijkheid "
        "daarvoor uit."
    ),
    "cta": {
        "voor": "Meer weten over uw persoonlijke situatie?",
        "linktekst": "Neem dan contact met ons op",
        "mail": "",
        "na": ", zodat wij u van een advies op maat kunnen voorzien.",
    },
}


def esc(value: str) -> str:
    """HTML-escape, maar laat bewust toegestane inline-tags staan."""
    out = html.escape(str(value), quote=False)
    for tag in ("strong", "em", "b", "i", "br /", "br"):
        out = out.replace(f"&lt;{tag}&gt;", f"<{tag}>")
        out = out.replace(f"&lt;/{tag}&gt;", f"</{tag}>")
    return out


def fill(template: str, mapping: dict) -> str:
    def repl(match):
        key = match.group(1)
        if key not in mapping:
            raise KeyError(f"Onbekende placeholder in template: {{{{{key}}}}}")
        return str(mapping[key])

    return re.sub(r"\{\{([A-Z_]+)\}\}", repl, template)


def alineas_html(alineas) -> str:
    if isinstance(alineas, str):
        alineas = [a.strip() for a in alineas.split("\n\n") if a.strip()]
    return "\n          ".join(f"<p>{esc(a)}</p>" for a in alineas)


def build_teasers(teasers, teaser_tpl: str) -> str:
    blocks = []
    for t in teasers:
        blocks.append(
            fill(
                teaser_tpl,
                {
                    "IMG": esc(t["afbeelding"]),
                    "KOP": esc(t["kop"]),
                    "TEKST": esc(t["tekst"]),
                    "LINK": esc(t["link"]),
                },
            )
        )
    return "\n".join(blocks)


def validate(data: dict, path: Path) -> list:
    """Geeft een lijst met waarschuwingen terug; harde fouten raisen."""
    warn = []
    for key in ("editie", "code", "intro", "hoofdartikel", "teasers"):
        if key not in data:
            raise SystemExit(f"FOUT in {path.name}: verplicht veld '{key}' ontbreekt.")

    if len(data["teasers"]) != 3:
        warn.append(f"{len(data['teasers'])} teasers in plaats van de gebruikelijke 3.")

    for item in [data["hoofdartikel"], *data["teasers"]]:
        if not str(item.get("link", "")).strip():
            warn.append(f"Artikel '{item.get('kop', '?')}' heeft geen link.")

    # Compliance-signalering: absolute toezeggingen in klantcommunicatie.
    garantiewoorden = (
        "gegarandeerd", "garantie op", "altijd voordeliger", "zeker weten",
        "risicoloos", "gratis advies", "100%", "beste rente", "goedkoopste",
    )
    tekstbron = json.dumps(data, ensure_ascii=False).lower()
    gevonden = [w for w in garantiewoorden if w in tekstbron]
    if gevonden:
        warn.append(
            "AFM/compliance: mogelijke garantie- of superlatiefwoorden aangetroffen: "
            + ", ".join(gevonden)
        )
    return warn


def build(path: Path, verbose: bool = True) -> Path:
    data = json.loads(path.read_text(encoding="utf-8"))
    warnings = validate(data, path)

    editie = str(data["editie"])
    code = str(data["code"])
    slug = f"{editie}_{code}"

    cta = {**DEFAULTS["cta"], **data.get("cta", {})}

    editie_tpl = (TPL_DIR / "editie.html").read_text(encoding="utf-8")
    teaser_tpl = (TPL_DIR / "teaser.html").read_text(encoding="utf-8")

    hoofd = data["hoofdartikel"]

    pagina = fill(
        editie_tpl,
        {
            "TITEL": esc(data.get("titel", f"Hypotheek update {editie}")),
            "HEADER_SRC": esc(data.get("header_src", DEFAULTS["header_src"])),
            "INTRO_KOP": esc(data["intro"]["kop"]),
            "INTRO_ALINEAS": alineas_html(data["intro"]["alineas"]),
            "HOOFD_KOP": esc(hoofd["kop"]),
            "HOOFD_TEKST": esc(hoofd["tekst"]),
            "HOOFD_LINK": esc(hoofd["link"]),
            "HOOFD_IMG": esc(hoofd["afbeelding"]),
            "TEASERS": build_teasers(data["teasers"], teaser_tpl),
            "CTA_VOOR": esc(cta["voor"]),
            "CTA_MAIL": esc(cta["mail"]),
            "CTA_LINKTEKST": esc(cta["linktekst"]),
            "CTA_NA": esc(cta["na"]),
            "DISCLAIMER": esc(data.get("disclaimer", DEFAULTS["disclaimer"])),
            "AFMELD_LINK": esc(data.get("afmeld_link", DEFAULTS["afmeld_link"])),
        },
    )

    doel = DIST_DIR / slug
    doel.mkdir(parents=True, exist_ok=True)
    (doel / "index.html").write_text(pagina, encoding="utf-8")

    # Foto's meekopiëren als ze naast het JSON-bestand staan.
    bron_fotos = path.parent / slug / "foto's"
    if bron_fotos.is_dir():
        shutil.copytree(bron_fotos, doel / "foto's", dirs_exist_ok=True)

    if verbose:
        print(f"[ok] {slug} -> {doel / 'index.html'}")
        for w in warnings:
            print(f"     ! {w}")
    return doel / "index.html"


def main():
    ap = argparse.ArgumentParser(description="Bouw een Hypotheken Update-editie.")
    ap.add_argument("bestand", nargs="?", help="pad naar het JSON-contentbestand")
    ap.add_argument("--all", action="store_true", help="bouw alle edities in edities/")
    args = ap.parse_args()

    if args.all:
        bestanden = sorted(EDITIES_DIR.glob("*.json"))
        if not bestanden:
            sys.exit("Geen JSON-bestanden gevonden in edities/.")
        for b in bestanden:
            build(b)
    elif args.bestand:
        build(Path(args.bestand))
    else:
        ap.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
