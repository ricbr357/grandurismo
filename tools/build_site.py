"""Bygger grandurismo.se (statisk HTML) från designytans Main.dc.html.

Användning: python3 -I build_site.py <Main.dc.html> <utmapp>
Bilder: assets/grandurismo-logo.png och assets/hero.jpg ska redan finnas i utmappen.
"""
import re, sys, html, json

src, outdir = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()

ACCENT = '#B89B6A'
# Kod från Instagram-widgettjänsten (t.ex. Behold/LightWidget). Tom = Instagram-rutnätet döljs på sajten.
INSTAGRAM_EMBED = ''
BLOBS = {
    'a2720c582d157105ebc7a5ad744e2a87': '/assets/grandurismo-logo.png',
    'd010940ae81b29e90eb2ecf7d6f43906': '/assets/hero.jpg',
    'd7738b9cbe434cbae9a2eb05a98ef513': '/assets/hero.jpg',
    '9929fd23c26933e3c227b7e7b2453f29': '/assets/hero.jpg',
}

# --- delar ur designfilen ---
helmet = re.search(r'<helmet>(.*?)</helmet>', s, re.S).group(1)
body = re.search(r'</helmet>(.*?)</x-dc>', s, re.S).group(1)
script = re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>', s, re.S).group(1)

# --- bilarna (listan i designens skript) ---
cars = []
for m in re.finditer(r'\{\s*no:\s*(\d+),(.*?)\}', script, re.S):
    car = {'no': m.group(1)}
    for k, v in re.findall(r"(\w+):\s*'([^']*)'", m.group(2)):
        car[k] = v
    cars.append(car)

SETTINGS = {'reviews_enabled': True, 'gallery_enabled': False}
import os
_setf = os.path.join(outdir, 'data', 'settings.json')
if os.path.exists(_setf):
    SETTINGS.update(json.load(open(_setf, encoding='utf-8')))

# Bilarna och Grandurismo Review styrs av data/review_src.json (hämtad från Grandurismo Collection).
# PDF:erna skapas av tools/render_reviews.py i review/ (svenska) och review/en/ (engelska).
import os
_srcfile = os.path.join(outdir, 'data', 'review_src.json')
if os.path.exists(_srcfile):
    def _miles(m):
        return (f'{int(m):,}'.replace(',', ' ') + ' mil') if str(m).isdigit() else ''
    def _clean(t):
        # tar bort färg-/klädselkod på slutet, med eller utan parentes: (L0475), PU6SW, 366U, (264A)
        t = re.sub(r'\s*\([A-Z0-9]{3,6}\)\s*$', '', t or '')
        return re.sub(r'\s+\b(?=[A-Z0-9]*\d)[A-Z0-9]{3,6}\s*$', '', t).strip()
    def _price(c):
        if str(c.get('listPrice', '')).isdigit():
            amt = f"{int(c['listPrice']):,}".replace(',', ' ')
            return amt + (' €' if c.get('listCur') == 'EUR' else ' kr')
        return 'Pris på förfrågan'
    import shutil
    def _gallery(c):
        refs = ([c['cover']] if c.get('cover') else []) + [p for p in c.get('photos', []) if p.get('cat') != 'dmg']
        out, d = [], os.path.join(outdir, 'assets', 'cars', c['id'])
        for n, r in enumerate(refs, 1):
            hit = [f for f in os.listdir(os.path.join(outdir, 'data', 'blobs')) if f.split('.')[0] == r.get('id')]
            if not hit:
                continue
            os.makedirs(d, exist_ok=True)
            ext = hit[0].rsplit('.', 1)[-1]
            shutil.copy(os.path.join(outdir, 'data', 'blobs', hit[0]), os.path.join(d, f'{n:02d}.{ext}'))
            out.append({'src': f'/assets/cars/{c["id"]}/{n:02d}.{ext}', 'alt': (r.get('cap') or c['model'])})
        return out
    STATUS = {'plan': 'Inkommande', 'stock': 'I lager', 'work': 'Under förädling', 'sale': 'Till salu'}
    _all = json.load(open(_srcfile, encoding='utf-8'))['cars']
    if SETTINGS.get('site_cars'):
        # Handplockat urval och ordning (data/settings.json -> site_cars)
        _byid = {c['id']: c for c in _all}
        _src = [_byid[i] for i in SETTINGS['site_cars'] if i in _byid]
    else:
        _src = [c for c in _all if not c.get('private') and c.get('status') != 'sold']
    cars = []
    for i, c in enumerate(_src, 1):
        pdf = os.path.join(outdir, 'review', c['id'] + '.pdf')
        cars.append({'no': str(i), 'model': c['model'], 'year': c['year'], 'miles': _miles(c['miles']),
                     'color': _clean(c['color']) or '–', 'interior': _clean(c['interior']) or '–', 'price': _price(c),
                     'status': 'Inkommande',
                     'review': ('/review/' + c['id'] + '.pdf') if (os.path.exists(pdf) and SETTINGS['reviews_enabled']) else '#',
                     'images': _gallery(c) if SETTINGS['gallery_enabled'] else []})

def expand_cars(m):
    tpl = m.group(1)
    out = []
    for car in cars:
        t = tpl
        for k, v in car.items():
            if isinstance(v, str): t = re.sub(r"\{\{\s*car\." + k + r"\s*\}\}", html.escape(v), t)
        # Grandurismo Review: dölj länken tills en riktig rapport finns
        imgs = car.get('images') or []
        if imgs:
            slides = ''.join(f'<img src="{html.escape(i["src"])}" alt="{html.escape(i["alt"])}" loading="lazy" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:{1 if k == 0 else 0};transition:opacity .4s" data-slide>' for k, i in enumerate(imgs))
            nav = ('' if len(imgs) < 2 else
                   '<button type="button" data-prev aria-label="Föregående bild" style="position:absolute;left:12px;top:50%;transform:translateY(-50%);width:44px;height:44px;border:1px solid rgba(232,226,214,.35);background:rgba(6,6,6,.55);color:#fff;cursor:pointer">&#8249;</button>'
                   '<button type="button" data-next aria-label="Nästa bild" style="position:absolute;right:12px;top:50%;transform:translateY(-50%);width:44px;height:44px;border:1px solid rgba(232,226,214,.35);background:rgba(6,6,6,.55);color:#fff;cursor:pointer">&#8250;</button>'
                   f'<p data-count style="position:absolute;right:16px;bottom:12px;margin:0;font-size:11px;letter-spacing:2px;color:#fff;background:rgba(6,6,6,.55);padding:2px 8px">1 / {len(imgs)}</p>')
            t = re.sub(r'<div data-car-media=""[^>]*>.*?</div>',
                       f'<div data-gallery role="region" aria-roledescription="bildgalleri" aria-label="Bilder på {html.escape(car["model"])}" tabindex="0" style="position: relative; height: 400px; background: #0F0F10; overflow: hidden">{slides}{nav}</div>',
                       t, count=1, flags=re.S)
        if car.get('review', '#') in ('', '#'):
            t = re.sub(r'<a href="[^"]*" target="_blank" rel="noopener"[^>]*>Öppna Grandurismo Review.*?</a>', '<span></span>', t, flags=re.S)
        out.append(t)
    return ''.join(out)

body = re.sub(r'<sc-for list="\{\{ cars \}\}"[^>]*>(.*?)</sc-for>', expand_cars, body, flags=re.S)

# --- mallvärden ---
body = re.sub(r'\{\{\s*accent\s*\}\}', ACCENT, body)
body = re.sub(r'\{\{\s*barTransform\s*\}\}', 'translateY(-100%)', body)
for blob, path in BLOBS.items():
    body = body.replace('/_blob/' + blob, path)
assert '{{' not in body, re.findall(r'\{\{[^}]*\}\}', body)[:5]
assert '/_blob/' not in body, 'okänd bild kvar: ' + str(re.findall(r'/_blob/\w+', body))

# --- Instagram: byt designens tomma rutor mot widgeten, eller dölj ---
m_ig = re.search(r'<div id="instagram-feed".*?<div style="display: grid;.*?</div>\n</div>', body, re.S)
if m_ig:
    if INSTAGRAM_EMBED:
        grid = re.search(r'<div style="display: grid;.*?</div>(?=\n</div>$)', m_ig.group(0), re.S).group(0)
        body = body.replace(m_ig.group(0), m_ig.group(0).replace(grid, INSTAGRAM_EMBED))
    else:
        body = body.replace(m_ig.group(0), '')

# --- platshållare döljs tills de har innehåll ---
body = re.sub(r'<p style="position: absolute; left: 24px; bottom: 20px;[^"]*">Foto · \[[^\]]*\]</p>', '', body)
body = body.replace('Från [PRIS] kr', 'Pris på förfrågan')
body = body.replace('[Gatuadress], Tranås', 'Tranås')
assert '[' not in re.sub(r'<[^>]+>', '', body), 'platshållare kvar: ' + str(re.findall(r'\[[^\]]{1,40}\]', re.sub(r'<[^>]+>', '', body)))
# språkväljaren: SV = startsidan, EN = /en/ (den engelska sidan byggs längst ner)
body = re.sub(r'<a href="#top" lang="sv"', '<a href="/" lang="sv" hreflang="sv"', body)
body = re.sub(r'<a href="#top" lang="en"', '<a href="/en/" lang="en" hreflang="en"', body)
# fasta menyn: egen klass så att skriptet kan styra den
body = body.replace('<header aria-label="Fast meny" style="', '<header id="fastmeny" aria-label="Fast meny" style="', 1)

# --- formulär: Netlify Forms ---
def slug(t):
    t = t.lower()
    for a, b in (('å', 'a'), ('ä', 'a'), ('ö', 'o')):
        t = t.replace(a, b)
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')

def fix_form(m):
    f = m.group(0)
    label = re.search(r'aria-label="([^"]+)"', f).group(1)
    name = slug(label)
    multipart = ' enctype="multipart/form-data"' if 'type="file"' in f else ''
    f = f.replace('<form aria-label="%s"' % label,
                  '<form name="%s" method="POST" action="/tack.html" data-netlify="true" netlify-honeypot="bot-field"%s aria-label="%s"' % (name, multipart, label), 1)
    # namn på fälten från etiketterna
    def name_field(mm):
        lab = re.sub(r'<[^>]+>', '', mm.group(1)).strip()
        field = mm.group(2)
        fname = 'email' if slug(lab) == 'e-post' else slug(lab)  # 'email' gör att svar i Netlify-mejlet går direkt till avsändaren
        field = re.sub(r'^<(input|select|textarea)', r'<\1 name="%s"' % fname, field)
        if slug(lab) in ('namn', 'e-post', 'e-post-eller-telefon', 'telefon', 'reg-nr'):
            field = field.replace(' style=', ' required style=', 1)
        if 'type="file"' in field:
            field = field.replace('name="bilder"', 'name="bilder[]"')
        return mm.group(0).replace(mm.group(2), field)
    f = re.sub(r'<label[^>]*>([^<]+)(<(?:input|select|textarea)[^>]*>)', name_field, f)
    f = f.replace('<button type="button"', '<button type="submit"')
    hidden = '\n<input type="hidden" name="form-name" value="%s"><p hidden><label>Lämna tomt <input name="bot-field"></label></p>' % name
    f = re.sub(r'(<form[^>]*>)', r'\1' + hidden, f, count=1)
    return f

body = re.sub(r'<form aria-label=.*?</form>', fix_form, body, flags=re.S)

# --- SEO: sektionsrubrikerna (små guldetiketter) blir riktiga h2 utan att utseendet ändras ---
body = re.sub(r'<p (style="margin: 0 0 (?:28|48)px; font-size: 13px; font-weight: 500; letter-spacing: 5px; text-transform: uppercase; color: [^"]*")>([^<]+)</p>',
              r'<h2 data-label \1>\2</h2>', body)
body = re.sub(r'<h2 (style="[^"]*font-size: 13px[^"]*")>', r'<h2 data-label \1>', body)

# --- SEO: strukturerad data (schema.org) ---
SITE = 'https://grandurismo.com'
def _num(s):
    d = re.sub(r'\D', '', s or '')
    return int(d) if d else None
_offers = []
for c in cars:
    item = {'@type': 'Car', 'name': c['model'], 'brand': {'@type': 'Brand', 'name': c['model'].split()[0]},
            'vehicleModelDate': c['year'], 'url': SITE + '/#kollektion'}
    km = _num(c['miles'])
    if km: item['mileageFromOdometer'] = {'@type': 'QuantitativeValue', 'value': km * 10, 'unitCode': 'KMT'}
    if c['color'] not in ('', '–'): item['color'] = c['color']
    if c['interior'] not in ('', '–'): item['vehicleInteriorColor'] = c['interior']
    m = re.fullmatch(r'([\d ]+) (kr|€)', c['price'] or '')
    if m:
        item['offers'] = {'@type': 'Offer', 'price': _num(m.group(1)), 'priceCurrency': 'SEK' if m.group(2) == 'kr' else 'EUR',
                          'availability': 'https://schema.org/InStock', 'itemCondition': 'https://schema.org/UsedCondition'}
    _offers.append(item)
LD = {
  '@context': 'https://schema.org',
  '@graph': [
    {'@type': 'AutoDealer', '@id': SITE + '/#foretag', 'name': 'Grandurismo', 'legalName': 'Grandurismo AB', 'url': SITE + '/',
     'logo': SITE + '/assets/grandurismo-logo.png', 'image': SITE + '/assets/hero.jpg',
     'description': 'Grandurismo köper, förädlar och säljer klassiska BMW fram till årsmodell 2010 samt erbjuder rekond, keramiskt lackskydd, PPF, läderrenovering, lackmätning och service.',
     'telephone': '+46762225787', 'areaServed': {'@type': 'Country', 'name': 'Sverige'},
     'address': {'@type': 'PostalAddress', 'addressLocality': 'Tranås', 'addressRegion': 'Jönköpings län', 'addressCountry': 'SE'},
     'sameAs': ['https://www.instagram.com/grandurismos/', 'https://www.facebook.com/grandurismo'],
     'knowsAbout': ['BMW M5 E39', 'BMW E38', 'BMW E46', 'BMW M-modeller', 'Mercedes-Benz R129', 'Porsche 911'],
     'makesOffer': [{'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': n}} for n in
                    ['Kostnadsfri värdering av bil', 'Inköp och inbyte av klassisk bil', 'Rekond', 'Keramiskt lackskydd', 'PPF lackskyddsfilm', 'Läderrenovering', 'Lackmätning', 'Service', 'Felkodsavläsning']]},
    {'@type': 'WebSite', '@id': SITE + '/#webbplats', 'url': SITE + '/', 'name': 'Grandurismo', 'inLanguage': ['sv', 'en'], 'publisher': {'@id': SITE + '/#foretag'}},
    {'@type': 'ItemList', 'name': 'Grandurismo Collection – bilar till salu', 'itemListElement':
     [{'@type': 'ListItem', 'position': i + 1, 'item': it} for i, it in enumerate(_offers)]},
  ]}
LD_JSON = json.dumps(LD, ensure_ascii=False).replace('</', '<\\/')

# --- head-delar ---
fonts = '\n'.join(re.findall(r'<link[^>]*>', helmet))
style = re.search(r'<style>(.*?)</style>', helmet, re.S).group(1).strip()

page = f'''<!doctype html>
<html lang="sv">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Klassiska BMW till salu, inköp och värdering | Grandurismo</title>
<meta name="description" content="Grandurismo köper, förädlar och säljer klassiska BMW och M-bilar fram till årsmodell 2010. Varje bil levereras med ett komplett besiktningsprotokoll. Sälj din bil – kostnadsfri värdering.">
<link rel="canonical" href="https://grandurismo.com/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Grandurismo">
<meta property="og:locale" content="sv_SE">
<meta property="og:url" content="https://grandurismo.com/">
<meta property="og:title" content="Grandurismo – klassiska BMW och tjänster för bilentusiaster">
<meta property="og:description" content="Utvalda klassiska bilar och tjänster för bilentusiaster. Kostnadsfri värdering av din bil.">
<meta property="og:image" content="https://grandurismo.com/assets/hero.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#060606">
<script type="application/ld+json">{LD_JSON}</script>
<link rel="icon" href="/assets/grandurismo-logo.png">
{fonts}
<style>
{style}
html{{scroll-behavior:smooth}}
*{{box-sizing:border-box}}
img{{max-width:100%}}
input:focus,select:focus,textarea:focus{{outline:none;border-bottom-color:{ACCENT} !important}}
a:focus-visible,button:focus-visible{{outline:1px solid {ACCENT};outline-offset:4px}}
@media (max-width: 760px){{
  html,body{{overflow-x:hidden}}
  section p,section dd,section h3,section h4{{width:auto !important;height:auto !important;max-width:100% !important}}
  h1{{font-size:38px !important;letter-spacing:-0.5px !important}}
  h2:not([data-label]){{font-size:38px !important}}
  section:not(#top){{padding-top:72px !important;padding-bottom:72px !important}}
  section,footer>div,header>div,section>div{{padding-left:20px !important;padding-right:20px !important}}
  #top{{height:auto !important;display:flex;flex-direction:column;background:#060606 !important;overflow:hidden}}
  #top>header{{order:1}}
  #top>div:last-child{{order:2;padding-top:16px !important}}
  #top h1{{font-size:clamp(17px,5.6vw,26px) !important;line-height:1.25 !important;letter-spacing:-0.2px !important;white-space:nowrap}}
  #top>img{{order:3;position:relative !important;inset:auto !important;width:130% !important;max-width:none;height:auto !important;margin:0 0 0 -15%;object-fit:initial !important}}
  #top>div[style*="linear-gradient"]{{display:none}}
  #top header{{padding:20px !important}}
  #top nav,#fastmeny nav{{gap:12px 16px !important;font-size:10px !important;letter-spacing:1.8px !important}}
  /* fasta menyn i mobilen: logga + SV/EN på första raden, länkarna på andra */
  #fastmeny>div{{padding:10px 16px !important;gap:6px 14px !important;flex-wrap:wrap !important;justify-content:flex-start !important}}
  #fastmeny nav{{display:contents !important;font-size:9.5px !important;letter-spacing:1.4px !important;white-space:nowrap}}
  #fastmeny img{{height:17px !important}}
  #fastmeny>div>a{{order:1}}
  #fastmeny nav>[role=group]{{order:2;flex:1 0 calc(100% - 160px);justify-content:flex-end;border-left:0 !important;padding-left:0 !important}}
  #fastmeny nav>a{{order:3;font-weight:500;text-transform:uppercase;font-size:9.5px}}
  /* knapparna under rubriken i toppen visas inte i mobilen */
  #top>div:last-child>div{{display:none !important}}
  form{{padding:24px 20px !important}}
  ol>li{{padding-left:0 !important;padding-right:0 !important;border-left:0 !important;border-bottom:1px solid rgba(232,226,214,0.12)}}
  dl div{{flex-wrap:wrap;gap:4px 24px !important}}
  dt{{flex-basis:100% !important}}
}}
</style>
</head>
<body>
{body.strip()}
<script>
(function(){{
  var bar=document.getElementById('fastmeny'); if(!bar) return;
  var last=window.scrollY||0, hidden=false;
  function upd(){{
    // Visas så fort ordinarie meny i toppen har scrollats bort, både nedåt och uppåt
    var top=document.querySelector('#top>header'), lim=top?top.offsetTop+top.offsetHeight:200;
    bar.style.transform=((window.scrollY||0)>lim)?'translateY(0)':'translateY(-100%)';
  }}
  window.addEventListener('scroll',upd,{{passive:true}}); window.addEventListener('resize',upd); upd();
}})();
document.querySelectorAll('[data-gallery]').forEach(function(g){{
  var s=g.querySelectorAll('[data-slide]'), c=g.querySelector('[data-count]'), i=0, x0=null;
  function go(n){{ if(s.length<2) return; s[i].style.opacity=0; i=(n+s.length)%s.length; s[i].style.opacity=1; if(c) c.textContent=(i+1)+' / '+s.length; }}
  var p=g.querySelector('[data-prev]'), n=g.querySelector('[data-next]');
  if(p) p.addEventListener('click',function(){{go(i-1)}}); if(n) n.addEventListener('click',function(){{go(i+1)}});
  g.addEventListener('keydown',function(e){{ if(e.key==='ArrowLeft') go(i-1); if(e.key==='ArrowRight') go(i+1); }});
  g.addEventListener('touchstart',function(e){{x0=e.touches[0].clientX}},{{passive:true}});
  g.addEventListener('touchend',function(e){{ if(x0===null) return; var d=e.changedTouches[0].clientX-x0; if(Math.abs(d)>40) go(i+(d<0?1:-1)); x0=null; }});
}});
</script>
</body>
</html>
'''
open(outdir + '/index.html', 'w', encoding='utf-8').write(page)
open(outdir + '/_redirects', 'w', encoding='utf-8').write('' if SETTINGS['reviews_enabled'] else '/review/*  /  404!\n')

thanks = f'''<!doctype html>
<html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tack – Grandurismo</title>
{fonts}
<style>body{{margin:0;background:#060606;color:#E8E2D6;font-family:Manrope,system-ui,sans-serif;font-weight:300;line-height:1.8;min-height:100vh;display:flex;align-items:center;justify-content:center;text-align:center;padding:24px}}a{{color:#E8E2D6}}</style>
</head><body><main>
<img src="/assets/grandurismo-logo.png" alt="Grandurismo" style="width:240px;max-width:80%">
<h1 style="font-family:'Cormorant Garamond',serif;font-weight:300;font-size:44px;color:#fff;margin:48px 0 12px">Tack för ditt meddelande</h1>
<p style="color:#C2BDB3;margin:0">Vi återkommer så snart vi kan.</p>
<p style="margin-top:40px;font-size:10px;font-weight:500;letter-spacing:4px;text-transform:uppercase"><a href="/" style="text-decoration:none;padding-bottom:6px;border-bottom:1px solid {ACCENT}">Tillbaka till startsidan</a></p>
</main></body></html>
'''
open(outdir + '/tack.html', 'w', encoding='utf-8').write(thanks)
json.dump(cars, open(outdir + '/assets/cars.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

# ---------------- engelska versionen: /en/ ----------------
EN = json.load(open(os.path.join(outdir, 'data', 'site_en.json'), encoding='utf-8'))
_T = {' '.join(k.split()): v for k, v in EN['text'].items()}
_missing = []
def _tr(t):
    k = ' '.join(html.unescape(t).split())
    if not k:
        return None
    if k in _T:
        return html.escape(_T[k], quote=False)
    m = re.fullmatch(r'(\d[\d ]*) mil', k)
    if m:  # svensk mil -> km
        return f"{int(m.group(1).replace(' ', '')) * 10:,}".replace(',', ' ') + ' km'
    m = re.fullmatch(r'(\d[\d ]*) kr', k)
    if m:
        return 'SEK ' + m.group(1)
    if re.search(r'[åäöÅÄÖ]', k) or re.search(r'\b(och|för|vi|din|av|med|på|till)\b', k):
        _missing.append(k)
    return None

def to_en(pg):
    parts = re.split(r'(<script.*?</script>|<style.*?</style>|<[^>]+>)', pg, flags=re.S)
    out = []
    for part in parts:
        if part.startswith('<'):
            if not (part.startswith('<script') or part.startswith('<style')):
                def attr(mm):
                    t = _tr(mm.group(2))
                    return f'{mm.group(1)}="{html.escape(html.unescape(t), quote=True) if t else mm.group(2)}"'
                part = re.sub(r'\b(alt|aria-label|placeholder|title)="([^"]*)"', attr, part)
            out.append(part)
        else:
            t = _tr(part)
            if t is None:
                out.append(part)
            else:
                lead = part[:len(part) - len(part.lstrip())]
                trail = part[len(part.rstrip()):]
                out.append(lead + t + trail)
    pg = ''.join(out)
    pg = pg.replace('<html lang="sv">', '<html lang="en">', 1)
    pg = re.sub(r'<title>.*?</title>', '<title>%s</title>' % html.escape(EN['head']['title']), pg, count=1)
    pg = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + html.escape(EN['head']['description']), pg, count=1)
    pg = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + html.escape(EN['head']['og:description']), pg, count=1)
    pg = pg.replace('<link rel="canonical" href="https://grandurismo.com/">', '<link rel="canonical" href="https://grandurismo.com/en/">')
    pg = pg.replace('<meta property="og:url" content="https://grandurismo.com/">', '<meta property="og:url" content="https://grandurismo.com/en/">')
    pg = pg.replace('<meta property="og:locale" content="sv_SE">', '<meta property="og:locale" content="en_GB">')
    pg = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + html.escape(EN['head']['og:title']), pg, count=1)
    # språkväljaren: EN markerad
    pg = re.sub(r'(<a href="/" lang="sv" hreflang="sv") aria-current="true" style="([^"]*?)color: #FFFFFF;([^"]*?)border-bottom: 1px solid #B89B6A"',
                r'\1 style="\2color: #C2BDB3;\3border-bottom: 1px solid transparent"', pg)
    pg = re.sub(r'(<a href="/en/" lang="en" hreflang="en") style="([^"]*?)color: #C2BDB3;([^"]*?)border-bottom: 1px solid transparent"',
                r'\1 aria-current="true" style="\2color: #FFFFFF;\3border-bottom: 1px solid #B89B6A"', pg)
    pg = pg.replace('action="/tack.html"', 'action="/en/tack.html"')
    pg = re.sub(r'href="/review/([^/"]+\.pdf)"', r'href="/review/en/\1"', pg)
    return pg

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_pages.py'), encoding='utf-8').read())
page = main_links(page)
alt_links = '<link rel="alternate" hreflang="sv" href="https://grandurismo.com/">\n<link rel="alternate" hreflang="en" href="https://grandurismo.com/en/">\n<link rel="alternate" hreflang="x-default" href="https://grandurismo.com/">\n'
page = page.replace('<link rel="icon"', alt_links + '<link rel="icon"', 1)
open(outdir + '/index.html', 'w', encoding='utf-8').write(page)
page_en = to_en(page)
os.makedirs(outdir + '/en', exist_ok=True)
open(outdir + '/en/index.html', 'w', encoding='utf-8').write(page_en)
thanks_en = (thanks.replace('<html lang="sv">', '<html lang="en">').replace('Tack – Grandurismo', 'Thank you – Grandurismo')
             .replace('Tack för ditt meddelande', 'Thank you for your message').replace('Vi återkommer så snart vi kan.', 'We will get back to you as soon as we can.')
             .replace('href="/"', 'href="/en/"').replace('Tillbaka till startsidan', 'Back to the home page'))
open(outdir + '/en/tack.html', 'w', encoding='utf-8').write(thanks_en)
if _missing:
    print('VARNING – saknar engelsk text för:', *sorted(set(_missing)), sep='\n  ')
_sub = build_subpages(page)
import datetime as _dt
_today = _dt.date.today().isoformat()
open(outdir + '/robots.txt', 'w').write('User-agent: *\nAllow: /\nDisallow: /tack.html\nDisallow: /en/tack.html\n\nSitemap: https://grandurismo.com/sitemap.xml\n')
_alts = ('<xhtml:link rel="alternate" hreflang="sv" href="https://grandurismo.com/"/>'
         '<xhtml:link rel="alternate" hreflang="en" href="https://grandurismo.com/en/"/>')
open(outdir + '/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    + ''.join(f'<url><loc>{u}</loc><lastmod>{_today}</lastmod>{_alts}</url>\n' for u in ['https://grandurismo.com/', 'https://grandurismo.com/en/'])
    + ''.join(f'<url><loc>https://grandurismo.com{u}</loc><lastmod>{_today}</lastmod></url>\n' for u in _sub)
    + '</urlset>\n')
print('ok', len(page), 'bilar:', len(cars), '| engelska:', len(page_en))
