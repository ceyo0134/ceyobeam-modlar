#!/usr/bin/env python3
"""Mod gonderme aracisini Cloudflare Workers'a kurar ve adresini siteye yazar. Anahtarlar yoksa sessizce gecer."""
import json, os, re, secrets, subprocess, sys, time, urllib.error, urllib.request

B = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.dirname(B); CF = 'https://api.cloudflare.com/client/v4'; AD = 'ceyobeam-mod'; REPO = os.environ['GITHUB_REPOSITORY']
T, GH = os.environ.get('CF_TOKEN', '').strip(), os.environ.get('GH_PAT', '').strip()
print('VT_KEY', 'var' if os.environ.get('VT_VAR') == 'true' else 'YOK'); print('CF_TOKEN', 'var' if T else 'YOK'); print('GH_PAT', 'var' if GH else 'YOK')
if not T or not GH: print('::notice::Mod gonderme kapali: CF_TOKEN ya da GH_PAT eklenmemis.'); sys.exit(0)


def cf(yol, tur='GET', veri=None, ham=None, tip='application/json'):
    d = ham if ham is not None else json.dumps(veri).encode() if veri is not None else None
    try:
        with urllib.request.urlopen(urllib.request.Request(CF + yol, d, {'Authorization': 'Bearer ' + T, 'Content-Type': tip}, method=tur), timeout=60) as r: return json.load(r)['result']
    except urllib.error.HTTPError as e:
        m = e.read().decode('utf8', 'replace')[:400]; print('Cloudflare', tur, re.sub(r'[0-9a-f]{32}', '***', yol), e.code, m); raise


try: urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/%s/releases?per_page=1' % REPO, headers={'Authorization': 'Bearer ' + GH}), timeout=30).close()
except urllib.error.HTTPError as e: sys.exit('::error::GH_PAT calismiyor (%d).' % e.code)
try: h = cf('/accounts')
except urllib.error.HTTPError: sys.exit('::error::CF_TOKEN calismiyor.')
if not h: sys.exit('::error::CF_TOKEN hicbir hesabi gormuyor.')
A = '/accounts/' + h[0]['id']; print('::add-mask::' + h[0]['id'])
kv = next((k['id'] for k in cf(A + '/storage/kv/namespaces?per_page=100') if k['title'] == AD), None) or cf(A + '/storage/kv/namespaces', 'POST', {'title': AD})['id']
try: alt = (cf(A + '/workers/subdomain') or {}).get('subdomain')
except urllib.error.HTTPError: alt = None
if not alt: alt = cf(A + '/workers/subdomain', 'PUT', {'subdomain': 'ceyobeam-' + secrets.token_hex(3)})['subdomain']
site = 'https://%s.github.io/%s/' % tuple(REPO.split('/'))
meta = {'main_module': 'isci.js', 'compatibility_date': '2026-06-01', 'bindings': [{'type': 'kv_namespace', 'name': 'KV', 'namespace_id': kv}, {'type': 'secret_text', 'name': 'GH', 'text': GH}, {'type': 'plain_text', 'name': 'REPO', 'text': REPO}, {'type': 'plain_text', 'name': 'SITE', 'text': site}, {'type': 'plain_text', 'name': 'API', 'text': 'https://api.github.com'}, {'type': 'plain_text', 'name': 'YUK', 'text': 'https://uploads.github.com'}]}
s = 'sinir' + secrets.token_hex(12); g = '--%s\r\nContent-Disposition: form-data; name="metadata"\r\nContent-Type: application/json\r\n\r\n%s\r\n--%s\r\nContent-Disposition: form-data; name="isci.js"; filename="isci.js"\r\nContent-Type: application/javascript+module\r\n\r\n%s\r\n--%s--\r\n' % (s, json.dumps(meta), s, open(os.path.join(B, 'isci.js'), encoding='utf8').read(), s)
cf(A + '/workers/scripts/' + AD, 'PUT', ham=g.encode('utf8'), tip='multipart/form-data; boundary=' + s); cf(A + '/workers/scripts/%s/subdomain' % AD, 'POST', {'enabled': True, 'previews_enabled': False})
u = 'https://%s.%s.workers.dev' % (AD, alt)
for i in range(30):
    try:
        with urllib.request.urlopen(urllib.request.Request(u + '/soru', headers={'User-Agent': 'ceyobeam-kur'}), timeout=20) as r: assert 'soru' in json.load(r); break
    except (urllib.error.URLError, ValueError, AssertionError, OSError) as e: print('bekleniyor', e); time.sleep(10)
else: sys.exit('::error::Araci cevap vermiyor.')
sys.path.insert(0, os.path.join(KOK, 'araclar')); import isle as I
def yaz(L): json.dump({'araci': u}, open(os.path.join(KOK, 'site', 'ayar.json'), 'w'))
I.degistir('Araci adresi', yaz); print('HAZIR')
