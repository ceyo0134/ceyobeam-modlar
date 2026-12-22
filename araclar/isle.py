#!/usr/bin/env python3
"""Ceyobeam mod deposu: gelenleri denetler, yayinlar; sahibin komutlarini uygular.

isle     bekleyen modlari sirayla denetle / yayinla
konu     GitHub formundan (Issues) gelen modu denetle / yayinla
komut    sahibin konu yorumundaki komutu uygula (sil, tamam, liste)
olay     siteden gelen sil / sikayet istegi
bakim    indirme sayilari, eski taslaklarin silinmesi, takilanlarin tekrari
"""
import hashlib, io, json, os, re, subprocess, sys, tempfile, time, zipfile, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ad as Ad, glb

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); REPO = os.environ.get('GITHUB_REPOSITORY', 'ceyo0134/ceyobeam-modlar'); SAHIP = REPO.split('/')[0]
API = os.environ.get('GITHUB_API_URL', 'https://api.github.com'); YUK = os.environ.get('YUKLEME_URL', 'https://uploads.github.com')
ENCOK = 100 << 20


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
    m = {'id': no, 'ad': b['ad'], 'yapan': b['yapan'], 'aciklama': b['aciklama'], 'kaynak': b['kaynak'], 'boyut': len(d), 'sha': hashlib.sha256(d).hexdigest(), 'url': a['browser_download_url'], 'resim': '', 'surum': n, 'tarih': time.strftime('%Y-%m-%d'), 'indirme': eski['indirme'] if eski else 0, 'onceki': eski['indirme'] if eski else 0, 'sifre': b.get('sifre', '') if eski else b.get('yeniSifre', ''), 'yayin': y['id'], 'gonderen': b.get('gonderen', '') or (eski or {}).get('gonderen', ''), 'konu': b.get('konu', 0) or (eski or {}).get('konu', 0)}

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
    return hazirla2(r['bilgi'], d, ek_indir(r, 'resim', 8 << 20))


def hazirla2(b, d, i):
    for k, n in (('ad', 24), ('yapan', 24), ('aciklama', 300), ('kaynak', 200)): b[k] = duz(b.get(k), n)
    if not Ad.ad_gecerli(b['ad']): raise glb.Red('Mod adı 2-24 harf olmalı; harf, rakam, boşluk ve tire kullan.')
    b['yapan'] = b['yapan'] or 'Adsız'
    if Ad.kufur(b['ad'], b['yapan'], b['aciklama'], b['kaynak']): raise glb.Red('Ad ya da açıklamada uygunsuz kelime var.')
    d = glb.temizle(denetle(glb.temizle(d)))
    if i:
        try: i = resim(i)
        except Exception: raise glb.Red('Resim açılamadı. JPG ya da PNG gönder.')
    return d, i


def biri(r):
    b = r['bilgi']
    try:
        d, i = hazirla(r)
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


# ---------------------------------------------------------------- silme onayi
def silme_yaz(no, deger):
    def yaz(L):
        m = next((x for x in L['modlar'] if x['id'] == no), None)
        if not m: return False
        if deger: m['silme'] = deger
        else: m.pop('silme', None)
        return True
    return degistir('Silme %s: %s' % (deger or 'temizlendi', no), yaz)


def silme_iste(m):
    """Silme hemen yapilmaz: depo sahibine issue acilir (GitHub e-posta yollar), onay beklenir."""
    if m.get('silme') == 'bekliyor': return
    silme_yaz(m['id'], 'bekliyor')
    konu_ac('Silme onayı: ' + m['ad'], '@%s bir modun silinmesi isteniyor. Onaylıyor musun?\n\n- Mod: **%s**\n- Yapan: %s\n\nSilmek için bu yazının altına **onay**, modu tutmak için **red** yaz (e-postayı yanıtlayarak da olur).\n\n<!-- mod:%s -->\n<!-- silme -->' % (SAHIP, kacis(m['ad']), kacis(m['yapan']), m['id']), 'silme')


# ---------------------------------------------------------------- GitHub formu
def zip_ac(d):
    try: z = zipfile.ZipFile(io.BytesIO(d)); l = z.infolist()
    except zipfile.BadZipFile: raise glb.Red('Zip dosyası açılamadı.')
    if len(l) > 50: raise glb.Red('Zip içinde çok fazla dosya var.')
    def al(kosul, sinir):
        x = next((x for x in l if not x.is_dir() and kosul(x.filename.rsplit('/', 1)[-1].lower())), None)
        if not x: return None, ''
        if x.file_size > sinir: raise glb.Red('Zip içindeki dosya çok büyük.')
        try:
            with z.open(x) as f: v = f.read(sinir + 1)
        except (zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError, EOFError): raise glb.Red('Zip dosyası bozuk ya da şifreli.')
        if len(v) > sinir: raise glb.Red('Zip içindeki dosya çok büyük.')
        return v, x.filename.rsplit('/', 1)[-1]
    m, ad = al(lambda a: a.endswith(('.cybem', '.glb')), ENCOK)
    if not m: raise glb.Red('Zip içinde .cybem dosyası yok.')
    j, _ = al(lambda a: a == 'bilgi.json', 20000); i, _ = al(lambda a: a.endswith(('.jpg', '.jpeg', '.png', '.webp')), 8 << 20)
    try: b = json.loads(j.decode('utf8')) if j else {}
    except ValueError: b = {}
    return m, i, b if isinstance(b, dict) else {}, ad.rsplit('.', 1)[0]


def konu():
    k = json.load(open(os.environ['GITHUB_EVENT_PATH'], encoding='utf8'))['issue']; no, kim, metin = k['number'], k['user']['login'], k.get('body') or ''
    if not re.match(r'\s*mod\s*:', k['title'], re.I): return

    def de(m): iste('/issues/%d/comments' % no, 'POST', {'body': m}); iste('/issues/%d' % no, 'PATCH', {'state': 'closed'})
    try:
        g = re.search(r'https://github\.com/(?:user-attachments/files/\d+|%s/files/\d+)/[\w.%%\-]+\.zip' % re.escape(REPO), metin)
        if not g: raise glb.Red('Zip dosyası eklenmemiş. Yeniden gönderirken yazının içinde dosyanın adı görünene kadar bekle.')
        if kim != SAHIP:
            gun = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 86400)); say = [x for x in iste('/issues?state=all&per_page=100&since=%s&creator=%s' % (gun, urllib.parse.quote(kim))) if x['created_at'] >= gun and re.match(r'\s*mod\s*:', x['title'], re.I)]
            if len(say) > 5: raise glb.Red('Günde en çok 5 mod gönderebilirsin. Yarın yine dene.')
        with urllib.request.urlopen(urllib.request.Request(g.group(0), headers={'User-Agent': 'ceyobeam-modlar'}), timeout=300) as r: z = r.read(ENCOK + 1)
        if len(z) > ENCOK: raise glb.Red('Dosya çok büyük.')
        d, i, b, dosya = zip_ac(z); b = {x: str(b.get(x) or '') for x in ('ad', 'yapan', 'aciklama', 'kaynak', 'guncelle')}
        b['ad'] = b['ad'] or re.sub(r'[^\w \-()]', ' ', re.sub(r'^\s*mod\s*:', '', k['title'], flags=re.I)).strip()[:24] or dosya[:24]; b['yapan'] = b['yapan'] or kim; b['gonderen'] = kim; b['konu'] = no
        d, i = hazirla2(b, d, i); eski = next((m for m in liste()['modlar'] if m['ad'].lower() == b['ad'].lower() and m.get('gonderen') == kim), None) if b['guncelle'] else None      # var olan isim ancak sahibi 'guncelle' derse degisir
        if eski: b['mod'] = eski['id']; b['sifre'] = eski['sifre']
        n = yayinla({'bilgi': b, 'tag_name': 'gelen-k%d' % no}, d, i)
        de('**%s** yayında! Oyunda MODLAR > MOD İNDİR listesinde çıkar, görünmesi 5 dakikayı bulabilir.\n\nSitedeki sayfası: https://%s.github.io/%s/#/mod/%s\n\nSilmek için buraya `sil` yaz. Güncellemek için sitede "Modumu güncelle ya da sil" bölümüne gir.' % (kacis(b['ad']), SAHIP, REPO.split('/')[1], n))
    except glb.Red as e: de('Yayınlanamadı: %s\n\nDüzeltip siteden yeniden gönderebilirsin.' % kacis(str(e)))


# ---------------------------------------------------------------- sahibin komutlari
def komut():
    o = json.load(open(os.environ['GITHUB_EVENT_PATH'], encoding='utf8')); k = o['issue']; y = o['comment']
    if 'pull_request' in k or y['user']['login'] not in (SAHIP, k['user']['login']): return
    s = Ad.sade(y['body'].split('\n')[0]).strip() if not re.match(r'\s*sil\s+\S', y['body'], re.I) else 'sil'; bot = k['user']['login'] == 'github-actions[bot]'; metin = k.get('body') or ''; no = k['number']

    def de(m, kapat=False):
        iste('/issues/%d/comments' % no, 'POST', {'body': m})
        if kapat: iste('/issues/%d' % no, 'PATCH', {'state': 'closed'})
    m = next((x for x in liste()['modlar'] if x.get('konu') == no), None)
    if s == 'sil' and m and y['user']['login'] == SAHIP: return de('Silindi: ' + kacis(m['ad']) if mod_sil(m['id']) else 'Mod zaten yok.', True)
    if s == 'sil' and m and y['user']['login'] == m.get('gonderen'): silme_iste(m); return de('Silme isteği site sahibine gönderildi. Onaylanınca silinecek.')
    if y['user']['login'] != SAHIP: return      # bundan sonrasi yalniz depo sahibinin
    mo = re.search(r'<!-- mod:([a-z0-9-]+) -->', metin) if bot else None; ist = re.match(r'\s*sil\s+(\S.*)', y['body'], re.I)
    if s == 'liste':
        L = liste()['modlar']; return de('\n'.join('- **%s** (%s), yapan: %s. Silmek için: `sil %s`' % (kacis(m['ad']), m['id'], kacis(m['yapan']), m['id']) for m in L[:100]) or 'Henüz mod yok.')
    if ist:
        a = ist.group(1).strip().strip('`').lower(); m = next((x for x in liste()['modlar'] if x['id'] == a or x['ad'].lower() == a), None)
        return de('Silindi: ' + kacis(m['ad']) if m and mod_sil(m['id']) else 'Bu isimde mod bulamadım. Listeyi görmek için `liste` yaz.')
    if mo and '<!-- silme -->' in metin:
        if s in ('onay', 'onayla', 'evet', 'sil'): return de('Onaylandı, mod silindi.' if mod_sil(mo.group(1)) else 'Mod zaten yok.', True)
        if s in ('red', 'reddet', 'hayir', 'tamam', 'kapat'): silme_yaz(mo.group(1), 'red'); return de('Reddedildi, mod duruyor.', True)
        return de('**onay** ya da **red** yaz.')
    if s == 'sil' and mo: return de('Mod silindi.' if mod_sil(mo.group(1)) else 'Mod zaten yok.', True)
    if s in ('tamam', 'kapat') and bot: return de('Kapattım, mod duruyor.', True)


def olay():
    o = json.load(open(os.environ['GITHUB_EVENT_PATH'], encoding='utf8')); p = o.get('client_payload', {}); m = next((x for x in liste()['modlar'] if x['id'] == p.get('mod')), None)
    if not m: return print('mod yok')
    if o['action'] == 'sil':
        if p.get('sifre') == m['sifre'] and m['sifre']: silme_iste(m)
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


if __name__ == '__main__': {'isle': isle, 'konu': konu, 'komut': komut, 'olay': olay, 'bakim': bakim, 'yayin': yayin}[sys.argv[1]]()
