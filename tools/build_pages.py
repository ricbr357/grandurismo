# Undersidor för sökordsoptimering: säljsidor per modell (/salj/...), samlingssida (/salj-din-bil/)
# och en sida per bil till salu (/bilar/...). Körs från build_site.py i två steg:
#   main_links(page)  – lägger in interna länkar på startsidan (före engelska versionen byggs)
#   build_subpages()  – skriver alla undersidor + sitemap
import shutil, unicodedata

SALJ = json.load(open(os.path.join(outdir, 'data', 'salj_sidor.json'), encoding='utf-8'))
MODELLER = [m for m in SALJ['modeller'] if m.get('aktiv', True)]
GOLD = ACCENT

def _slug(t):
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')

for i, c in enumerate(cars):
    c['slug'] = _slug(c['model'] + ' ' + c['year'])
    c['src'] = _src[i]

def _cars_for(m):
    out = []
    for c in cars:
        name = c['model'].upper()
        if any(k.upper() in name for k in m['match']):
            out.append(c)
    return out

E = html.escape
LABEL = f'margin: 0 0 28px; font-size: 13px; font-weight: 500; letter-spacing: 5px; text-transform: uppercase; color: {GOLD}'
SMALL = 'font-size: 10px; font-weight: 500; letter-spacing: 3.5px; text-transform: uppercase'
LINK = f'text-decoration: none; color: #E8E2D6; padding-bottom: 6px; border-bottom: 1px solid {GOLD}'
H1 = "margin: 0; font-family: 'Cormorant Garamond', serif; font-weight: 300; font-size: 56px; line-height: 1.08; letter-spacing: -0.8px; color: #FFFFFF"
LEAD = 'margin: 28px 0 0; max-width: 720px; color: #DDD8CF; font-size: 19px; line-height: 1.6'
BODY = 'margin: 20px 0 0; max-width: 720px; color: #C2BDB3; font-size: 16px; line-height: 1.7'
RULE = 'rgba(232,226,214,0.12)'

# ---------- steg 1: länkar på startsidan ----------
def main_links(pg):
    # "Läs mer" på varje bil (ersätter den tomma platsen bredvid Intresseanmälan)
    it = iter(cars)
    def _more(mm):
        try:
            c = next(it)
        except StopIteration:
            return mm.group(0)
        return f'<a href="/bilar/{c["slug"]}/" style="text-decoration: none; padding-bottom: 8px; border-bottom: 1px solid {GOLD}">Läs mer</a>'
    pg = re.sub(r'<span></span>(?=\s*<a href="#kontakt"[^>]*>Intresseanmälan</a>)', _more, pg)
    # bilens namn länkar också till bilsidan
    it2 = iter(cars)
    def _h3(mm):
        try:
            c = next(it2)
        except StopIteration:
            return mm.group(0)
        return f'{mm.group(1)}<a href="/bilar/{c["slug"]}/" style="text-decoration: none; color: inherit">{mm.group(2)}</a></h3>'
    pg = re.sub(r'(<h3 style="margin: 4px 0 0; font-family: \'Cormorant Garamond\'[^"]*">)([^<]+)</h3>', _h3, pg)
    # värdering per modell, under listan över bilar vi söker
    links = ' · '.join(f'<a href="/salj/{m["slug"]}/" style="color: #E8E2D6; text-decoration: none; border-bottom: 1px solid rgba(232,226,214,0.35)">{E(m["namn"].replace("BMW ", ""))}</a>' for m in MODELLER)
    block = (f'<p style="margin: 32px 0 0; color: #C2BDB3; font-size: 14px; line-height: 2">'
             f'<span style="{SMALL}; color: {GOLD}; margin-right: 12px">Värdering</span>{links}</p>\n')
    pg = re.sub(r'(</dl>\s*</div>\s*)(<form name="salj-din-bil")', lambda mm: mm.group(1).replace('</div>', block + '</div>', 1) + mm.group(2), pg, count=1)
    # spårning: vilken sida förfrågan kom från / vilken bil
    pg = pg.replace('<input type="hidden" name="form-name" value="salj-din-bil">',
                    '<input type="hidden" name="form-name" value="salj-din-bil"><input type="hidden" name="sida" value="/">')
    pg = pg.replace('<input type="hidden" name="form-name" value="kontakta-oss">',
                    '<input type="hidden" name="form-name" value="kontakta-oss"><input type="hidden" name="bil" value="">')
    # länkrad i sidfoten
    foot = ' · '.join([f'<a href="/salj-din-bil/" style="color: #A29D94; text-decoration: none">Sälj din bil</a>'] +
                      [f'<a href="/salj/{m["slug"]}/" style="color: #A29D94; text-decoration: none">Sälja {E(m["namn"])}</a>' for m in MODELLER])
    pg = re.sub(r'(<span[^>]*>© \d{4} Grandurismo)', lambda mm: f'<nav aria-label="Sälj din bil" style="margin: 0 0 20px; font-size: 12px; line-height: 2.1; color: #6E6A63">{foot}</nav>' + mm.group(1), pg, count=1)
    return pg

# ---------- steg 2: undersidor ----------
def _shell(base, path, title, desc, ld, main_html, extra_css=''):
    pg = base
    i = pg.index('<section id="top"'); j = pg.index('<footer id="kontakt"')
    hdr = re.search(r'<section id="top".*?(<header style="position: relative;.*?</header>)', pg, re.S).group(1)
    hdr = hdr.replace('<header style="position: relative;', '<header id="sidhuvud" style="position: relative; border-bottom: 1px solid rgba(232,226,214,0.08);', 1)
    pg = pg[:i] + hdr + '\n<main>\n' + main_html + '\n</main>\n\n' + pg[j:]
    # ankarlänkar pekar till startsidan, utom kontakt som finns på sidan
    pg = re.sub(r'href="#(?!kontakt")([a-z]+)"', r'href="/#\1"', pg)
    pg = pg.replace('href="/#top"', 'href="/"')
    # head
    pg = re.sub(r'<title>.*?</title>', f'<title>{E(title)}</title>', pg, count=1)
    pg = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + E(desc), pg, count=1)
    pg = pg.replace('<link rel="canonical" href="https://grandurismo.com/">', f'<link rel="canonical" href="{SITE}{path}">')
    pg = pg.replace('<meta property="og:url" content="https://grandurismo.com/">', f'<meta property="og:url" content="{SITE}{path}">')
    pg = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + E(title), pg, count=1)
    pg = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + E(desc), pg, count=1)
    pg = re.sub(r'<script type="application/ld\+json">.*?</script>',
                lambda m: '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>', pg, count=1, flags=re.S)
    pg = re.sub(r'<link rel="alternate" hreflang="[^"]+" href="[^"]+">\n', '', pg)   # undersidorna finns bara på svenska
    css = ('@media (max-width: 760px){#sidhuvud{padding:20px !important}'
           '#sidhuvud nav{gap:12px 16px !important;font-size:10px !important;letter-spacing:1.8px !important}'
           'main h1{font-size:34px !important}main .grid2{display:block !important}}' + extra_css)
    pg = pg.replace('</style>', css + '\n</style>', 1)
    return pg

def _crumbs(items):
    vis = ' <span style="color: #55524C">/</span> '.join(
        (f'<a href="{u}" style="color: #A29D94; text-decoration: none">{E(n)}</a>' if u else f'<span style="color: #C2BDB3">{E(n)}</span>') for n, u in items)
    ld = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': k + 1, 'name': n, **({'item': SITE + u} if u else {})} for k, (n, u) in enumerate(items)]}
    return f'<nav aria-label="Brödsmulor" style="margin: 0 0 40px; font-size: 12px; letter-spacing: 1px">{vis}</nav>', ld

_SALJ_FORM = re.search(r'<form name="salj-din-bil".*?</form>', page, re.S).group(0)

def _form(model_name, path):
    f = re.sub(r'<input type="hidden" name="sida" value="[^"]*">', '', _SALJ_FORM)
    f = f.replace('<input type="hidden" name="form-name" value="salj-din-bil">',
                  f'<input type="hidden" name="form-name" value="salj-din-bil"><input type="hidden" name="sida" value="{path}">')
    if model_name:
        f = f.replace('name="marke-och-modell" type="text" placeholder="BMW M5 E39"',
                      f'name="marke-och-modell" type="text" value="{E(model_name)}" placeholder="BMW M5 E39"')
        f = re.sub(r'(<h3[^>]*>)Kontakta oss för en kostnadsfri värdering av din bil(</h3>)',
                   lambda m: m.group(1) + 'Kostnadsfri värdering av din ' + E(model_name) + m.group(2), f)
    return f

def _steps():
    lis = ''.join(f'''<li style="flex: 1 1 220px; min-width: 0; padding: 28px 28px 8px {0 if k == 0 else 28}px;{'' if k == 0 else f' border-left: 1px solid {RULE};'}">
<p style="margin: 0; font-family: 'Cormorant Garamond', serif; font-weight: 300; font-size: 40px; line-height: 1; color: {GOLD}">{k + 1}.</p>
<h3 style="margin: 14px 0 8px; font-size: 13px; font-weight: 500; letter-spacing: 2.4px; text-transform: uppercase; color: #FFFFFF">{E(h)}</h3>
<p style="margin: 0; color: #C2BDB3; font-size: 14px; line-height: 1.7">{E(t)}</p></li>''' for k, (h, t) in enumerate(SALJ['steg']))
    return f'<h2 data-label style="{LABEL}">Så går det till</h2><ol style="margin: 0; padding: 0; list-style: none; display: flex; flex-wrap: wrap; border-top: 1px solid {RULE}">{lis}</ol>'

def _faq(items):
    rows = ''.join(f'<div style="padding: 20px 0; border-bottom: 1px solid {RULE}"><dt style="color: #FFFFFF">{E(q)}</dt><dd style="margin: 6px 0 0; color: #C2BDB3; font-size: 15px; line-height: 1.7">{E(a)}</dd></div>' for q, a in items)
    ld = {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in items]}
    return f'<h2 data-label style="{LABEL}">Vanliga frågor</h2><dl style="margin: 0; max-width: 820px; border-top: 1px solid {RULE}">{rows}</dl>', ld

def _car_cards(cs, heading):
    if not cs:
        return ''
    cards = ''.join(f'''<a href="/bilar/{c["slug"]}/" style="flex: 1 1 280px; display: block; text-decoration: none; padding: 24px 28px; background: #0F0F10; border: 1px solid {RULE}">
<p style="margin: 0; {SMALL}; color: {GOLD}">Till salu</p>
<p style="margin: 10px 0 0; font-family: 'Cormorant Garamond', serif; font-weight: 300; font-size: 30px; color: #FFFFFF">{E(c["model"])} <span style="font-size: 20px; color: #A29D94">{E(c["year"])}</span></p>
<p style="margin: 8px 0 0; color: #C2BDB3; font-size: 14px">{E(c["miles"])} · {E(c["price"])}</p></a>''' for c in cs)
    return f'<section style="max-width: 1360px; margin: 0 auto; padding: 0 48px 96px"><h2 data-label style="{LABEL}">{E(heading)}</h2><div style="display: flex; flex-wrap: wrap; gap: 24px">{cards}</div></section>'

def _model_links(exclude=None, title='Vi värderar även'):
    links = ''.join(f'<a href="/salj/{m["slug"]}/" style="display: inline-block; margin: 0 12px 14px 0; padding: 10px 16px; border: 1px solid {RULE}; color: #E8E2D6; text-decoration: none; font-size: 14px">{E(m["namn"])}</a>' for m in MODELLER if m['slug'] != exclude)
    return f'<h2 data-label style="{LABEL}">{E(title)}</h2><div>{links}</div>'

ORG = {'@id': SITE + '/#foretag'}

def _write(path, pg):
    d = os.path.join(outdir, path.strip('/'))
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(pg)

COND_LABELS = [('overall', 'Helhetsintryck'), ('engine', 'Motor'), ('gearbox', 'Växellåda'), ('drive', 'Provkörning'), ('brakes', 'Bromsar'),
               ('susp', 'Hjulupphängning'), ('exhaust', 'Avgassystem'), ('leaks', 'Läckage'), ('warn', 'Varningslampor'),
               ('paintState', 'Lack'), ('paintMeas', 'Lackmätning'), ('panels', 'Karosspaneler'), ('rust', 'Rost'), ('scratches', 'Repor'),
               ('chips', 'Stenskott'), ('glass', 'Rutor'), ('damage', 'Skadehistorik'), ('seats', 'Säten'), ('wheel', 'Ratt'),
               ('headliner', 'Innertak'), ('mats', 'Mattor'), ('smoke', 'Rökning'), ('climate', 'Klimatanläggning'), ('infot', 'Infotainment'),
               ('lights', 'Belysning'), ('windows', 'Fönsterhissar'), ('sensors', 'Sensorer'), ('seatsE', 'Elstolar'),
               ('svcBook', 'Servicebok'), ('svcHist', 'Servicehistorik'), ('keys', 'Nycklar')]

def build_subpages(base):
    made = []
    for old in ('salj', 'bilar'):
        shutil.rmtree(os.path.join(outdir, old), ignore_errors=True)

    # --- modellsidor ---
    for m in MODELLER:
        path = f'/salj/{m["slug"]}/'
        crumbs, ld_c = _crumbs([('Start', '/'), ('Sälj din bil', '/salj-din-bil/'), (m['namn'], None)])
        faq_html, ld_f = _faq(SALJ['faq'])
        lista = ''.join(f'<li style="padding: 12px 0; border-bottom: 1px solid {RULE}; color: #DDD8CF">{E(x)}</li>' for x in m['lista'])
        main = f'''<section id="salj" style="max-width: 1360px; margin: 0 auto; padding: 72px 48px 96px">
{crumbs}
<div class="grid2" style="display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 80px; align-items: start">
<div>
<p style="{LABEL}">{E(m["marke"])} · Kostnadsfri värdering</p>
<h1 style="{H1}">Sälj din {E(m["namn"])}</h1>
<p style="{LEAD}">{E(m["lead"])}</p>
<p style="{BODY}">{E(m["fakta"])}</p>
<h2 data-label style="{LABEL}; margin-top: 56px">Det här påverkar värdet</h2>
<p style="{BODY}; margin-top: 0">{E(m["varde"])}</p>
<h2 data-label style="{LABEL}; margin-top: 56px">Vi söker särskilt</h2>
<ul style="margin: 0; padding: 0; list-style: none; max-width: 720px; border-top: 1px solid {RULE}">{lista}</ul>
</div>
<div style="position: sticky; top: 110px">{_form(m["namn"], path)}</div>
</div>
</section>
<section style="max-width: 1360px; margin: 0 auto; padding: 0 48px 96px">{_steps()}</section>
{_car_cards(_cars_for(m), "Till salu just nu")}
<section style="max-width: 1360px; margin: 0 auto; padding: 0 48px 96px">{faq_html}</section>
<section style="max-width: 1360px; margin: 0 auto; padding: 0 48px 96px">{_model_links(m["slug"])}</section>'''
        ld = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'Service', 'name': f'Värdering och inköp av {m["namn"]}', 'serviceType': 'Värdering och inköp av bil',
             'description': m['description'], 'provider': ORG, 'areaServed': {'@type': 'Country', 'name': 'Sverige'}, 'url': SITE + path,
             'offers': {'@type': 'Offer', 'price': 0, 'priceCurrency': 'SEK', 'description': 'Kostnadsfri värdering'}},
            ld_c, ld_f]}
        _write(path, _shell(base, path, m['title'], m['description'], ld, main))
        made.append(path)

    # --- samlingssida ---
    h = SALJ['hub']; path = h['path']
    crumbs, ld_c = _crumbs([('Start', '/'), ('Sälj din bil', None)])
    faq_html, ld_f = _faq(SALJ['faq'])
    body = ''.join(f'<p style="{BODY}">{E(x)}</p>' for x in h['body'])
    main = f'''<section id="salj" style="max-width: 1360px; margin: 0 auto; padding: 72px 48px 96px">
{crumbs}
<div class="grid2" style="display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 80px; align-items: start">
<div>
<p style="{LABEL}">Kostnadsfri värdering</p>
<h1 style="{H1}">{E(h["h1"])}</h1>
<p style="{LEAD}">{E(h["lead"])}</p>
{body}
<div style="margin-top: 56px">{_model_links(None, "Värdering per modell")}</div>
</div>
<div style="position: sticky; top: 110px">{_form("", path)}</div>
</div>
</section>
<section style="max-width: 1360px; margin: 0 auto; padding: 0 48px 96px">{_steps()}</section>
<section style="max-width: 1360px; margin: 0 auto; padding: 0 48px 96px">{faq_html}</section>'''
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Service', 'name': 'Värdering och inköp av klassisk bil', 'provider': ORG, 'areaServed': {'@type': 'Country', 'name': 'Sverige'},
         'url': SITE + path, 'description': h['description']}, ld_c, ld_f]}
    _write(path, _shell(base, path, h['title'], h['description'], ld, main))
    made.append(path)

    # --- bilsidor ---
    for c in cars:
        s = c['src']; path = f'/bilar/{c["slug"]}/'
        km = re.sub(r'\D', '', c['miles'])
        km_txt = f"{int(km) * 10:,}".replace(',', ' ') + ' km' if km else ''
        title = f'{c["model"]} {c["year"]} till salu – {c["miles"]} | Grandurismo'
        desc = (f'{c["model"]} årsmodell {c["year"]} till salu hos Grandurismo. {c["miles"]}'
                + (f', {c["color"]}' if c['color'] != '–' else '') + (f' med {c["interior"]} inredning' if c['interior'] != '–' else '')
                + '. Levereras med Grandurismo Review – komplett besiktningsprotokoll.')
        crumbs, ld_c = _crumbs([('Start', '/'), ('Till salu', '/#kollektion'), (f'{c["model"]} {c["year"]}', None)])
        facts = [('Årsmodell', c['year']), ('Miltal', c['miles'] + (f' ({km_txt})' if km_txt else '')), ('Färg', c['color']), ('Inredning', c['interior'])]
        if s.get('owners'): facts.append(('Ägare', s['owners']))
        facts.append(('Pris', c['price']))
        frows = ''.join(f'<div style="display: flex; gap: 24px; padding: 16px 0; border-bottom: 1px solid {RULE}"><dt style="flex: 0 0 140px; color: #A29D94">{E(a)}</dt><dd style="margin: 0; color: #FFFFFF">{E(b)}</dd></div>' for a, b in facts if b and b != '–')
        cond = (s.get('cond') or {}) if SETTINGS.get('reviews_enabled') else {}   # protokollen är dolda tills de aktiveras
        crows = ''.join(f'<div style="display: flex; gap: 16px; padding: 10px 0; border-bottom: 1px solid {RULE}; font-size: 14px"><dt style="flex: 0 0 150px; color: #A29D94">{E(lab)}</dt><dd style="margin: 0; color: #DDD8CF">{E(cond[k])}</dd></div>' for k, lab in COND_LABELS if cond.get(k))
        review = (f'<h2 data-label style="{LABEL}; margin-top: 56px">Ur Grandurismo Review</h2><dl class="grid2" style="margin: 0; display: grid; grid-template-columns: 1fr 1fr; column-gap: 40px; border-top: 1px solid {RULE}">{crows}</dl>'
                  if crows else f'<h2 data-label style="{LABEL}; margin-top: 56px">Grandurismo Review</h2><p style="{BODY}; margin-top: 0">Bilen levereras med Grandurismo Review – ett komplett besiktningsprotokoll med skick, lackmätning, utrustning, historik och bilder. Protokollet publiceras när bilen är på plats hos oss.</p>')
        sell = [m for m in MODELLER if c in _cars_for(m)]
        sell_html = (f'<div style="margin-top: 48px; padding: 28px 32px; background: #0F0F10; border: 1px solid {RULE}; border-left: 3px solid {GOLD}">'
                     f'<p style="margin: 0; {SMALL}; color: {GOLD}">Har du en liknande bil?</p>'
                     f'<p style="margin: 10px 0 0; color: #DDD8CF">Vi köper {E(sell[0]["namn"])} med låga mil och god historik. '
                     f'<a href="/salj/{sell[0]["slug"]}/" style="{LINK}">Få en kostnadsfri värdering</a></p></div>') if sell else ''
        main = f'''<section style="max-width: 1360px; margin: 0 auto; padding: 72px 48px 96px">
{crumbs}
<div class="grid2" style="display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 80px; align-items: start">
<div>
<div style="height: 420px; background: #0F0F10; display: flex; align-items: center; justify-content: center"><p style="margin: 0; font-family: 'Cormorant Garamond', serif; font-style: italic; font-weight: 300; font-size: 40px; color: #C2BDB3">{E(c["status"])}</p></div>
{review}
</div>
<div>
<p style="{LABEL}">Grandurismo Collection · Till salu</p>
<h1 style="{H1}">{E(c["model"])} <span style="font-style: italic; color: #C2BDB3">{E(c["year"])}</span></h1>
<p style="margin: 20px 0 0; font-size: 22px; color: #FFFFFF">{E(c["price"])}</p>
{f'<p style="{LEAD}">{E(s["description"])}</p>' if s.get("description") else ''}
<dl style="margin: 36px 0 0; border-top: 1px solid {RULE}">{frows}</dl>
<p style="margin: 32px 0 0; {SMALL}"><a href="#kontakt" style="{LINK}">Intresseanmälan</a></p>
{sell_html}
</div>
</div>
</section>'''
        item = {'@type': 'Car', 'name': f'{c["model"]} {c["year"]}', 'brand': {'@type': 'Brand', 'name': c['model'].split()[0]},
                'model': c['model'], 'vehicleModelDate': c['year'], 'url': SITE + path, 'description': desc}
        if km: item['mileageFromOdometer'] = {'@type': 'QuantitativeValue', 'value': int(km) * 10, 'unitCode': 'KMT'}
        if c['color'] != '–': item['color'] = c['color']
        if c['interior'] != '–': item['vehicleInteriorColor'] = c['interior']
        mm = re.fullmatch(r'([\d ]+) (kr|€)', c['price'] or '')
        if mm:
            item['offers'] = {'@type': 'Offer', 'price': int(mm.group(1).replace(' ', '')), 'priceCurrency': 'SEK' if mm.group(2) == 'kr' else 'EUR',
                              'availability': 'https://schema.org/InStock', 'itemCondition': 'https://schema.org/UsedCondition', 'seller': ORG}
        ld = {'@context': 'https://schema.org', '@graph': [item, ld_c]}
        pg = _shell(base, path, title, desc, ld, main)
        pg = pg.replace('<input type="hidden" name="bil" value="">', f'<input type="hidden" name="bil" value="{E(c["model"])} {E(c["year"])}">')
        pg = re.sub(r'(<textarea name="meddelande"[^>]*>)(</textarea>)', lambda q: q.group(1) + E(f'Jag är intresserad av {c["model"]} {c["year"]}.') + q.group(2), pg, count=1)
        _write(path, pg)
        made.append(path)
    return made
