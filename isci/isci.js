// Ceyobeam mod gonderme aracisi (Cloudflare Workers). GitHub anahtari yalnizca burada durur, siteye gitmez.
const GUNLUK = 5, HERKES = 300, ENCOK = 100 * 1024 * 1024, RESIM = 8 * 1024 * 1024, ZORLUK = 17;
const enc = new TextEncoder();
const b64 = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
const sha = async s => hex(await crypto.subtle.digest('SHA-256', enc.encode(s)));
class Hata extends Error { constructor(m, k = 400) { super(m); this.kod = k; } }

async function imza(env, s) { const k = await crypto.subtle.importKey('raw', enc.encode('ceyobeam|' + env.GH), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']); return b64(await crypto.subtle.sign('HMAC', k, enc.encode(s))); }
function esit(a, b) { if (a.length !== b.length) return false; let f = 0; for (let i = 0; i < a.length; i++) f |= a.charCodeAt(i) ^ b.charCodeAt(i); return f === 0; }
async function biletYap(env, o) { const g = b64(enc.encode(JSON.stringify(o))); return g + '.' + await imza(env, 'bilet' + g); }
async function biletAc(env, s) {
  const [g, i] = String(s || '').split('.'); if (!g || !i || !esit(i, await imza(env, 'bilet' + g))) throw new Hata('Gönderme bileti geçersiz. Sayfayı yenile.', 403);
  const o = JSON.parse(atob(g.replace(/-/g, '+').replace(/_/g, '/'))); if (o.son < Date.now()) throw new Hata('Süre doldu, baştan gönder.', 403); return o;
}
async function gh(env, yol, o = {}) {
  const r = await fetch((yol.startsWith('http') ? '' : env.API + '/repos/' + env.REPO) + yol, { ...o, headers: { Authorization: 'Bearer ' + env.GH, Accept: 'application/vnd.github+json', 'User-Agent': 'ceyobeam-modlar', ...(o.headers || {}) } });
  if (!r.ok) { console.log('github', r.status, yol.split('?')[0]); throw new Hata('Depo şu an cevap vermiyor, biraz sonra dene.', 502); } return r.status === 204 ? null : r.json();
}
async function kisi(env, req, ne, sinir) {
  const g = new Date().toISOString().slice(0, 10), ip = req.headers.get('CF-Connecting-IP') || '?', a = ne + ':' + g + ':' + (await imza(env, ip + g)).slice(0, 22), t = ne + ':' + g + ':herkes';
  const [n, h] = await Promise.all([env.KV.get(a), env.KV.get(t)]); if (+n >= sinir) throw new Hata('Bugünlük sınıra ulaştın (' + sinir + '). Yarın yine dene.', 429); if (+h >= HERKES) throw new Hata('Bugün çok mod geldi, yarın yine dene.', 429);
  await Promise.all([env.KV.put(a, String(+n + 1), { expirationTtl: 172800 }), env.KV.put(t, String(+h + 1), { expirationTtl: 172800 })]);
}
// robot denetimi: tarayici kucuk bir hesap yapar; ayni cevap ikinci kez kullanilamaz
async function robot(env, p) {
  const { soru, cevap } = p || {}; const [z, r, i] = String(soru || '').split('.'); if (!i || !esit(i, await imza(env, 'soru' + z + '.' + r)) || Date.now() - +z > 7200e3) throw new Hata('Robot denetimi eskidi, sayfayı yenile.', 403);
  const h = new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(soru + ':' + cevap))); if (((h[0] << 16 | h[1] << 8 | h[2]) >>> 0) >> (24 - ZORLUK)) throw new Hata('Robot denetimi geçilemedi.', 403);
  if (await env.KV.get('r:' + r)) throw new Hata('Robot denetimi eskidi, sayfayı yenile.', 403); await env.KV.put('r:' + r, '1', { expirationTtl: 7300 });
}
const yazi = (s, n) => String(s ?? '').replace(/[\x00-\x1f\x7f<>`]/g, ' ').trim().slice(0, n);
async function liste(env) { const r = await fetch(env.SITE + 'liste.json?' + Math.floor(Date.now() / 60000)); if (!r.ok) throw new Hata('Liste okunamadı.', 502); return (await r.json()).modlar; }
async function sahibi(env, id, sifre) { const m = (await liste(env)).find(x => x.id === id); if (!m || !m.sifre || !esit(m.sifre, await ozet(String(sifre || '')))) throw new Hata('Mod bulunamadı ya da şifre yanlış.', 403); return m; }
function sifreYap() { const A = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', b = crypto.getRandomValues(new Uint8Array(16)); return [...b].map(x => A[x & 31]).join('').replace(/(.{4})(?=.)/g, '$1-'); }
const ozet = s => sha('kayit:' + s.toUpperCase().replace(/[^A-Z0-9]/g, ''));

async function basla(env, req) {
  const p = await req.json(); const ad = yazi(p.ad, 40), boyut = +p.boyut; if (!/^[\p{L}\p{N}_ \-()]{2,24}$/u.test(ad)) throw new Hata('Mod adı 2-24 harf olmalı; harf, rakam, boşluk ve tire kullan.');
  if (!(boyut > 1000 && boyut <= ENCOK)) throw new Hata('Mod dosyası en çok 100 MB olabilir.'); if (p.hak !== true) throw new Hata('Paylaşma hakkın olduğunu onaylamalısın.');
  let sifre = null, eski = null; await robot(env, p.robot); await kisi(env, req, 'g', GUNLUK);
  if (p.mod) { eski = await sahibi(env, String(p.mod), p.sifre); } else { if ((await liste(env)).some(m => m.ad.toLowerCase() === ad.toLowerCase())) throw new Hata('Bu isimde bir mod zaten var. Başka isim ver.'); sifre = sifreYap(); }
  const kimlik = hex(crypto.getRandomValues(new Uint8Array(8))), b = { ad, yapan: yazi(p.yapan, 24), aciklama: yazi(p.aciklama, 300), kaynak: yazi(p.kaynak, 200), durum: 'yukleniyor', mesaj: '' }; if (eski) { b.mod = eski.id; b.sifre = eski.sifre; } else b.yeniSifre = await ozet(sifre);
  const r = await gh(env, '/releases', { method: 'POST', body: JSON.stringify({ tag_name: 'gelen-' + kimlik, name: 'Gelen: ' + ad, body: JSON.stringify(b), draft: true }) });
  return { bilet: await biletYap(env, { r: r.id, son: Date.now() + 7 * 864e5, yuk: Date.now() + 36e5 }), sifre };
}
async function dosya(env, req, tur) {
  const t = await biletAc(env, req.headers.get('X-Bilet')), n = +req.headers.get('Content-Length'), enc_ = tur === 'mod' ? ENCOK : RESIM; if (t.yuk < Date.now()) throw new Hata('Süre doldu, baştan gönder.', 403); if (!(n > 0 && n <= enc_)) throw new Hata('Dosya çok büyük.', 413);
  const r = await gh(env, '/releases/' + t.r); if (!r.draft || JSON.parse(r.body).durum !== 'yukleniyor') throw new Hata('Bu mod zaten gönderildi.', 409); const ad = tur === 'mod' ? 'mod.cybem' : 'resim';
  for (const a of r.assets) if (a.name === ad) await gh(env, '/releases/assets/' + a.id, { method: 'DELETE' });
  const s = new FixedLengthStream(n); const g = req.body.pipeTo(s.writable); const y = gh(env, env.YUK + '/repos/' + env.REPO + '/releases/' + t.r + '/assets?name=' + ad, { method: 'POST', headers: { 'Content-Type': 'application/octet-stream', 'Content-Length': String(n) }, body: s.readable, duplex: 'half' }); await Promise.all([g, y]); return { tamam: true };
}
async function bitir(env, req) {
  const t = await biletAc(env, req.headers.get('X-Bilet')), r = await gh(env, '/releases/' + t.r), b = JSON.parse(r.body); if (b.durum !== 'yukleniyor') return { durum: b.durum }; if (!r.assets.some(a => a.name === 'mod.cybem' && a.state === 'uploaded')) throw new Hata('Mod dosyası yüklenmemiş.');
  b.durum = 'bekliyor'; b.mesaj = 'Sırada'; await gh(env, '/releases/' + t.r, { method: 'PATCH', body: JSON.stringify({ body: JSON.stringify(b) }) }); await gh(env, '/dispatches', { method: 'POST', body: JSON.stringify({ event_type: 'mod' }) }); return { durum: 'bekliyor' };
}
async function durum(env, req) { const t = await biletAc(env, req.headers.get('X-Bilet')), b = JSON.parse((await gh(env, '/releases/' + t.r)).body); return { durum: b.durum, mesaj: b.mesaj, mod: b.yayin || null, ad: b.ad }; }
async function sil(env, req) { const p = await req.json(); await robot(env, p.robot); await kisi(env, req, 's', 20); const m = await sahibi(env, String(p.mod), p.sifre); await gh(env, '/dispatches', { method: 'POST', body: JSON.stringify({ event_type: 'sil', client_payload: { mod: m.id, sifre: m.sifre } }) }); return { tamam: true }; }
async function sikayet(env, req) { const p = await req.json(); await robot(env, p.robot); await kisi(env, req, 'k', 5); if (!(await liste(env)).some(m => m.id === p.mod)) throw new Hata('Mod bulunamadı.', 404); await gh(env, '/dispatches', { method: 'POST', body: JSON.stringify({ event_type: 'sikayet', client_payload: { mod: String(p.mod), neden: yazi(p.neden, 400) } }) }); return { tamam: true }; }

export default {
  async fetch(req, env) {
    const kaynak = new URL(env.SITE).origin, bas = { 'Access-Control-Allow-Origin': kaynak, 'Access-Control-Allow-Headers': 'Content-Type, X-Bilet', 'Access-Control-Allow-Methods': 'GET, POST, PUT', 'Access-Control-Max-Age': '86400', 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' };
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: bas });
    try {
      const y = req.method + ' ' + new URL(req.url).pathname; let c;
      if (y === 'GET /soru') { const s = Date.now() + '.' + hex(crypto.getRandomValues(new Uint8Array(8))); c = { soru: s + '.' + await imza(env, 'soru' + s), zorluk: ZORLUK }; }
      else if (y === 'POST /basla') c = await basla(env, req); else if (y === 'PUT /dosya/mod') c = await dosya(env, req, 'mod'); else if (y === 'PUT /dosya/resim') c = await dosya(env, req, 'resim'); else if (y === 'POST /bitir') c = await bitir(env, req);
      else if (y === 'GET /durum') c = await durum(env, req); else if (y === 'POST /sil') c = await sil(env, req); else if (y === 'POST /sikayet') c = await sikayet(env, req); else throw new Hata('Böyle bir yer yok.', 404);
      return new Response(JSON.stringify(c), { headers: bas });
    } catch (e) { if (!(e instanceof Hata)) console.log(e.stack || e); return new Response(JSON.stringify({ hata: e instanceof Hata ? e.message : 'Bir sorun çıktı, yeniden dene.' }), { status: e.kod || 500, headers: bas }); }
  }
};
