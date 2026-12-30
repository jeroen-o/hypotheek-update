#!/usr/bin/env python3
"""
Bouwt een Hypotheken Update-editie uit een JSON-contentbestand.

    python3 build.py edities/117_fun.json      # webversie
    python3 build.py --all                     # alle edities
    python3 build.py edities/117_fun.json --mailchimp

Resultaat: dist/hypnwkr/<nr>_<code>/index.html (+ foto's).
Dezelfde opbouw als de browsertool op jeroen-o.github.io/hypotheek-update/.
Alleen de standaardbibliotheek, geen dependencies.
"""

import argparse
import html
import json
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
EDITIES_DIR = ROOT / "edities"
DIST_DIR = ROOT / "dist" / "hypnwkr"
BASIS = "https://hypotheken-update.nl/hypnwkr/"
PAGES = "https://jeroen-o.github.io/hypotheek-update/"

LETTER = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
INKT = "#1f2a3c"
ZACHT = "#4a5568"
LIJN = "#d5dbe3"
VLAK = "#f3f5f8"
MERK_BLAUW = "#003664"
MERK_GOUD = "#ddb743"
DONKER = {"bg": "#0f141b", "kaart": "#19202a", "inkt": "#e8ecf2", "zacht": "#b4bdcb",
          "tint": "#222a36", "lijn": "#333d4b", "knop_tekst": "#10151c"}


def stijl(pal) -> str:
    d = DONKER
    return "\n  ".join([
        f"body {{ margin:0; padding:0; background-color:{VLAK}; -webkit-text-size-adjust:100%; }}",
        "img { border:0; outline:none; text-decoration:none; }",
        "table { border-collapse:collapse; }",
        f"td, p, h1, h2 {{ font-family:{LETTER}; }}",
        f"p {{ margin:0 0 14px 0; font-size:16px; line-height:26px; color:{INKT}; }}",
        f"a {{ color:{pal['link']}; text-decoration:underline; }}",
        f"a:focus-visible {{ outline:3px solid {pal['link']}; outline-offset:3px; }}",
        ".kopbalk a:focus-visible, .cta a:focus-visible { outline-color:#ffffff; }",
        "@media only screen and (max-width:620px) {",
        "  .wrap { width:100% !important; }",
        "  .pad { padding-left:20px !important; padding-right:20px !important; }",
        "  .stack { display:block !important; width:100% !important; box-sizing:border-box; text-align:left !important; }",
        "  .foto { padding:24px 0 0 0 !important; }",
        "  .foto img, .hoofdfoto img { width:100% !important; max-width:100% !important; }",
        "  .tekst { padding:16px 0 24px 0 !important; }",
        "  .hoofdfoto { padding:0 0 18px 0 !important; }",
        "  .rechts { padding-top:10px !important; }",
        "  .rechts p { text-align:left !important; }",
        "  h1 { font-size:24px !important; line-height:31px !important; }",
        "}",
        "@media (prefers-color-scheme: dark) {",
        f"  body, .bg {{ background-color:{d['bg']} !important; }}",
        f"  .kaart {{ background-color:{d['kaart']} !important; }}",
        f"  p, td {{ color:{d['inkt']} !important; }}",
        f"  h1, h2 {{ color:{d['inkt']} !important; }}",
        f"  a {{ color:{pal['donker_link']} !important; }}",
        f"  a:focus-visible {{ outline-color:{pal['donker_link']}; }}",
        f"  .zacht, .voet p, .voet td {{ color:{d['zacht']} !important; }}",
        f"  .intro {{ background-color:{d['tint']} !important; }}",
        f"  .label span {{ background-color:{d['tint']} !important; color:{d['inkt']} !important; }}",
        f"  .lijn {{ border-color:{d['lijn']} !important; }}",
        f"  .knop {{ background-color:{pal['donker_knop']} !important; }}",
        f"  .knop a {{ color:{d['knop_tekst']} !important; }}",
        f"  .knop-rand {{ border-color:{pal['donker_link']} !important; }}",
        "  .kopbalk p, .cta p, .cta h2, .cta a { color:#ffffff !important; }",
        f"  .cta .knop-wit a {{ color:{pal['kop']} !important; }}",
        "  .logovlak { background-color:#ffffff; border-radius:6px; padding:6px 8px; }",
        "}",
    ])

TOEGESTAAN = ("strong", "em", "b", "i")

STANDAARD_KLEUREN = {"primair": "#003664", "accent": "#ddb743"}


def _rgb(hexkleur):
    h = str(hexkleur or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return None
    try:
        return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    except ValueError:
        return None


def _hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in rgb)


def _meng(a, b, deel):
    return [a[i] + (b[i] - a[i]) * deel for i in range(3)]


def _luminantie(rgb):
    def kanaal(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (kanaal(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a, b):
    la, lb = _luminantie(a), _luminantie(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _leesbaar_op_wit(rgb):
    wit, uit, stap = [255, 255, 255], list(rgb), 0
    while _contrast(uit, wit) < 4.5 and stap < 24:
        uit = _meng(uit, [0, 0, 0], 0.08)
        stap += 1
    return uit


def _leesbaar_op_donker(rgb, tegen, eis):
    uit, stap = list(rgb), 0
    while _contrast(uit, tegen) < eis and stap < 24:
        uit = _meng(uit, [255, 255, 255], 0.08)
        stap += 1
    return uit


def palet(data):
    k = data.get("kleuren") or {}
    primair = _rgb(k.get("primair")) or _rgb(STANDAARD_KLEUREN["primair"])
    accent = _rgb(k.get("accent")) or _rgb(STANDAARD_KLEUREN["accent"])
    wit = [255, 255, 255]
    leesbaar = _leesbaar_op_wit(primair)
    return {
        "kop": _hex(leesbaar),
        "link": _hex(leesbaar),
        "accent": _hex(accent),
        "accent_zacht": _hex(_meng(accent, wit, 0.82)),
        "label_vlak": _hex(_meng(primair, wit, 0.9)),
        "donker_link": _hex(_leesbaar_op_donker(primair, _rgb(DONKER["tint"]), 7.0)),
        "donker_knop": _hex(_leesbaar_op_donker(accent, _rgb(DONKER["knop_tekst"]), 4.5)),
    }



def esc(value) -> str:
    out = html.escape(str(value if value is not None else ""), quote=False)
    for tag in TOEGESTAAN:
        out = out.replace(f"&lt;{tag}&gt;", f"<{tag}>").replace(f"&lt;/{tag}&gt;", f"</{tag}>")
    return out.replace("&lt;br /&gt;", "<br />").replace("&lt;br&gt;", "<br />")


def attr(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def abs_url(src, data) -> str:
    src = str(src or "")
    if not src or src.startswith(("http://", "https://", "//", "data:", "cid:")):
        return src
    if src.startswith("../"):
        return BASIS + src[3:]
    return f"{BASIS}{data.get('editie', '000')}_{data.get('code', 'xxx')}/{src}"


def img(src, breedte, label="") -> str:
    stijl_ = f"width:{breedte}px; max-width:100%; height:auto; display:block; border-radius:8px;"
    return f'<img src="{attr(src)}" width="{breedte}" alt="{attr(label)}" style="{stijl_}" />'


ICOON = "https://jeroen-o.github.io/hypotheek-update/assets/deel/"


def deel_knop(sleutel, href, naam) -> str:
    return (f'<td style="padding:0 8px 0 0;">'
            f'<a href="{href}" title="{attr(naam)}">'
            f'<img src="{ICOON}{sleutel}@2x.png" width="32" height="32" alt="{attr(naam)}" '
            'style="width:32px; height:32px; display:block; border:0; border-radius:4px;" /></a></td>')


def deel_regel(artikel, data, pal) -> str:
    aan = data.get("delen") or {}
    k = data.get("kantoor") or {}
    url = str(artikel.get("link", ""))
    kop = str(artikel.get("kop", ""))
    u, kenc = quote(url, safe=""), quote(kop, safe="")
    kplus = quote(f"{kop} {url}", safe="")

    cellen = ""
    if aan.get("whatsapp"):
        cellen += deel_knop("whatsapp", f"https://wa.me/?text={kplus}", "Deel via WhatsApp")
    if aan.get("linkedin"):
        cellen += deel_knop("linkedin", f"https://www.linkedin.com/sharing/share-offsite/?url={u}", "Deel via LinkedIn")
    if aan.get("facebook"):
        cellen += deel_knop("facebook", f"https://www.facebook.com/sharer/sharer.php?u={u}", "Deel via Facebook")
    if aan.get("instagram"):
        cellen += deel_knop("instagram", attr(k.get("instagram") or "https://www.instagram.com/"), "Bekijk ons op Instagram")
    if aan.get("email"):
        cellen += deel_knop("email", f"mailto:?subject={kenc}&amp;body={u}", "Deel via e-mail")

    if not cellen:
        return ""

    return (f'<p class="zacht" style="margin:18px 0 6px 0; font-size:14px; line-height:20px; color:{ZACHT};">Deel dit artikel</p>'
            '<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
            + cellen + "</tr></table>")


def label(tekst, pal) -> str:
    if not str(tekst or "").strip():
        return ""
    return ('<p class="label" style="margin:0 0 10px 0;"><span style="display:inline-block; '
            f'background-color:{pal["label_vlak"]}; color:{INKT}; font-size:13px; line-height:20px; font-weight:600; '
            f'padding:3px 10px; border-radius:20px;">{esc(tekst)}</span></p>')


def knop(href, tekst, naam, soort, pal) -> str:
    """soort: 'vol' (gevuld), 'rand' (omlijnd) of 'wit' (wit op het contactblok)."""
    aria = f' aria-label="{attr(naam)}"' if naam else ""
    if soort == "rand":
        vak = f'class="knop-rand" style="border:2px solid {pal["kop"]}; border-radius:8px;"'
        kleur, dikte, pad = pal["kop"], "600", "11px 20px"
    elif soort == "wit":
        vak = 'class="knop-wit" bgcolor="#ffffff" style="background-color:#ffffff; border-radius:8px;"'
        kleur, dikte, pad = pal["kop"], "700", "13px 24px"
    else:
        vak = f'class="knop" bgcolor="{pal["kop"]}" style="background-color:{pal["kop"]}; border-radius:8px;"'
        kleur, dikte, pad = "#ffffff", "700", "13px 24px"
    return ('<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="border-collapse:separate;"><tr>'
            f'<td {vak}><a href="{href}"{aria} style="display:inline-block; padding:{pad}; font-family:{LETTER}; '
            f'font-size:16px; line-height:26px; font-weight:{dikte}; color:{kleur}; text-decoration:none;">{esc(tekst)}</a></td>'
            '</tr></table>')


def tel_link(nummer) -> str:
    cijfers = "".join(c for c in str(nummer or "") if c.isdigit() or c == "+")
    return f"tel:{cijfers}"


def kantoor_balk(data, mc, pal) -> str:
    k = data.get("kantoor") or {}
    if not k.get("naam") and not k.get("logo"):
        return ""
    if k.get("logo"):
        links = (f'<span class="logovlak" style="display:inline-block;"><img src="{attr(k["logo"])}" alt="{attr(k.get("naam", ""))}" '
                 'style="max-width:180px; height:auto; display:block;" /></span>')
    else:
        links = (f'<p style="margin:0; font-size:18px; line-height:24px; color:{pal["kop"]};">'
                 f'<strong>{esc(k["naam"])}</strong></p>')
    regels = []
    if k.get("telefoon"):
        regels.append(f'<a href="{tel_link(k["telefoon"])}">{esc(k["telefoon"])}</a>')
    if k.get("email"):
        regels.append(f'<a href="mailto:{attr(k["email"])}">{esc(k["email"])}</a>')
    rechts = "<br />".join(regels)
    bewerk = ' mc:edit="kantoor"' if mc else ""
    return f"""    <tr><td class="pad lijn"{bewerk} style="padding:18px 32px; border-bottom:1px solid {LIJN};">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td class="stack" valign="middle">{links}</td>
          <td class="stack rechts" valign="middle" align="right">
            <p style="margin:0; font-size:15px; line-height:24px; text-align:right;">{rechts}</p>
          </td>
        </tr>
      </table>
    </td></tr>
"""


def register_regels(data) -> str:
    k = data.get("kantoor") or {}
    regels = ["Ingeschreven in het register Financieel Dienstverlener (AFM)" +
              (f" onder nummer {esc(k['afm'])}" if k.get("afm") else "")]
    if k.get("kvk"):
        regels.append(f"KvK-nummer {esc(k['kvk'])}")
    regels.append("Aangesloten bij KiFiD" + (f" onder nummer {esc(k['kifid'])}" if k.get("kifid") else ""))
    return "<br />".join(regels)


def kantoor_footer(data, pal) -> str:
    k = data.get("kantoor") or {}
    regels = []
    if k.get("naam"):
        regels.append(f"<strong>{esc(k['naam'])}</strong>")
    if k.get("adres"):
        regels.append(esc(k["adres"]))
    plaats = f"{k.get('postcode', '')} {k.get('plaats', '')}".strip()
    if plaats:
        regels.append(esc(plaats))
    if k.get("telefoon"):
        regels.append(f'<a href="{tel_link(k["telefoon"])}">{esc(k["telefoon"])}</a>')
    if k.get("email"):
        regels.append(f'<a href="mailto:{attr(k["email"])}">{esc(k["email"])}</a>')
    if k.get("website"):
        kort = str(k["website"]).replace("https://", "").replace("http://", "")
        regels.append(f'<a href="{attr(k["website"])}">{esc(kort)}</a>')
    if not regels:
        return ""
    return (f'<p style="font-size:14px; line-height:26px; color:{ZACHT}; margin:0;">'
            f'{"<br />".join(regels)}</p>')


def teaser_html(t, data, mc, nr, pal) -> str:
    bron = abs_url(t.get("afbeelding"), data) if mc else t.get("afbeelding")
    bewerk = f' mc:edit="teaser{nr}"' if mc else ""
    return f"""    <tr><td class="pad"{bewerk} style="padding:0 32px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" class="lijn" style="border-top:1px solid {LIJN};">
        <tr>
          <td class="stack foto" valign="top" width="176" style="width:176px; padding:28px 24px 28px 0;">
            {img(bron, 176)}
          </td>
          <td class="stack tekst" valign="top" style="padding:28px 0;">
            {label(t.get('categorie'), pal)}
            <h2 style="margin:0 0 8px 0; font-size:20px; line-height:27px; font-weight:700; color:{pal['kop']};">{esc(t.get('kop'))}</h2>
            <p style="margin:0 0 16px 0;">{esc(t.get('tekst'))}</p>
            {knop(attr(t.get('link')), 'Lees verder', 'Lees verder: ' + str(t.get('kop') or ''), 'rand', pal)}
            {deel_regel(t, data, pal)}
          </td>
        </tr>
      </table>
    </td></tr>"""


def body(data, mc) -> str:
    pal = palet(data)
    k = data.get("kantoor") or {}
    cta = data.get("cta") or {}
    intro = "\n".join(f"      <p>{esc(a)}</p>" for a in data["intro"]["alineas"])
    hoofd = data["hoofdartikel"]
    hoofd_img = abs_url(hoofd.get("afbeelding"), data) if mc else hoofd.get("afbeelding")
    hoofd_label = "Uitgelicht" + (f" · {hoofd['categorie']}" if str(hoofd.get("categorie") or "").strip() else "")
    teasers = "\n".join(teaser_html(t, data, mc, i + 1, pal) for i, t in enumerate(data["teasers"]))
    afmeld = "*|UNSUB|*" if mc else attr(data.get("afmeld_link"))
    editie = f"Editie {esc(data.get('editie'))}" if data.get("editie") else ""
    cta_zin = (str(cta.get("linktekst") or "") + str(cta.get("na") or "")).strip()
    cta_zin = f'\n      <p style="margin:0 0 18px 0; color:#ffffff;">{esc(cta_zin)}</p>' if cta_zin else ""
    bel = (f'\n      <p style="margin:16px 0 0 0; font-size:15px; color:#ffffff;">Of bel '
           f'<a href="{tel_link(k["telefoon"])}" style="color:#ffffff;">{esc(k["telefoon"])}</a></p>') if k.get("telefoon") else ""

    def bewerk(naam):
        return f' mc:edit="{naam}"' if mc else ""

    return f"""<table role="presentation" class="bg" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{VLAK};">
<tr><td align="center" style="padding:24px 12px 40px 12px;">

  <table role="presentation" class="wrap kaart" width="640" cellpadding="0" cellspacing="0" border="0" style="width:640px; max-width:640px; background-color:#ffffff;">

    <tr><td class="pad kopbalk" bgcolor="{MERK_BLAUW}" style="background-color:{MERK_BLAUW}; padding:22px 32px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td class="stack" valign="middle"><p style="margin:0; font-size:24px; line-height:30px; font-weight:700; color:#ffffff;">Hypotheken<span style="color:{MERK_GOUD};">.Update</span></p></td>
          <td class="stack rechts" valign="middle" align="right"><p style="margin:0; font-size:14px; line-height:20px; color:#ffffff; text-align:right;">{editie}</p></td>
        </tr>
      </table>
    </td></tr>

{kantoor_balk(data, mc, pal)}
    <tr><td class="pad intro"{bewerk('intro')} bgcolor="{pal['accent_zacht']}" style="background-color:{pal['accent_zacht']}; padding:32px 32px 22px 32px;">
      <h1 style="margin:0 0 14px 0; font-size:28px; line-height:35px; font-weight:700; color:{pal['kop']};">{esc(data['intro']['kop'])}</h1>
{intro}
    </td></tr>

    <tr><td class="pad"{bewerk('hoofdartikel')} style="padding:32px 32px 30px 32px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td class="stack hoofdfoto" valign="top" width="248" style="width:248px; padding:0 28px 0 0;">
            {img(hoofd_img, 248)}
          </td>
          <td class="stack" valign="top">
            {label(hoofd_label, pal)}
            <h2 style="margin:0 0 10px 0; font-size:24px; line-height:31px; font-weight:700; color:{pal['kop']};">{esc(hoofd.get('kop'))}</h2>
            <p style="margin:0 0 18px 0;">{esc(hoofd.get('tekst'))}</p>
            {knop(attr(hoofd.get('link')), 'Lees het hele artikel', 'Lees het hele artikel: ' + str(hoofd.get('kop') or ''), 'vol', pal)}
            {deel_regel(hoofd, data, pal)}
          </td>
        </tr>
      </table>
    </td></tr>

{teasers}

    <tr><td class="pad cta"{bewerk('afsluiting')} bgcolor="{pal['kop']}" style="background-color:{pal['kop']}; padding:30px 32px;">
      <h2 style="margin:0 0 8px 0; font-size:22px; line-height:29px; font-weight:700; color:#ffffff;">{esc(cta.get('voor'))}</h2>{cta_zin}
      {knop('mailto:' + attr(k.get('email')), 'Neem contact met ons op', '', 'wit', pal)}{bel}
    </td></tr>

    <tr><td class="pad voet"{bewerk('footer')} style="padding:26px 32px 28px 32px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td class="stack" valign="top" width="50%" style="width:50%; padding:0 16px 14px 0;">
            {kantoor_footer(data, pal)}
          </td>
          <td class="stack" valign="top" width="50%" style="width:50%; padding:0 0 14px 0;">
            <p style="font-size:14px; line-height:22px; color:{ZACHT}; margin:0;">{register_regels(data)}</p>
          </td>
        </tr>
      </table>
      <p style="font-size:14px; line-height:22px; color:{ZACHT}; margin:6px 0 0 0;"><strong>Disclaimer</strong><br />{esc(data.get('disclaimer'))}</p>
    </td></tr>

  </table>

  <table role="presentation" class="wrap" width="640" cellpadding="0" cellspacing="0" border="0" style="width:640px; max-width:640px;">
    <tr><td align="center" style="padding:20px 20px 0 20px;">
      <p class="zacht" style="margin:0; font-size:14px; line-height:22px; color:{ZACHT}; text-align:center;"><a href="{afmeld}" style="display:inline-block; padding:6px 0;">Afmelden voor deze nieuwsbrief</a></p>
    </td></tr>
  </table>

</td></tr>
</table>"""


def volledige_html(data, mc=False) -> str:
    titel = "*|MC:SUBJECT|*" if mc else esc(data.get("titel", ""))
    html_open = ('<html lang="nl" xmlns="http://www.w3.org/1999/xhtml" xmlns:mc="http://www.mailchimp.com/ns/mc.xsd">'
                 if mc else '<html lang="nl" xmlns="http://www.w3.org/1999/xhtml">')
    og = ""
    if not mc:
        omschrijving = (data["intro"]["alineas"][0][:200] if data["intro"]["alineas"] else "")
        og = f"""<link rel="icon" href="{PAGES}favicon.ico" sizes="any" />
<link rel="icon" href="{PAGES}assets/favicon.svg" type="image/svg+xml" />
<link rel="apple-touch-icon" href="{PAGES}assets/apple-touch-icon.png" />
<meta property="og:type" content="article" />
<meta property="og:site_name" content="Hypotheken Update" />
<meta property="og:title" content="{attr(data.get('intro', {}).get('kop', ''))}" />
<meta property="og:description" content="{attr(omschrijving)}" />
<meta property="og:image" content="{abs_url(data.get('header_src'), data)}" />
<meta name="twitter:card" content="summary_large_image" />
"""
    return f"""<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN" "http://www.w3.org/TR/xhtml1/DTD/xhtml1-transitional.dtd">
{html_open}
<head>
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<meta name="color-scheme" content="light dark" />
<meta name="supported-color-schemes" content="light dark" />
<title>{titel}</title>
{og}<style type="text/css">
  {stijl(palet(data))}
</style>
</head>
<body style="margin:0; padding:0; background-color:{VLAK};">

{body(data, mc)}

</body>
</html>
"""


GARANTIEWOORDEN = ("gegarandeerd", "garantie op", "altijd voordeliger", "zeker weten", "risicoloos",
                   "gratis advies", "100%", "beste rente", "goedkoopste", "zonder risico")


def controleer(data, pad: Path):
    waarschuwingen = []
    for sleutel in ("editie", "code", "intro", "hoofdartikel", "teasers"):
        if sleutel not in data:
            raise SystemExit(f"FOUT in {pad.name}: verplicht veld '{sleutel}' ontbreekt.")

    if len(data["teasers"]) != 3:
        waarschuwingen.append(f"{len(data['teasers'])} teasers in plaats van de gebruikelijke 3.")

    for item in [data["hoofdartikel"], *data["teasers"]]:
        link = str(item.get("link", ""))
        if not link.strip() or link.rstrip("0").endswith("?p="):
            waarschuwingen.append(f"Artikel '{item.get('kop', '?')}' heeft nog geen echte link.")

    k = data.get("kantoor") or {}
    if not k.get("naam"):
        waarschuwingen.append("Geen kantoornaam ingevuld; de nieuwsbrief oogt dan niet als die van het kantoor.")
    if not k.get("afm") or not k.get("kvk"):
        waarschuwingen.append("AFM- of KvK-nummer ontbreekt; beide horen in de voettekst te staan.")
    if k.get("logo") and not str(k["logo"]).startswith(("http://", "https://")):
        waarschuwingen.append("Kantoorlogo is geen volledige URL; die laadt niet in e-mail.")
    if not str(data.get("afmeld_link", "")).strip():
        waarschuwingen.append("Geen afmeldlink; die is verplicht bij commerciële e-mail.")

    tekst = json.dumps(data, ensure_ascii=False).lower()
    gevonden = [w for w in GARANTIEWOORDEN if w in tekst]
    if gevonden:
        waarschuwingen.append("AFM-signalering: " + ", ".join(gevonden))
    return waarschuwingen


def build(pad: Path, mailchimp=False, verbose=True) -> Path:
    data = json.loads(pad.read_text(encoding="utf-8"))
    waarschuwingen = controleer(data, pad)
    slug = f"{data['editie']}_{data['code']}"

    doel = DIST_DIR / slug
    doel.mkdir(parents=True, exist_ok=True)
    naam = "mailchimp.html" if mailchimp else "index.html"
    (doel / naam).write_text(volledige_html(data, mailchimp), encoding="utf-8")

    bron_fotos = pad.parent / slug / "foto's"
    if bron_fotos.is_dir():
        shutil.copytree(bron_fotos, doel / "foto's", dirs_exist_ok=True)

    if verbose:
        print(f"[ok] {slug} -> {doel / naam}")
        for w in waarschuwingen:
            print(f"     ! {w}")
    return doel / naam


def main():
    ap = argparse.ArgumentParser(description="Bouw een Hypotheken Update-editie.")
    ap.add_argument("bestand", nargs="?", help="pad naar het JSON-contentbestand")
    ap.add_argument("--all", action="store_true", help="bouw alle edities in edities/")
    ap.add_argument("--mailchimp", action="store_true", help="bouw ook de Mailchimp-template")
    args = ap.parse_args()

    bestanden = sorted(p for p in EDITIES_DIR.glob("*.json") if p.name != "overzicht.json") if args.all else ([Path(args.bestand)] if args.bestand else [])
    if not bestanden:
        ap.print_help()
        sys.exit(1)

    for b in bestanden:
        build(b)
        if args.mailchimp:
            build(b, mailchimp=True, verbose=False)


if __name__ == "__main__":
    main()
