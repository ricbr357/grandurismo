"""Skapar Grandurismo Review-PDF:er med Grandurismo Collections egen rapportmotor (buildPdf).

Användning:
  python3 tools/render_reviews.py <collection.html> <review_src.json> <blobs-mapp> <data-mapp> <utmapp> [--dump]
  Skriver <utmapp>/<id>.pdf (svenska) och <utmapp>/en/<id>.pdf (engelska).

- collection.html: Grandurismo Collections index.html (hämtas från artefakten vid varje körning).
- review_src.json: bilarna ur Collection (utan kostnader/kvitton/förväntat pris).
- blobs-mapp: omslagsbilder, bilder och spec-PDF:er, namngivna <id>.<ext>.
- data-mapp: translations_sv.json (utrustning/fordonsdata till svenska) och translations_en.json (fritext till engelska),
  samma översättningar som Collection gör vid export.
- --dump skriver bara ut fabriksspecifikationen per bil (för att se vad som behöver översättas).

Skillnader mot "Exportera rapport" i Collection, enligt beslut 2026-12-07:
avsnitten "Utförda åtgärder och kostnader" och "Kvitton" tas bort, och prisrutan visar bara "Pris i rapporten".
"""
import base64, json, os, sys
from playwright.sync_api import sync_playwright

coll, srcf, blobdir, datadir, outdir = sys.argv[1:6]
dump = '--dump' in sys.argv
src = json.load(open(srcf, encoding='utf-8'))
def _tr(name):
    f = os.path.join(datadir, name)
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
tr = {'sv': _tr('translations_sv.json'), 'en': _tr('translations_en.json')}

def blob(ref):
    if not ref or not ref.get('id'):
        return None
    for f in os.listdir(blobdir):
        if f.split('.')[0] == ref['id']:
            return base64.b64encode(open(os.path.join(blobdir, f), 'rb').read()).decode()
    return None

cars = []
for c in src['cars']:
    if c.get('private') or c.get('status') == 'sold':
        continue
    c = dict(c)
    c['costs'], c['receipts'], c['expected'] = [], [], ''
    b = {'cover': blob(c.get('cover')), 'spec': blob(c.get('spec')) if c.get('spec') and not c['spec'].get('data') else None,
         'photos': [blob(p) for p in c.get('photos', [])]}
    cars.append({'car': c, 'b': b})

JS = r'''
async ({cars, tr, dump}) => {
  const u8 = b64 => b64 ? Uint8Array.from(atob(b64), ch => ch.charCodeAt(0)) : null;
  let src = buildPdf.toString();
  const a = src.indexOf('section(R.work,150);'), z = src.indexOf('/* footer */');
  if (a < 0 || z < 0) throw new Error('buildPdf har ändrats: hittar inte kostnadsavsnittet');
  src = src.slice(0, a) + src.slice(z);
  const bp = (0, eval)('(' + src + ')');
  const out = [];
  for (const {car, b} of cars) {
    const c = JSON.parse(JSON.stringify(car));
    const pics = {lack: null, cover: c.cover ? {...c.cover, bytes: u8(b.cover)} : null, photos: []};
    (c.photos || []).forEach((p, i) => pics.photos.push({...p, bytes: u8(b.photos[i])}));
    let d0 = c.spec && c.spec.data;
    if (!d0 && b.spec) { try { d0 = await parseSpec(u8(b.spec)); } catch (e) { d0 = null; } }
    pics.sd = specClean(d0); if (pics.sd && !pics.sd.info.length && !pics.sd.opts.length) pics.sd = null;
    pics.lackSum = '';
    if (dump) { out.push({id: c.id, sd: pics.sd}); continue; }
    for (const lang of ['sv', 'en']) {
      const TR = new Map(Object.entries(tr[lang] || {}));
      const {pdf} = await bp(JSON.parse(JSON.stringify(c)), [], lang, TR, {...pics, photos: pics.photos.map(x => ({...x}))});
      let s = ''; for (let i = 0; i < pdf.length; i += 8192) s += String.fromCharCode.apply(null, pdf.subarray(i, i + 8192));
      out.push({id: c.id, lang, pdf: btoa(s)});
    }
  }
  return out;
}
'''

# Collections skript ligger inom ett { }-block. Lyft ut det så att buildPdf och dess konstanter blir åtkomliga.
html_src = open(coll, encoding='utf-8').read()
i = html_src.find('<script>\n{\nconst ST=')
if i < 0:
    raise SystemExit('Hittar inte Collections huvudskript – har Collection ändrats?')
j = html_src.find('</script>', i)
body = html_src[i + len('<script>\n{'):j].rstrip()
if not body.endswith('}'):
    raise SystemExit('Oväntat slut på Collections huvudskript')
html_src = html_src[:i] + '<script>' + body[:-1] + html_src[j:]
tmp = os.path.join(os.path.dirname(os.path.abspath(coll)), '_collection_open.html')
open(tmp, 'w', encoding='utf-8').write(html_src)

with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page()
    pg.goto('file://' + tmp)
    pg.wait_for_function('typeof buildPdf === "function" && typeof PDFLib !== "undefined"', timeout=30000)
    res = pg.evaluate(JS, {'cars': cars, 'tr': tr, 'dump': dump})
    br.close()

if dump:
    print(json.dumps(res, ensure_ascii=False, indent=1))
else:
    for r in res:
        d = outdir if r['lang'] == 'sv' else os.path.join(outdir, 'en')
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, r['id'] + '.pdf'), 'wb').write(base64.b64decode(r['pdf']))
        print('skapade', r['lang'], r['id'] + '.pdf')
