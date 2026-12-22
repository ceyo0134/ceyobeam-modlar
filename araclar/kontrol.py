#!/usr/bin/env python3
"""Ceyobeam mod denetimi:  python kontrol.py araba.cybem [motor.wav [devir]]
Basit isim hatalarini duzeltir ve dosyayi yeniden yazar. HATA yazarsa oyun dosyayi acmaz."""
import json, math, os, re, struct, sys, wave

ES = [('ayna', 'ayna aynasi mirror'), ('ic_mekan', 'icmekan interior'), ('far', 'far fari headlight'), ('stop', 'stop stopu taillight'), ('cam', 'cam cami glass window windshield'),
      ('kaput', 'kaput kaputu hood bonnet'), ('bagaj', 'bagaj bagaji trunk'), ('tampon', 'tampon tamponu bumper'), ('kapi', 'kapi kapisi door'), ('camurluk', 'camurluk camurlugu fender'),
      ('teker', 'teker tekerlek tekeri wheel lastik tire tyre jant'), ('fren', 'fren freni kaliper brake caliper'), ('motor', 'motor motoru engine'), ('govde', 'govde govdesi body kasa sasi chassis')]
ES = [(a, b.split()) for a, b in ES]
TEKER = ['teker_sol_on', 'teker_sag_on', 'teker_sol_arka', 'teker_sag_arka']
TR = str.maketrans('ıİIşŞçÇğĞüÜöÖâîû', 'iiissccgguuooaiu')
hata, uyari, duzelt = [], [], []


def sade(s):
    s = re.sub(r'(?<=[a-zçğıöşü0-9])(?=[A-ZÇĞİÖŞÜ])', '_', s or '').replace('\u0307', '')
    return '_'.join(re.findall(r'[a-z0-9]+', s.translate(TR).lower()))


def coz(ad):
    """Bilinen parca adini dondurur; taninmiyorsa None, eksikse (None, neden)."""
    tur = 99; yan = yer = ''
    for t in sade(ad).replace('ic_mekan', 'icmekan').split('_'):
        t = t.rstrip('0123456789')
        if t in ('sol', 'left'): yan = 'sol'
        elif t in ('sag', 'right'): yan = 'sag'
        elif t in ('on', 'front'): yer = 'on'
        elif t in ('arka', 'rear', 'back'): yer = 'arka'
        elif t:
            for i, (_, l) in enumerate(ES):
                if t in l:
                    tur = min(tur, i)
                    if t == 'windshield' and not yer: yer = 'on'
    if tur == 99: return None
    k = ES[tur][0]
    if k in ('ic_mekan', 'kaput', 'bagaj', 'motor', 'govde'): return k
    if k in ('far', 'stop'): return k + '_' + yan if yan else k
    if k == 'ayna': return 'ayna_' + yan if yan else None
    if k == 'tampon': return 'tampon_' + yer if yer else None
    if k == 'camurluk': return 'govde' if yer == 'arka' else 'camurluk_' + yan if yan else None
    if k == 'cam': return '_'.join(['cam', yan, yer or 'on']) if yan else 'cam_' + yer if yer else 'cam'
    if k == 'kapi': return 'kapi_%s_%s' % (yan, yer or 'on') if yan else None
    return '%s_%s_%s' % (k, yan, yer) if yan and yer else None


def carp(a, b): return [sum(a[k * 4 + r] * b[s * 4 + k] for k in range(4)) for s in range(4) for r in range(4)]


def matris(n):
    if 'matrix' in n: return n['matrix']
    t = n.get('translation', [0, 0, 0]); x, y, z, w = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
    return [(1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y + z * w) * s[0], 2 * (x * z - y * w) * s[0], 0, 2 * (x * y - z * w) * s[1], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z + x * w) * s[1], 0,
            2 * (x * z + y * w) * s[2], 2 * (y * z - x * w) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0, t[0], t[1], t[2], 1]


def ses_oku(yol):
    try:
        with wave.open(yol, 'rb') as w: k, b, hz, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    except (wave.Error, EOFError): return hata.append('Ses 16 bit PCM WAV degil. Ornek: ffmpeg -i ses.mp3 -t 30 -ac 1 -ar 32000 -c:a pcm_s16le motor.wav')
    if b != 2 or not 8000 <= hz <= 192000 or k > 8: return hata.append('Ses 16 bit PCM WAV olmali (simdi %d bit, %d Hz).' % (b * 8, hz))
    if n < hz // 2: return hata.append('Ses cok kisa: en az yarim saniye olmali.')
    if n > hz * 60: return hata.append('Ses cok uzun: 60 saniyeyi gecmesin, 5-15 saniye yeter.')
    d = open(yol, 'rb').read(); print('Motor sesi: %.1f sn, %d Hz' % (n / hz, hz)); return d


def olcu(ort, kutu, yon, ag, g, bn):
    """Boy, teker boyu, tekerin duz durup durmadigi."""
    j0 = 0 if abs(yon[0]) > abs(yon[2]) else 2; e = 2 - j0; iz = (abs(ort[TEKER[0]][e] - ort[TEKER[1]][e]) + abs(ort[TEKER[2]][e] - ort[TEKER[3]][e])) / 2
    if not 1.0 < iz < 2.4: hata.append('Araba gercek boyunda degil: sag-sol teker arasi %.2f m (gercekte 1.2-2.1). Araba oyunda ziplar. bol.py kullan ya da butun modeli %.3g ile olcekle.' % (iz, 1.6 / max(iz, 1e-9)))
    r = {t: (kutu[t][1][1] - kutu[t][0][1]) / 2 for t in TEKER}
    for a, b in ((0, 1), (2, 3)):
        a, b = TEKER[a], TEKER[b]
        if abs(r[a] - r[b]) > .06 * max(r[a], r[b]): hata.append('%s ile %s ayni boyda degil (%.2f / %.2f m): birine fazla parca karismis ya da biri eksik.' % (a, b, r[a], r[b]))
        if abs(ort[a][1] - ort[b][1]) > .08 * r[a] or abs(ort[a][j0] - ort[b][j0]) > .25 * r[a]: hata.append('%s ile %s karsilikli durmuyor: teker yeri kaymis.' % (a, b))
    alt = [kutu[t][0][1] for t in TEKER]
    if max(alt) - min(alt) > .22 * max(r.values()): hata.append('Tekerlerin altlari ayni yukseklikte degil: araba yamuk durur.')
    for t in TEKER:
        n = 0.; s = [0.] * 3; k = [[0.] * 3 for _ in range(3)]
        for p, a, m, pr in ag:
            if p != t or 'bufferView' not in a or a['componentType'] != 5126: continue
            v = g['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0) or 12; Q = []
            for i in range(a['count']): q = struct.unpack_from('<3f', bn, o + i * st); Q.append([m[j] * q[0] + m[4 + j] * q[1] + m[8 + j] * q[2] + m[12 + j] - ort[t][j] for j in range(3)])
            if 'indices' in pr: x = g['accessors'][pr['indices']]; f = {5121: 'B', 5123: 'H', 5125: 'I'}[x['componentType']]; I = struct.unpack_from('<%d%s' % (x['count'], f), bn, g['bufferViews'][x['bufferView']].get('byteOffset', 0) + x.get('byteOffset', 0))
            else: I = range(len(Q))
            for i in range(0, len(I) - 2, 3):                       # ucgen alaniyla agirlikli: simetrik tekerde egim tam cikar
                A, B, D = Q[I[i]], Q[I[i + 1]], Q[I[i + 2]]; w = [(A[j] + B[j] + D[j]) / 3 for j in range(3)]
                if math.hypot(*w) < .8 * r[t]: continue
                u, z = [B[j] - A[j] for j in range(3)], [D[j] - A[j] for j in range(3)]; al = math.hypot(u[1] * z[2] - u[2] * z[1], u[2] * z[0] - u[0] * z[2], u[0] * z[1] - u[1] * z[0]); n += al
                for x in range(3):
                    s[x] += w[x] * al
                    for y in range(3): k[x][y] += w[x] * w[y] * al
        if n < 1e-9: continue
        C = [[k[x][y] / n - s[x] * s[y] / n / n for y in range(3)] for x in range(3)]
        for d, ne in ((j0, 'saga sola donuk (direksiyon kirik cizilmis)'), (1, 'yana yatik')):
            aci = abs(math.degrees(.5 * math.atan2(2 * C[e][d], C[d][d] - C[e][e])))
            if aci > 5: hata.append('%s %s, %.0f derece. Teker tam duz durmali. bol.py bunu kendisi duzeltir.' % (t, ne, aci))


def denetle(yol, ses=None, devir=None, eksik_tamam=False):
    d = open(yol, 'rb').read()
    if d[:2] == b'PK': return hata.append('Bu bir zip. Icindeki .cybem dosyasini ver.')
    if d[:4] != b'glTF' or struct.unpack_from('<I', d, 4)[0] != 2: return hata.append('Dosyanin ici GLB (glTF 2.0) degil. GLB olarak kaydet, uzantisini .cybem yap.')
    o, js, bn = 12, None, b''
    while o + 8 <= len(d):
        n, t = struct.unpack_from('<I4s', d, o); o += 8
        if o + n > len(d): return hata.append('Dosya yarim kalmis.')
        if t == b'JSON': js = d[o:o + n]
        elif t == b'BIN\0' and not bn: bn = d[o:o + n]
        o += n
    if js is None or not bn: return hata.append('Model verisi yok (butun veriler GLB icinde olmali).')
    g = json.loads(js.decode('utf8')); degisti = False
    ek = ' '.join(g.get('extensionsRequired', []))
    if 'draco' in ek or 'meshopt' in ek: hata.append('Sikistirilmis (%s). Sikistirmasiz kaydet.' % ek)
    if 'basisu' in ek or 'webp' in ek or 'avif' in ek: hata.append('Dokular PNG ya da JPG olmali (%s).' % ek)
    if any('uri' in b for b in g.get('buffers', [])): hata.append('Model verisi baska dosyada. Hepsi tek GLB icinde olsun.')
    if any('bufferView' not in i and not i.get('uri', '').startswith('data:') for i in g.get('images', [])): hata.append('Doku dosyanin icinde degil. Dokulari GLB icine gom.')
    nodes, meshes, acc = g.get('nodes', []), g.get('meshes', []), g.get('accessors', [])
    kutu, ucgen, gorulen, tanimsiz, ag = {}, 0, set(), [], []

    def gez(i, ust, parca):
        nonlocal ucgen, degisti
        n = nodes[i]; m = carp(ust, matris(n)); ad = n.get('name', '')
        k = None if parca in TEKER else coz(ad)
        if k is None and 'mesh' in n and parca is None: k = coz(meshes[n['mesh']].get('name', ''))
        if k:
            parca = k
            if ad != k: duzelt.append('%r -> %s' % (ad, k)); n['name'] = k; degisti = True
        if 'mesh' in n:
            if parca is None: tanimsiz.append(ad or '(adsiz)')
            p = parca or 'govde'; gorulen.add(p); b = kutu.setdefault(p, [[1e18] * 3, [-1e18] * 3])
            for pr in meshes[n['mesh']].get('primitives', []):
                a = acc[pr['attributes']['POSITION']]; ucgen += (acc[pr['indices']]['count'] if 'indices' in pr else a['count']) // 3
                ag.append((p, a, m, pr))
                if 'KHR_draco_mesh_compression' in pr.get('extensions', {}): hata.append('Sikistirilmis model (Draco). Sikistirmasiz kaydet.')
                lo, hi = a.get('min'), a.get('max')
                if not lo or not hi: continue
                for c in range(8):
                    q = [(hi if c >> j & 1 else lo)[j] for j in range(3)]
                    for j in range(3):
                        v = m[j] * q[0] + m[4 + j] * q[1] + m[8 + j] * q[2] + m[12 + j]; b[0][j] = min(b[0][j], v); b[1][j] = max(b[1][j], v)
        for c in n.get('children', []): gez(c, m, parca)

    sc = g.get('scenes', []); kok = sc[min(g.get('scene', 0), len(sc) - 1)].get('nodes', []) if sc else []
    if not kok: kok = sorted(set(range(len(nodes))) - {c for n in nodes for c in n.get('children', [])})
    for i in kok: gez(i, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], None)
    for p in ['govde'] + TEKER:
        if p not in gorulen: hata.append('Eksik parca: ' + p)
    if tanimsiz: uyari.append('Taninmayan %d parca govdeye sayilacak: %s' % (len(tanimsiz), ', '.join(tanimsiz[:6])))
    if ucgen > 400000: hata.append('%d ucgen: cok agir, 150 binin altina dusur.' % ucgen)
    elif ucgen > 150000: uyari.append('%d ucgen: agir, telefonda yavaslatabilir. Hedef 150 bin.' % ucgen)
    if len(d) > 100 << 20: hata.append('Dosya 100 MB sinirini geciyor.')
    if all(t in kutu for t in TEKER):
        m = {t: [(a + b) / 2 for a, b in zip(*kutu[t])] for t in TEKER}; b = {t: [h - l for l, h in zip(*kutu[t])] for t in TEKER}
        on = [(m[TEKER[0]][j] + m[TEKER[1]][j]) / 2 for j in range(3)]; ar = [(m[TEKER[2]][j] + m[TEKER[3]][j]) / 2 for j in range(3)]; f = [on[j] - ar[j] for j in range(3)]
        if abs(f[1]) > max(abs(f[0]), abs(f[2])): hata.append('Model dik duruyor: yukarisi +Y, onu +Z olmali.')
        elif f[2] < abs(f[0]): uyari.append('Arabanin onu +Z degil (oyun cevirir ama sen duzeltsen daha iyi).')
        ding = max(abs(x) for x in f)
        if not 1.6 < ding < 7: uyari.append('Dingil arasi %.2f: birim metre gorunmuyor (oyun olceklendirir).' % ding)
        ileri = max(range(3), key=lambda j: abs(f[j]))
        for t in TEKER:
            y, z, x = b[t][1], b[t][ileri], b[t][0 if ileri == 2 else 2]
            if max(y, z) > min(y, z) * 1.45 or x > max(y, z) * 1.6: hata.append(t + ' yuvarlak degil: icinde tekerden baska parca var ya da iki teker birlesik.')
        # surucunun solu: yukari x ileri
        k = (f[2] > 0) - (f[2] < 0) if ileri == 2 else (f[0] < 0) - (f[0] > 0); e = 2 - ileri
        if ileri != 1:
            s = [(m[TEKER[i]][e] - m[TEKER[i + 1]][e]) * k for i in (0, 2)]
            if s[0] * s[1] <= 0: hata.append('Teker isimleri karismis: sol ve sag tekerler dogru yerde degil.')
            elif s[0] < 0: uyari.append('Sol ve sag ters gorunuyor (oyun duzeltir).')
    # yarim is birakma denetimleri
    bek = [p for p in ('kaput', 'bagaj', 'tampon_on', 'tampon_arka', 'kapi_sol_on', 'kapi_sag_on', 'cam_on') if p not in gorulen]
    if len(bek) >= 3 and not eksik_tamam: hata.append('Araba bolunmemis, su parcalar ayri degil: %s. bol.py kullan. (Arabada gercekten yoksa --eksik-tamam)' % ', '.join(bek))
    if all(t in kutu for t in TEKER) and not any('Sikistirilmis' in h for h in hata):
        ort = {p: [(x + y) / 2 for x, y in zip(*kutu[p])] for p in kutu}; o0 = [sum(ort[t][j] for t in TEKER) / 4 for j in range(3)]; yon = [(ort[TEKER[0]][j] + ort[TEKER[1]][j] - ort[TEKER[2]][j] - ort[TEKER[3]][j]) / 2 for j in range(3)]
        def yer(p): return sum((ort[p][j] - o0[j]) * yon[j] for j in range(3))
        t = [yer(p) for p in ort if p in ('kaput', 'tampon_on', 'cam_on') or p.startswith('far')] + [-yer(p) for p in ort if p in ('bagaj', 'tampon_arka') or p.startswith('stop')]
        if t and sum(x < 0 for x in t) > len(t) / 2: hata.append('Araba TERS: on parcalar arka tekerlerin tarafinda. bol.py icin --on yonunu degistir ya da on/arka isimlerini duzelt.')
        olcu(ort, kutu, yon, ag, g, bn)
        j0 = max((0, 2), key=lambda j: abs(yon[j])); e = 2 - j0; adet = dict.fromkeys(TEKER, 0); disa = dict.fromkeys(TEKER, 0)
        for p, a, m, _ in ag:
            if p.startswith('fren') or p == 'ic_mekan' or 'bufferView' not in a or a['componentType'] != 5126: continue
            v = g['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride', 0) or 12
            if p in adet: adet[p] += a['count']; continue
            for i in range(a['count']):
                q = struct.unpack_from('<3f', bn, o + i * s); w = [m[j] * q[0] + m[4 + j] * q[1] + m[8 + j] * q[2] + m[12 + j] for j in range(3)]
                for t in TEKER:
                    lo, hi = kutu[t]
                    if lo[e] <= w[e] <= hi[e] and (w[e] - ort[t][e]) * (ort[t][e] - o0[e]) >= 0:
                        if math.hypot(w[1] - ort[t][1], w[j0] - ort[t][j0]) < .37 * (hi[1] - lo[1]): disa[t] += 1
        for t in TEKER:
            if disa[t] > max(40, .3 * adet[t]): hata.append(t + ' yarim: jant (ya da lastik) baska parcada kalmis. Lastik ve jant birlikte %s olmali. bol.py kullan.' % t)
    if ses:
        w = ses_oku(ses)
        if w:
            asx = g.setdefault('asset', {}).setdefault('extras', {}); es = asx.get('ceyobeam_ses'); vw = g.setdefault('bufferViews', [])
            bn += b'\0' * (-len(bn) % 4); v = {'buffer': 0, 'byteOffset': len(bn), 'byteLength': len(w)}; bn += w
            if es and 0 <= es.get('bufferView', -1) < len(vw):      # eski sesi dosyadan cikar
                o0, n0 = vw[es['bufferView']].get('byteOffset', 0), vw[es['bufferView']]['byteLength']; n0 += -n0 % 4
                bn = bn[:o0] + bn[o0 + n0:]
                for x in vw + [v]:
                    if x.get('byteOffset', 0) > o0: x['byteOffset'] -= n0
                vw[es['bufferView']] = v; no = es['bufferView']
            else: vw.append(v); no = len(vw) - 1
            bn += b'\0' * (-len(bn) % 4); g['buffers'][0]['byteLength'] = len(bn); asx['ceyobeam_ses'] = {'bufferView': no, 'devir': devir or 3000}; degisti = True; duzelt.append('motor sesi dosyaya gomuldu')
    ex = g.setdefault('asset', {}).setdefault('extras', {})
    if 'ceyobeam' not in ex:
        ay = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ayarlar.json')
        if os.path.exists(ay): ex['ceyobeam'] = json.load(open(ay, encoding='utf8')); degisti = True; duzelt.append('ayarlar.json dosyaya yazildi')
        else: uyari.append('Ayarlar yok (asset.extras.ceyobeam).')
    print('Parcalar: ' + ', '.join(sorted(gorulen))); print('Ucgen: %d' % ucgen)
    cik = yol if yol.lower().endswith('.cybem') else os.path.splitext(yol)[0] + '.cybem'
    if degisti or cik != yol:
        j = json.dumps(g, ensure_ascii=False, separators=(',', ':')).encode('utf8'); j += b' ' * (-len(j) % 4); bn += b'\0' * (-len(bn) % 4)
        with open(cik, 'wb') as fo: fo.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(bn)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(bn), b'BIN\0') + bn)
        print('Yazildi: ' + cik)


def sonuc():
    for x in duzelt: print('DUZELTILDI: ' + x)
    for x in uyari: print('UYARI: ' + x)
    for x in hata: print('HATA: ' + x)
    print('SONUC: ' + ('HATA VAR, duzelt ve tekrar calistir' if hata else 'TAMAM')); return 1 if hata else 0


if __name__ == '__main__':
    et = '--eksik-tamam' in sys.argv; sys.argv = [x for x in sys.argv if x != '--eksik-tamam']
    if len(sys.argv) < 2: sys.exit('kullanim: python kontrol.py araba.cybem [motor.wav [devir]]')
    try: denetle(sys.argv[1], *sys.argv[2:3], devir=float(sys.argv[3]) if len(sys.argv) > 3 else None, eksik_tamam=et)
    except (OSError, KeyError, IndexError, ValueError, struct.error) as e: hata.append('Dosya bozuk: %r' % e)
    sys.exit(sonuc())
