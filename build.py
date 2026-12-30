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

STIJL = """body { margin:0; padding:0; -webkit-text-size-adjust:100%; }
  img { border:0; outline:none; text-decoration:none; display:block; }
  table { border-collapse:collapse !important; }
  a { text-decoration:none; }
  h1 { margin:0 0 14px 0; font-family:Helvetica,Arial,sans-serif; font-size:28px; line-height:36px; font-weight:normal; color:#2c384e; text-transform:uppercase; }
  h2 { margin:0 0 12px 0; font-family:Helvetica,Arial,sans-serif; font-size:22px; line-height:29px; font-weight:normal; color:#2c384e; text-transform:uppercase; }
  p { margin:0 0 14px 0; font-family:Arial,Helvetica,sans-serif; font-size:14px; line-height:21px; color:#333333; }
  @media only screen and (max-width:700px) {
    .container { width:100% !important; }
    .stack { display:block !important; width:100% !important; max-width:100% !important; }
    .stack img { width:100% !important; height:auto !important; }
    .pad { padding-left:18px !important; padding-right:18px !important; }
    h1 { font-size:23px !important; line-height:30px !important; }
    h2 { font-size:19px !important; line-height:25px !important; }
  }"""

TOEGESTAAN = ("strong", "em", "b", "i")

STANDAARD_KLEUREN = {"primair": "#2c384e", "accent": "#ddb743"}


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


def palet(data):
    k = data.get("kleuren") or {}
    primair = _rgb(k.get("primair")) or _rgb(STANDAARD_KLEUREN["primair"])
    accent = _rgb(k.get("accent")) or _rgb(STANDAARD_KLEUREN["accent"])
    wit = [255, 255, 255]
    return {
        "kop": _hex(primair),
        "link": _hex(_leesbaar_op_wit(primair)),
        "accent": _hex(accent),
        "accent_zacht": _hex(_meng(accent, wit, 0.82)),
        "lijn": _hex(accent),
        "knop_tekst": "#ffffff" if _contrast(accent, wit) >= 3.2 else "#2c384e",
        "kantoor_naam": _hex(primair),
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
    maat = "100%" if breedte == 700 else f"{breedte}px"
    stijl = f"width:{maat}; max-width:{breedte}px; height:auto; display:block;"
    return f'<img src="{attr(src)}" width="{breedte}" alt="{attr(label)}" style="{stijl}" />'


ICOON = "https://jeroen-o.github.io/hypotheek-update/assets/deel/"

# Zet op True zodra assets/deel/ de officiële kanaaliconen bevat (48x48 png).
GEBRUIK_ICONEN = True

KANALEN = {
    "whatsapp": {"naam": "WhatsApp", "vul": "", "tekst": "#2c384e", "rand": "#d4d9e1"},
    "linkedin": {"naam": "LinkedIn", "vul": "", "tekst": "#2c384e", "rand": "#d4d9e1"},
    "facebook": {"naam": "Facebook", "vul": "", "tekst": "#2c384e", "rand": "#d4d9e1"},
    "email": {"naam": "E-mail", "vul": "", "tekst": "#2c384e", "rand": "#d4d9e1"},
}


def deel_knop(sleutel, href) -> str:
    kan = KANALEN[sleutel]
    vul = kan["vul"] or "#ffffff"
    icoon = (f'<img src="{ICOON}{sleutel}@2x.png" width="16" height="16" alt="" '
             'style="width:16px; height:16px; display:inline-block; border:0; '
             'vertical-align:-3px; margin-right:7px;" />') if GEBRUIK_ICONEN else ""
    return (f'<td style="padding:0 8px 0 0;">'
            '<table cellpadding="0" cellspacing="0" border="0"><tr>'
            f'<td align="center" bgcolor="{vul}" style="background-color:{vul}; '
            f'border:1px solid {kan["rand"]}; border-radius:17px; padding:7px 15px;">'
            f'<a href="{href}" style="font-family:Arial,Helvetica,sans-serif; font-size:12.5px; '
            f'font-weight:bold; color:{kan["tekst"]}; display:inline-block; line-height:1.3; '
            f'white-space:nowrap;">{icoon}{esc(kan["naam"])}</a></td></tr></table></td>')


def deel_regel(artikel, data, pal) -> str:
    aan = data.get("delen") or {}
    if not any(aan.get(k) for k in ("whatsapp", "linkedin", "facebook", "email")):
        return ""
    url = str(artikel.get("link", ""))
    kop = str(artikel.get("kop", ""))
    u, k = quote(url, safe=""), quote(kop, safe="")
    kplus = quote(f"{kop} {url}", safe="")

    cellen = ""
    if aan.get("whatsapp"):
        cellen += deel_knop("whatsapp", f"https://wa.me/?text={kplus}")
    if aan.get("linkedin"):
        cellen += deel_knop("linkedin", f"https://www.linkedin.com/sharing/share-offsite/?url={u}")
    if aan.get("facebook"):
        cellen += deel_knop("facebook", f"https://www.facebook.com/sharer/sharer.php?u={u}")
    if aan.get("email"):
        cellen += deel_knop("email", f"mailto:?subject={k}&amp;body={u}")

    return ('<table cellpadding="0" cellspacing="0" border="0" style="margin-top:14px;"><tr>'
            '<td style="padding:0 10px 0 0; font-family:Arial,Helvetica,sans-serif; font-size:12.5px; '
            'font-weight:bold; color:#2c384e; white-space:nowrap;">Deel dit artikel</td>'
            + cellen + "</tr></table>")


def kantoor_balk(data, mc, pal) -> str:
    k = data.get("kantoor") or {}
    if not k.get("naam") and not k.get("logo"):
        return ""
    if k.get("logo"):
        links = (f'<img src="{attr(k["logo"])}" alt="{attr(k.get("naam", ""))}" '
                 'style="max-width:180px; height:auto; display:block;" />')
    else:
        links = ('<p style="margin:0; font-family:Arial,Helvetica,sans-serif; font-size:18px; '
                 f'line-height:24px; color:#003664;"><strong>{esc(k["naam"])}</strong></p>')
    rechts = "<br />".join(esc(x) for x in (k.get("telefoon"), k.get("email")) if x)
    bewerk = ' mc:edit="kantoor"' if mc else ""
    return f"""    <tr><td class="pad"{bewerk} style="padding:18px 30px 14px 30px; border-bottom:1px solid #e6e8ec;">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td class="stack" valign="middle">{links}</td>
          <td class="stack" valign="middle" align="right">
            <p style="margin:0; font-family:Arial,Helvetica,sans-serif; font-size:12px; line-height:18px; color:#5b6677; text-align:right;">{rechts}</p>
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
    return "<br /><br />".join(regels)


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
        regels.append(esc(k["telefoon"]))
    if k.get("email"):
        regels.append(f'<a href="mailto:{attr(k["email"])}" style="color:{pal["link"]};">{esc(k["email"])}</a>')
    if k.get("website"):
        kort = str(k["website"]).replace("https://", "").replace("http://", "")
        regels.append(f'<a href="{attr(k["website"])}" style="color:{pal["link"]};">{esc(kort)}</a>')
    if not regels:
        return ""
    return ('<p style="font-family:Arial,Helvetica,sans-serif; font-size:11px; line-height:17px; '
            f'color:#5b6677; margin:0 0 12px 0;">{"<br />".join(regels)}</p>')


def teaser_html(t, data, mc, nr, pal) -> str:
    bron = abs_url(t.get("afbeelding"), data) if mc else t.get("afbeelding")
    bewerk = f' mc:edit="teaser{nr}"' if mc else ""
    return f"""    <tr><td class="pad"{bewerk} style="padding:20px 30px 0 30px;">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td class="stack" valign="top" width="212" style="width:212px; padding:0 20px 0 0;">
            {img(bron, 212)}
          </td>
          <td class="stack" valign="top">
            <p style="margin:0 0 10px 0; font-family:Arial,Helvetica,sans-serif; font-size:20px; line-height:26px; color:#333333;"><strong>{esc(t.get('kop'))}</strong></p>
            <p style="margin:0 0 8px 0;">{esc(t.get('tekst'))}</p>
            <table cellpadding="0" cellspacing="0" border="0" style="margin:2px 0 0 0;">
              <tr><td align="center" style="border:1px solid {pal['kop']}; border-radius:3px; padding:8px 18px;">
                <a href="{attr(t.get('link'))}" style="font-family:Arial,Helvetica,sans-serif; font-size:13.5px; font-weight:bold; color:{pal['kop']}; display:inline-block; line-height:1.3; white-space:nowrap;">Lees verder</a>
              </td></tr>
            </table>
            {deel_regel(t, data, pal)}
          </td>
        </tr>
      </table>
    </td></tr>"""


def body(data, mc) -> str:
    pal = palet(data)
    k = data.get("kantoor") or {}
    cta = data.get("cta") or {}
    intro = "\n".join(f"          <p>{esc(a)}</p>" for a in data["intro"]["alineas"])
    header = abs_url(data.get("header_src"), data) if mc else data.get("header_src")
    hoofd = data["hoofdartikel"]
    hoofd_img = abs_url(hoofd.get("afbeelding"), data) if mc else hoofd.get("afbeelding")
    teasers = "\n".join(teaser_html(t, data, mc, i + 1, pal) for i, t in enumerate(data["teasers"]))
    afmeld = "*|UNSUB|*" if mc else attr(data.get("afmeld_link"))

    def bewerk(naam):
        return f' mc:edit="{naam}"' if mc else ""

    return f"""<table class="body" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#f9f9f9;">
<tr><td align="center" style="padding:0;">

  <table class="container" width="700" cellpadding="0" cellspacing="0" border="0" style="width:700px; max-width:700px; background-color:#ffffff;">

    <tr><td align="center" style="padding:0; line-height:0;">
      {img(header, 700, "Hypotheken Update")}
    </td></tr>

{kantoor_balk(data, mc, pal)}
    <tr><td style="padding:0;">
      <table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{pal['accent_zacht']};">
        <tr><td class="pad"{bewerk('intro')} style="padding:28px 30px 16px 30px;">
          <h1 style="color:{pal['kop']};">{esc(data['intro']['kop'])}</h1>
{intro}
        </td></tr>
      </table>
    </td></tr>

    <tr><td class="pad"{bewerk('hoofdartikel')} style="padding:30px 30px 10px 30px;">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td class="stack" valign="top" width="370" style="width:370px; padding:0 20px 0 0;">
            <h2 style="color:{pal['kop']};">{esc(hoofd.get('kop'))}</h2>
            <p>{esc(hoofd.get('tekst'))}</p>
            <table cellpadding="0" cellspacing="0" border="0" style="margin-top:14px;">
              <tr><td align="center" bgcolor="{pal['accent']}" style="background-color:{pal['accent']}; padding:11px 26px;">
                <a href="{attr(hoofd.get('link'))}" style="font-family:Helvetica,Arial,sans-serif; font-size:16px; color:{pal['knop_tekst']}; display:inline-block;">Lees verder</a>
              </td></tr>
            </table>
            {deel_regel(hoofd, data, pal)}
          </td>
          <td class="stack" valign="top" width="200" style="width:200px;">
            {img(hoofd_img, 200)}
          </td>
        </tr>
      </table>
    </td></tr>

{teasers}

    <tr><td class="pad"{bewerk('afsluiting')} style="padding:24px 30px 6px 30px; border-top:1px solid {pal['lijn']};">
      <p style="margin:0;">{esc(cta.get('voor'))} <a href="mailto:{attr(k.get('email'))}" style="color:{pal['link']};">{esc(cta.get('linktekst'))}</a>{esc(cta.get('na'))}</p>
    </td></tr>

    <tr><td class="pad"{bewerk('footer')} style="padding:26px 30px 24px 30px;">
      <table width="100%" cellpadding="0" cellspacing="0" border="0">
        <tr>
          <td class="stack" valign="top" width="55%" style="width:55%;">
            {kantoor_footer(data, pal)}
            <p style="font-family:Arial,Helvetica,sans-serif; font-size:11px; line-height:16px; color:#8d8d8d; margin:0;">
              <span style="text-decoration:underline;">Disclaimer</span><br />
              {esc(data.get('disclaimer'))}
            </p>
          </td>
          <td class="stack" valign="top" width="45%" align="right" style="width:45%;">
            <p style="font-family:Arial,Helvetica,sans-serif; font-size:11px; line-height:16px; color:#8d8d8d; margin:0; text-align:right;">
              {register_regels(data)}
            </p>
          </td>
        </tr>
      </table>
    </td></tr>

  </table>

  <table class="container" width="700" cellpadding="0" cellspacing="0" border="0" style="width:700px; max-width:700px;">
    <tr><td align="center" style="padding:18px 20px 30px 20px;">
      <p style="margin:0; font-family:Arial,Helvetica,sans-serif; font-size:12px; color:#00588c; text-align:center;">
        <a href="{afmeld}" style="color:{pal['link']};">Afmelden voor de nieuwskrant</a>
      </p>
    </td></tr>
  </table>

</td></tr>
</table>"""


def volledige_html(data, mc=False) -> str:
    titel = "*|MC:SUBJECT|*" if mc else esc(data.get("titel", ""))
    html_open = ('<html xmlns="http://www.w3.org/1999/xhtml" xmlns:mc="http://www.mailchimp.com/ns/mc.xsd">'
                 if mc else '<html xmlns="http://www.w3.org/1999/xhtml">')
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
<title>{titel}</title>
{og}<style type="text/css">
  {STIJL}
</style>
</head>
<body style="margin:0; padding:0; background-color:#f9f9f9;">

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

    bestanden = sorted(EDITIES_DIR.glob("*.json")) if args.all else ([Path(args.bestand)] if args.bestand else [])
    if not bestanden:
        ap.print_help()
        sys.exit(1)

    for b in bestanden:
        build(b)
        if args.mailchimp:
            build(b, mailchimp=True, verbose=False)


if __name__ == "__main__":
    main()
