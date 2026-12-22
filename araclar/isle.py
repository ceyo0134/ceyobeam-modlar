#!/usr/bin/env python3
"""Ceyobeam mod deposu: gelenleri denetler, tarar, yayinlar; sahibin komutlarini uygular.

isle     bekleyen modlari sirayla denetle / tara / yayinla
komut    sahibin konu yorumundaki komutu uygula (onayla, sil, liste)
olay     siteden gelen sil / sikayet istegi
bakim    indirme sayilari, eski taslaklarin silinmesi, tarama tekrari
"""
import base64, hashlib, io, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ad as Ad, glb

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); REPO = os.environ.get('GITHUB_REPOSITORY', 'ceyo0134/ceyobeam-modlar'); SAHIP = REPO.split('/')[0]
API = os.environ.get('GITHUB_API_URL', 'https://api.github.com'); YUK = os.environ.get('YUKLEME_URL', 'https://uploads.github.com'); VT = os.environ.get('VT_URL', 'https://www.virustotal.com/api/v3')
ESIK = 4                  # VirusTotal'da bundan COK motor virus derse sahibine sorulur
ENCOK = 100 << 20; BEKLE = float(os.environ.get('VT_BEKLE', '20'))


def iste(yol, tur='GET', veri=None, ham=None, bas=None, ikili=False):
    u = yol if yol.startswith('http') else API + '/repos/' + REPO + yol; h = {'Accept': 'application/vnd.github+json', 'User-Agent': 'ceyobeam-modlar'}
    if u.startswith((API, YUK)): h['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    h.update(bas or {}); d = ham if ham is not None else json.dumps(veri).encode() if veri is not None else None
    if veri is not None: h['Content-Type'] = 'application/json'
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, d, h, method=tur), timeout=300) as r: c = r.read()
            return c if ikili else json.loads(c) if c else None
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429 or t == 3 or tur == 'POST' and e.code != 429: raise
        except urllib.error.URLError:
            if t == 3 or tur == 'POST': raise
        time.sleep(3 * (t + 1))


def git(*a, **k): return subprocess.run(['git', '-C', KOK] + list(a), check=k.get('sart', True), capture_output=True, text=True).stdout.strip()


def degistir(mesaj, fn):
    """Listeyi en guncel hali uzerinde degistirir; araya baska is girdiyse yeniden dener."""
    for t in range(8):
        git('fetch', '-q', 'origin', 'main'); git('reset', '-q', '--hard', 'origin/main'); y = os.path.join(KOK, 'site', 'liste.json'); L = json.load(open(y, encoding='utf8')); s = fn(L)
        if s is False: return None
        json.dump(L, open(y, 'w', encoding='utf8'), ensure_ascii=False, indent=1); git('add', '-A', 'site')
        if not git('status', '--porcelain'): return s
        git('-c', 'user.name=ceyo-bot', '-c', 'user.email=bot@users.noreply.github.com', 'commit', '-qm', mesaj)
        if subprocess.run(['git', '-C', KOK, 'push', '-q', 'origin', 'HEAD:main'], capture_output=True).returncode == 0: yayin(); return s
        time.sleep(1 + t)
    raise RuntimeError('liste yazilamadi')


def yayin():
    """site klasorunu gh-pages dalina koyar."""
    git('fetch', '-q', 'origin', 'main'); a = git('rev-parse', 'origin/main:site'); c = git('-c', 'user.name=ceyo-bot', '-c', 'user.email=bot@users.noreply.github.com', 'commit-tree', a, '-m', 'site'); git('push', '-qf', 'origin', c + ':refs/heads/gh-pages')


def liste(): return json.load(open(os.path.join(KOK, 'site', 'liste.json'), encoding='utf8'))


# ---------------------------------------------------------------- gelen taslaklar
def taslaklar():
    c = []
    for s in range(1, 11):
        l = iste('/releases?per_page=100&page=%d' % s); c += [r for r in l if r['draft'] and r['tag_name'].startswith('gelen-')]
        if len(l) < 100: break
    for r in c:
        try: r['bilgi'] = json.loads(r['body'])
        except ValueError: r['bilgi'] = {'durum': 'bozuk'}
    return sorted(c, key=lambda r: r['created_at'])


def durum(r, d, mesaj='', **ek):
    r['bilgi'].update(durum=d, mesaj=mesaj, **ek); iste('/releases/%d' % r['id'], 'PATCH', {'body': json.dumps(r['bilgi'], ensure_ascii=False)}); print(r['tag_name'], d, mesaj)


def ekler_sil(r):
    for a in r['assets']: iste('/releases/assets/%d' % a['id'], 'DELETE')


def ek_indir(r, ad, sinir):
    a = next((x for x in r['assets'] if x['name'] == ad), None)
    if not a: return None
    if a['size'] > sinir: raise glb.Red('Dosya çok büyük.')
    return iste('/releases/assets/%d' % a['id'], bas={'Accept': 'application/octet-stream'}, ikili=True)


def denetle(d):
    """kontrol.py'yi ayri, sureli bir islemde calistirir; duzeltilmis dosyayi dondurur."""
    with tempfile.TemporaryDirectory() as k:
        y = os.path.join(k, 'mod.cybem'); open(y, 'wb').write(d); cv = {x: os.environ[x] for x in ('PATH', 'HOME', 'LANG') if x in os.environ}; cv['PYTHONIOENCODING'] = 'utf8'      # anahtarlar bu isleme verilmez
        try: s = subprocess.run([sys.executable, '-I', os.path.join(KOK, 'araclar', 'kontrol.py'), y], cwd=k, env=cv, capture_output=True, text=True, timeout=240)
        except subprocess.TimeoutExpired: raise glb.Red('Model çok karmaşık, kontrol edilemedi.')
        h = [x[6:].strip() for x in s.stdout.splitlines() if x.startswith('HATA:')]
        if s.returncode or 'SONUC: TAMAM' not in s.stdout: raise glb.Red('Modda hata var: ' + ' | '.join(h[:5] or ['dosya okunamadı']))
        return open(y, 'rb').read()


def resim(d):
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 40_000_000; i = ImageOps.exif_transpose(Image.open(io.BytesIO(d), formats=['PNG', 'JPEG', 'WEBP'])).convert('RGB'); i = ImageOps.fit(i, (800, 450)); b = io.BytesIO(); i.save(b, 'JPEG', quality=84); return b.getvalue()


def clam(d):
    """True temiz, metin virus adi, None calismadi."""
    with tempfile.NamedTemporaryFile(suffix='.cybem') as f:
        f.write(d); f.flush(); os.chmod(f.name, 0o644)
        try: s = subprocess.run(['clamscan', '--no-summary', '--max-filesize=110M', '--max-scansize=400M', f.name], capture_output=True, text=True, timeout=600)
        except (OSError, subprocess.TimeoutExpired): return None
    return True if s.returncode == 0 else s.stdout.split(':', 1)[-1].strip() if s.returncode == 1 else None


def virustotal(d):
    """(bulan, toplam, rapor linki) ya da None: tarama yapilamadi."""
    k = os.environ.get('VT_KEY', '').strip()
    if not k: print('VT_KEY yok'); return None
    b = {'x-apikey': k, 'Accept': 'application/json'}; sha = hashlib.sha256(d).hexdigest(); rap = 'https://www.virustotal.com/gui/file/' + sha

    def say(s):
        bul = s.get('malicious', 0) + s.get('suspicious', 0); top = bul + s.get('harmless', 0) + s.get('undetected', 0); return (bul, top, rap) if top >= 20 else None
    try:
        try:
            s = say(iste(VT + '/files/' + sha, bas=b)['data']['attributes'].get('last_analysis_stats', {}))
            if s: return s
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
        u = VT + '/files' if len(d) < 32 << 20 else iste(VT + '/files/upload_url', bas=b)['data']
        s = 'ceyobeam' + sha[:24]; g = ('--%s\r\nContent-Disposition: form-data; name="file"; filename="mod.cybem"\r\nContent-Type: application/octet-stream\r\n\r\n' % s).encode() + d + ('\r\n--%s--\r\n' % s).encode()
        i = iste(u, 'POST', ham=g, bas=dict(b, **{'Content-Type': 'multipart/form-data; boundary=' + s}))['data']['id']
        for _ in range(45):
            time.sleep(BEKLE); a = iste(VT + '/analyses/' + i, bas=b)['data']['attributes']
            if a['status'] == 'completed': return say(a['stats'])
    except (urllib.error.URLError, KeyError, TypeError, ValueError, OSError) as e: print('VirusTotal calismadi:', type(e).__name__, getattr(e, 'code', ''))
    return None


def duz(s, n): return re.sub(r'[\x00-\x1f\x7f<>`]', ' ', str(s or ''))[:n].strip()
def kacis(s): return re.sub(r'([\\`*_{}\[\]()#+!|<>@~])', r'\\\1', s)      # konu metninde baskasini etiketleyemesin


def konu_ac(baslik, metin, etiket):
    k = iste('/issues', 'POST', {'title': baslik[:200], 'body': metin, 'labels': [etiket]}); return k['number']


def yayinla(r, d, img):
    b = r['bilgi']; L = liste()['modlar']; eski = next((m for m in L if m['id'] == b.get('mod')), None) if b.get('mod') else None
    if b.get('mod') and (not eski or eski['sifre'] != b.get('sifre')): raise glb.Red('Güncellenecek mod bulunamadı ya da şifre yanlış.')
    if any(m['ad'].lower() == b['ad'].lower() and m is not eski for m in L): raise glb.Red('Bu isimde bir mod zaten var. Başka isim ver.')
    var = {m['id'] for m in L}; no = eski['id'] if eski else Ad.kimlik(b['ad']); q = 2
    while not eski and no in var: no = '%s-%d' % (Ad.kimlik(b['ad'])[:29], q); q += 1
    n = eski['surum'] + 1 if eski else 1; tag = 'mod-%s-%d-%s' % (no, n, r['tag_name'][6:12])
    y = iste('/releases', 'POST', {'tag_name': tag, 'target_commitish': 'main', 'name': b['ad'], 'body': 'Ceyobeam modu. Yapan: %s' % kacis(b['yapan']), 'make_latest': 'false'}); dosya = no + '.cybem'
    a = iste('%s/repos/%s/releases/%d/assets?name=%s' % (YUK, REPO, y['id'], dosya), 'POST', ham=d, bas={'Content-Type': 'application/octet-stream'})
    m = {'id': no, 'ad': b['ad'], 'yapan': b['yapan'], 'aciklama': b['aciklama'], 'kaynak': b['kaynak'], 'boyut': len(d), 'sha': hashlib.sha256(d).hexdigest(), 'url': a['browser_download_url'], 'resim': '', 'surum': n, 'tarih': time.strftime('%Y-%m-%d'), 'indirme': eski['indirme'] if eski else 0, 'onceki': eski['indirme'] if eski else 0, 'sifre': b.get('sifre', '') if eski else b.get('yeniSifre', ''), 'yayin': y['id']}

    def yaz(L):
        if img:
            m['resim'] = 'resim/%s-%d.jpg' % (no, n); p = os.path.join(KOK, 'site', m['resim'])
            open(p, 'wb').write(img)
        elif eski: m['resim'] = eski['resim']
        if eski and img and eski['resim'] and os.path.exists(os.path.join(KOK, 'site', eski['resim'])): os.remove(os.path.join(KOK, 'site', eski['resim']))
        if any(x['ad'].lower() == m['ad'].lower() and x['id'] != no for x in L['modlar']): return False
        L['modlar'] = [m] + [x for x in L['modlar'] if x['id'] != no]; return True
    if not degistir('Mod: ' + no, yaz): yayin_sil(y['id'], tag); raise glb.Red('Bu isimde bir mod zaten var. Başka isim ver.')
    if eski: yayin_sil(eski['yayin'])
    return no


def yayin_sil(no, tag=None):
    try: tag = tag or iste('/releases/%d' % no)['tag_name']; iste('/releases/%d' % no, 'DELETE'); iste('/git/refs/tags/' + tag, 'DELETE')
    except urllib.error.HTTPError as e: print('yayin silinemedi', e.code)


def hazirla(r):
    d = ek_indir(r, 'mod.cybem', ENCOK)
    if not d: raise glb.Red('Mod dosyası gelmemiş.')
    b = r['bilgi']
    for k, n in (('ad', 24), ('yapan', 24), ('aciklama', 300), ('kaynak', 200)): b[k] = duz(b.get(k), n)
    if not Ad.ad_gecerli(b['ad']): raise glb.Red('Mod adı 2-24 harf olmalı; harf, rakam, boşluk ve tire kullan.')
    b['yapan'] = b['yapan'] or 'Adsız'
    if Ad.kufur(b['ad'], b['yapan'], b['aciklama'], b['kaynak']): raise glb.Red('Ad ya da açıklamada uygunsuz kelime var.')
    d = glb.temizle(denetle(glb.temizle(d))); i = ek_indir(r, 'resim', 8 << 20)
    if i:
        try: i = resim(i)
        except Exception: raise glb.Red('Resim açılamadı. JPG ya da PNG gönder.')
    return d, i


def biri(r):
    b = r['bilgi']
    try:
        d, i = hazirla(r); c = clam(d); v = virustotal(d)
        if v is None or c is None:
            b['deneme'] = b.get('deneme', 0) + 1
            return durum(r, 'tekrar', 'Virüs taraması bekleniyor. Tarama bitince kendiliğinden yayınlanır.')
        if v[0] > ESIK or c is not True:
            no = konu_ac('Şüpheli mod: ' + b['ad'], '@%s bu modda virüs şüphesi var, **yayınlanmadı**.\n\n| | |\n|---|---|\n| Mod | %s |\n| Yapan | %s |\n| Boyut | %.1f MB |\n| VirusTotal | **%d / %d** ([rapor](%s)) |\n| ClamAV | %s |\n\nYayınlamak için yorum olarak **onayla**, silmek için **sil** yaz.\n\n<!-- %s -->' % (SAHIP, kacis(b['ad']), kacis(b['yapan']), len(d) / 1e6, v[0], v[1], v[2], 'temiz' if c is True else kacis(c), r['tag_name']), 'inceleme')
            return durum(r, 'inceleme', 'Mod inceleniyor. Onaylanırsa yayınlanır.', konu=no, sha=hashlib.sha256(d).hexdigest())
        no = yayinla(r, d, i); durum(r, 'yayinda', 'Modun yayında!', yayin=no); ekler_sil(r)
    except glb.Red as e: durum(r, 'red', str(e)[:900]); ekler_sil(r)


def isle(tekrar=False):
    for r in taslaklar():
        if r['bilgi'].get('durum') == 'bekliyor' or tekrar and r['bilgi'].get('durum') == 'tekrar':
            try: biri(r)
            except Exception as e:
                import traceback; traceback.print_exc(); n = r['bilgi'].get('deneme', 0) + 1; durum(r, 'tekrar' if n < 6 else 'red', 'Kontrol sırasında sorun çıktı, yeniden denenecek.' if n < 6 else 'Mod işlenemedi.', deneme=n)


def mod_sil(no):
    b = []

    def yaz(L):
        m = next((x for x in L['modlar'] if x['id'] == no), None)
        if not m: return False
        b.append(m); L['modlar'].remove(m); p = os.path.join(KOK, 'site', m['resim'])
        if m['resim'] and os.path.exists(p): os.remove(p)
        return True
    if not degistir('Mod silindi: ' + no, yaz): return False
    yayin_sil(b[-1]['yayin']); return True


# ---------------------------------------------------------------- sahibin komutlari
def komut():
    o = json.load(open(os.environ['GITHUB_EVENT_PATH'], encoding='utf8')); k = o['issue']; y = o['comment']
    if y['user']['login'] != SAHIP or 'pull_request' in k: return
    s = Ad.sade(y['body'].split('\n')[0]).strip() if not re.match(r'\s*sil\s+\S', y['body'], re.I) else 'sil'; bot = k['user']['login'] == 'github-actions[bot]'; metin = k.get('body') or ''; no = k['number']

    def de(m, kapat=False):
        iste('/issues/%d/comments' % no, 'POST', {'body': m})
        if kapat: iste('/issues/%d' % no, 'PATCH', {'state': 'closed'})
    g = re.search(r'<!-- (gelen-\w+) -->', metin) if bot else None; mo = re.search(r'<!-- mod:([a-z0-9-]+) -->', metin) if bot else None; ist = re.match(r'\s*sil\s+(\S.*)', y['body'], re.I)
    if s == 'liste':
        L = liste()['modlar']; return de('\n'.join('- **%s** (%s), yapan: %s. Silmek için: `sil %s`' % (kacis(m['ad']), m['id'], kacis(m['yapan']), m['id']) for m in L[:100]) or 'Henüz mod yok.')
    if ist:
        a = ist.group(1).strip().strip('`').lower(); m = next((x for x in liste()['modlar'] if x['id'] == a or x['ad'].lower() == a), None)
        return de('Silindi: ' + kacis(m['ad']) if m and mod_sil(m['id']) else 'Bu isimde mod bulamadım. Listeyi görmek için `liste` yaz.')
    if s in ('onayla', 'sil') and g:
        r = next((x for x in taslaklar() if x['tag_name'] == g.group(1)), None)
        if not r or r['bilgi'].get('durum') != 'inceleme': return de('Bu mod artık beklemede değil.', True)
        if s == 'sil': durum(r, 'red', 'Mod onaylanmadı.'); ekler_sil(r); return de('Silindi, yayınlanmadı.', True)
        try:
            d, i = hazirla(r)
            if hashlib.sha256(d).hexdigest() != r['bilgi'].get('sha'): return de('Dosya incelemeden sonra değişmiş, yayınlamadım.')
            n = yayinla(r, d, i); durum(r, 'yayinda', 'Modun yayında!', yayin=n); ekler_sil(r); return de('Yayınlandı.', True)
        except glb.Red as e: durum(r, 'red', str(e)); ekler_sil(r); return de('Yayınlanamadı: ' + kacis(str(e)), True)
    if s == 'sil' and mo: return de('Mod silindi.' if mod_sil(mo.group(1)) else 'Mod zaten yok.', True)
    if s in ('tamam', 'kapat') and bot: return de('Kapattım, mod duruyor.', True)


def olay():
    o = json.load(open(os.environ['GITHUB_EVENT_PATH'], encoding='utf8')); p = o.get('client_payload', {}); m = next((x for x in liste()['modlar'] if x['id'] == p.get('mod')), None)
    if not m: return print('mod yok')
    if o['action'] == 'sil':
        if p.get('sifre') == m['sifre'] and m['sifre']: mod_sil(m['id'])
    elif o['action'] == 'sikayet':
        ac = iste('/issues?state=open&labels=sikayet&per_page=100'); v = next((x for x in ac if '<!-- mod:%s -->' % m['id'] in (x['body'] or '')), None); n = kacis(duz(p.get('neden'), 400).replace('://', ' ')) or 'yazılmamış'
        if v: iste('/issues/%d/comments' % v['number'], 'POST', {'body': 'Bir şikâyet daha: ' + n}) if v['comments'] < 20 else None
        else: konu_ac('Şikâyet: ' + m['ad'], '@%s bir mod şikâyet edildi.\n\n- Mod: **%s**\n- Yapan: %s\n- Neden: %s\n\nKaldırmak için **sil**, bir şey yapmamak için **tamam** yaz.\n\n<!-- mod:%s -->' % (SAHIP, kacis(m['ad']), kacis(m['yapan']), n, m['id']), 'sikayet')


def bakim():
    simdi = time.time()
    for r in taslaklar():
        g = (simdi - time.mktime(time.strptime(r['created_at'], '%Y-%m-%dT%H:%M:%SZ'))) / 86400
        if r['bilgi'].get('durum') in ('yayinda', 'red') and g > 7 or r['bilgi'].get('durum') in ('yukleniyor', 'bozuk') and g > 1: iste('/releases/%d' % r['id'], 'DELETE')
    isle(True); say = {}
    for s in range(1, 11):
        l = iste('/releases?per_page=100&page=%d' % s)
        for r in l: say[r['id']] = sum(a['download_count'] for a in r['assets'])
        if len(l) < 100: break

    def yaz(L):
        for m in L['modlar']: m['indirme'] = m.get('onceki', 0) + say.get(m['yayin'], 0)
    degistir('Indirme sayilari', yaz)


if __name__ == '__main__': {'isle': isle, 'komut': komut, 'olay': olay, 'bakim': bakim, 'yayin': yayin}[sys.argv[1]]()
