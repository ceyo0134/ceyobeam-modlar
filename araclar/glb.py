"""Gelen .cybem dosyasini guvenmeden okur: yalnizca model verisi kalir, geri kalan her sey atilir ya da reddedilir."""
import json, struct


class Red(Exception): pass


def oku(d):
    if len(d) < 28 or d[:4] != b'glTF': raise Red('Bu bir .cybem (GLB) dosyası değil.')
    s, n = struct.unpack_from('<II', d, 4)
    if s != 2: raise Red('GLB sürümü 2 olmalı.')
    if n != len(d): raise Red('Dosyanın sonunda modele ait olmayan veri var ya da dosya yarım.')
    o, js, bn = 12, None, None
    while o < n:
        if o + 8 > n: raise Red('Dosya bozuk.')
        u, t = struct.unpack_from('<I4s', d, o); o += 8
        if o + u > n: raise Red('Dosya yarım kalmış.')
        if t == b'JSON' and js is None: js = d[o:o + u]
        elif t == b'BIN\0' and bn is None and js is not None: bn = d[o:o + u]
        else: raise Red('Dosyada modele ait olmayan bölüm var.')
        o += u
    if js is None or not bn: raise Red('Model verisi yok.')
    if len(js) > 24 << 20: raise Red('Model açıklaması çok büyük.')
    try: g = json.loads(js.decode('utf8'))
    except (ValueError, RecursionError): raise Red('Dosya bozuk (JSON okunamadı).')
    if not isinstance(g, dict): raise Red('Dosya bozuk.')
    return g, bn


RESIM = {b'\x89PNG\r\n\x1a\n': 'image/png', b'\xff\xd8\xff': 'image/jpeg'}
IZINLI = {'asset', 'scene', 'scenes', 'nodes', 'meshes', 'accessors', 'bufferViews', 'buffers', 'materials', 'textures', 'images', 'samplers', 'extensionsUsed', 'extensionsRequired'}


def temizle(d):
    """Dogrular ve yalnizca kullanilan veriyi tasiyan yeni bir dosya dondurur."""
    g, bn = oku(d)
    ek = ' '.join(map(str, g.get('extensionsRequired', [])))
    if 'draco' in ek or 'meshopt' in ek: raise Red('Model sıkıştırılmış (%s). Sıkıştırmasız kaydet.' % ek)
    for k in list(g):
        if k not in IZINLI: del g[k]            # animasyon, kamera, deri vb. oyunda kullanilmaz
    b = g.get('buffers', [])
    if len(b) != 1 or 'uri' in b[0]: raise Red('Bütün model verisi tek dosyanın içinde olmalı.')
    vw = g.get('bufferViews', [])

    def gor(i):
        if not isinstance(i, int) or not 0 <= i < len(vw): raise Red('Dosya bozuk (veri numarası).')
        v = vw[i]; o, n = v.get('byteOffset', 0), v.get('byteLength', 0)
        if v.get('buffer', 0) != 0 or not isinstance(o, int) or not isinstance(n, int) or o < 0 or n <= 0 or o + n > len(bn): raise Red('Dosya bozuk (veri sınırı).')
        return bn[o:o + n]

    kul = []                                    # (nesne, anahtar): bufferView numarasi tasiyan yerler
    for a in g.get('accessors', []):
        if 'bufferView' in a: gor(a['bufferView']); kul.append((a, 'bufferView'))
        if 'sparse' in a:
            for k in ('indices', 'values'): gor(a['sparse'][k]['bufferView']); kul.append((a['sparse'][k], 'bufferView'))
        a.pop('extras', None)
    for r in g.get('images', []):
        if 'uri' in r: raise Red('Resimler dosyanın içinde (gömülü) olmalı.')
        v = gor(r.get('bufferView')); tur = next((t for m, t in RESIM.items() if v.startswith(m)), None)
        if not tur: raise Red('Kaplama resimleri PNG ya da JPG olmalı.')
        son = v.rfind(b'IEND') + 8 if tur == 'image/png' else v.rfind(b'\xff\xd9') + 2
        if son < 10 or len(v.rstrip(b'\0')) > son: raise Red('Kaplama resminin içine başka veri eklenmiş.')
        r['mimeType'] = tur; kul.append((r, 'bufferView'))
    for l in ('nodes', 'meshes', 'materials', 'textures', 'samplers', 'scenes', 'images'):
        for x in g.get(l, []): x.pop('extras', None)
    for n in g.get('nodes', []):
        for k in ('skin', 'camera'): n.pop(k, None)
    ex = g.setdefault('asset', {}).get('extras'); ex = ex if isinstance(ex, dict) else {}
    ex = {k: v for k, v in ex.items() if k in ('ceyobeam', 'ceyobeam_ses') and isinstance(v, dict)}; g['asset'] = {'version': '2.0', 'generator': 'ceyobeam-modlar', 'extras': ex}
    if len(json.dumps(ex)) > 20000: raise Red('Ayarlar çok büyük.')
    if 'ceyobeam_ses' in ex:
        v = gor(ex['ceyobeam_ses'].get('bufferView'))
        if v[:4] != b'RIFF' or v[8:12] != b'WAVE': raise Red('Motor sesi WAV olmalı.')
        kul.append((ex['ceyobeam_ses'], 'bufferView'))
    yeni, es, cik = [], {}, bytearray()
    for n, k in kul:
        i = n[k]
        if i not in es:
            v = dict(vw[i]); q = gor(i); cik += b'\0' * (-len(cik) % 4); v['buffer'] = 0; v['byteOffset'] = len(cik); v['byteLength'] = len(q); v.pop('extras', None); v.pop('extensions', None); v.pop('name', None); cik += q; es[i] = len(yeni); yeni.append(v)
        n[k] = es[i]
    g['bufferViews'] = yeni; cik += b'\0' * (-len(cik) % 4); g['buffers'] = [{'byteLength': len(cik)}]
    j = json.dumps(g, ensure_ascii=False, separators=(',', ':')).encode('utf8'); j += b' ' * (-len(j) % 4)
    return struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(cik)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(cik), b'BIN\0') + bytes(cik)
