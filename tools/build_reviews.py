"""Skapar en Grandurismo Review-sida per bil från data/cars.json.

Användning: python3 tools/build_reviews.py <repo-mapp>
Skriver review/<id>.html och returnerar vilka bilar som fick en sida.
Rubrikerna i konditionsrapporten är desamma som i Grandurismo Collection.
"""
import json, html, os, re, sys

COND = [
    ('paint', 'Lack och kaross', [('paintState', 'Lackskick'), ('paintMeas', 'Lackmätning'), ('chips', 'Stenskott'), ('scratches', 'Repor och märken'), ('rust', 'Rost'), ('glass', 'Glas och speglar')]),
    ('interior', 'Inredning', [('seats', 'Stolar'), ('wheel', 'Ratt och reglage'), ('panels', 'Paneler och klädsel'), ('headliner', 'Takklädsel'), ('mats', 'Mattor'), ('smoke', 'Rökfri bil')]),
    ('drive', 'Drivlina och chassi', [('engine', 'Motor'), ('gearbox', 'Växellåda'), ('brakes', 'Bromsar'), ('susp', 'Chassi och fjädring'), ('exhaust', 'Avgassystem'), ('leaks', 'Läckage'), ('drive', 'Provkörning')]),
    ('elec', 'Elektriska funktioner', [('windows', 'Elfönster och soltak'), ('lights', 'Belysning'), ('infot', 'Skärm och ljudsystem'), ('climate', 'Klimatanläggning'), ('sensors', 'Kamera och parkeringssensorer'), ('seatsE', 'Elstolar och minne'), ('warn', 'Varningslampor')]),
    ('sum', 'Sommardäck', [('sumBrand', 'Fabrikat och dimension'), ('sumAge', 'Däckens ålder'), ('sumTread', 'Mönsterdjup'), ('sumRims', 'Fälgar')]),
    ('win', 'Vinterdäck', [('winBrand', 'Fabrikat och dimension'), ('winAge', 'Däckens ålder'), ('winTread', 'Mönsterdjup'), ('winRims', 'Fälgar')]),
    ('other', 'Service, historik och övrigt', [('svcHist', 'Servicehistorik'), ('svcBook', 'Servicebok'), ('lastSvc', 'Senaste service'), ('keys', 'Antal nycklar'), ('inspect', 'Besiktning giltig till'), ('damage', 'Skadehistorik'), ('overall', 'Helhetsbedömning')]),
]
ACCENT = '#B89B6A'
e = lambda t: html.escape(str(t))

def miles(m):
    return (f'{int(m):,}'.replace(',', ' ') + ' mil') if str(m).isdigit() else ''

def clean(t):  # tar bort fabrikskoder som (L0416)
    return re.sub(r'\s*\([A-Z0-9]{4,6}\)\s*$', '', t or '').strip()

def has_review(c):
    return bool(c.get('cond') or c.get('spec') or c.get('options') or c.get('description'))

def row(k, v):
    return f'<div class="r"><dt>{e(k)}</dt><dd>{e(v)}</dd></div>'

def page(c):
    facts = [('Årsmodell', c['year']), ('Miltal', miles(c['miles'])), ('Färg', clean(c['color'])), ('Inredning', clean(c['interior'])),
             ('Antal ägare', c.get('owners')), ('Chassinummer', c.get('vin'))]
    facts_html = ''.join(row(k, v) for k, v in facts if v)
    cond = c.get('cond') or {}
    groups = []
    for gid, gname, rows in COND:
        rs = [(lab, cond[k]) for k, lab in rows if cond.get(k)]
        note = cond.get(gid + 'Note')
        if rs or note:
            body = ''.join(row(l, v) for l, v in rs)
            if note:
                body += f'<p class="note">{e(note)}</p>'
            groups.append(f'<div class="g"><h3>{e(gname)}</h3><dl>{body}</dl></div>')
    spec = c.get('spec') or {}
    opts = c.get('options') or []
    sections = []
    if c.get('description'):
        sections.append(f'<section><h2>Beskrivning</h2><p class="lead">{e(c["description"])}</p></section>')
    sections.append(f'<section><h2>Fakta</h2><dl>{facts_html}</dl></section>')
    if groups:
        sections.append(f'<section><h2>Konditionsrapport</h2><div class="grid">{"".join(groups)}</div></section>')
    if spec or opts:
        sp = ''.join(row(k, v) for k, v in spec.items() if v and v != '-')
        ol = ''.join(f'<li>{e(o)}</li>' for o in opts)
        sections.append(f'<section><h2>Fabriksspecifikation</h2>{"<dl>" + sp + "</dl>" if sp else ""}'
                        f'{"<h3 style=margin-top:32px>Fabriksmonterad utrustning</h3><ul class=opts>" + ol + "</ul>" if ol else ""}</section>')
    title = f'{c["model"]} {c["year"]} – Grandurismo Review'
    return f'''<!doctype html>
<html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><meta name="robots" content="noindex">
<link rel="icon" href="/assets/grandurismo-logo.png">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;1,300&family=Manrope:wght@300;400;500&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#060606;color:#E8E2D6;font-family:Manrope,system-ui,sans-serif;font-weight:300;font-size:15px;line-height:1.7}}
a{{color:#E8E2D6}}.wrap{{max-width:980px;margin:0 auto;padding:48px 32px 80px}}
header{{display:flex;justify-content:space-between;align-items:center;gap:16px;padding-bottom:28px;border-bottom:1px solid rgba(232,226,214,.12)}}
.lbl{{font-size:11px;font-weight:500;letter-spacing:5px;text-transform:uppercase;color:{ACCENT}}}
h1{{font-family:'Cormorant Garamond',serif;font-weight:300;font-size:56px;line-height:1.05;margin:40px 0 4px;color:#fff}}
h2{{font-size:12px;font-weight:500;letter-spacing:4px;text-transform:uppercase;color:{ACCENT};margin:0 0 20px}}
h3{{font-size:11px;font-weight:500;letter-spacing:3px;text-transform:uppercase;color:#fff;margin:0 0 10px}}
section{{margin-top:56px}}dl{{margin:0;border-top:1px solid rgba(232,226,214,.12)}}
.r{{display:flex;gap:24px;padding:10px 0;border-bottom:1px solid rgba(232,226,214,.12)}}dt{{flex:0 0 220px;color:#8F8A80}}dd{{margin:0;color:#fff}}
.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:40px 48px}}.g dt{{flex-basis:170px}}
.note{{margin:10px 0 0;color:#B5AFA4;font-style:italic}}.lead{{font-size:18px;color:#B5AFA4;margin:0}}
.opts{{columns:2;column-gap:48px;padding:0;margin:0;list-style:none}}.opts li{{padding:6px 0;border-bottom:1px solid rgba(232,226,214,.08);break-inside:avoid;color:#B5AFA4}}
.sig{{margin-top:72px;padding-top:28px;border-top:1px solid rgba(232,226,214,.12);display:flex;justify-content:space-between;align-items:flex-end;gap:24px;flex-wrap:wrap}}
.sig .n{{font-family:'Cormorant Garamond',serif;font-style:italic;font-size:28px;color:#fff;margin:0}}
.btn{{font-size:10px;font-weight:500;letter-spacing:3.5px;text-transform:uppercase;text-decoration:none;padding-bottom:6px;border-bottom:1px solid {ACCENT};background:none;border-top:0;border-left:0;border-right:0;color:#E8E2D6;cursor:pointer;font-family:inherit}}
@media (max-width:700px){{h1{{font-size:38px}}.grid{{grid-template-columns:1fr}}.opts{{columns:1}}.r{{flex-wrap:wrap;gap:2px 16px}}dt{{flex-basis:100%}}.wrap{{padding:32px 20px 64px}}}}
@media print{{body{{background:#fff;color:#111}}dd,h1,h3,.sig .n{{color:#111}}.btn,.noprint{{display:none}}header img{{filter:invert(1)}}}}
</style></head><body><div class="wrap">
<header><a href="/" aria-label="Grandurismo – till startsidan"><img src="/assets/grandurismo-logo.png" alt="Grandurismo" style="height:22px;display:block"></a><span class="lbl">Grandurismo Review</span></header>
<p class="lbl" style="margin:48px 0 0;color:#8F8A80">No. {e(c["no"])}</p>
<h1>{e(c["model"])}</h1>
{"".join(sections)}
<div class="sig"><div><p class="n">Richard Bremer</p><p class="lbl" style="color:#8F8A80;margin:4px 0 0">Kontrollerad och signerad · Grandurismo</p></div>
<div class="noprint" style="display:flex;gap:28px"><button class="btn" onclick="window.print()">Skriv ut / spara som PDF</button><a class="btn" href="/#kontakt">Intresseanmälan</a></div></div>
</div></body></html>
'''

def build(repo):
    data = json.load(open(os.path.join(repo, 'data', 'cars.json'), encoding='utf-8'))
    os.makedirs(os.path.join(repo, 'review'), exist_ok=True)
    made = {}
    for c in data['cars']:
        if has_review(c):
            open(os.path.join(repo, 'review', c['id'] + '.html'), 'w', encoding='utf-8').write(page(c))
            made[c['id']] = f'/review/{c["id"]}.html'
    return data['cars'], made

if __name__ == '__main__':
    cars, made = build(sys.argv[1])
    print('review-sidor:', made)
