const S = document.getElementById('sayfa'); let ayar = { araci: '' }, modlar = null, sira = 'yeni', ara = '', tur = 0;
const sayi = n => new Intl.NumberFormat('tr').format(n || 0), mb = b => (b / 1048576).toFixed(b < 10485760 ? 1 : 0).replace('.', ',') + ' MB';
// butun yazilar metin olarak eklenir: modlardan gelen yazi hicbir zaman HTML sayilmaz
function y(ad, oz, ...ic) { const e = document.createElement(ad); for (const k in oz || {}) { const v = oz[k]; if (v == null || v === false) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'c') e.className = v; else e.setAttribute(k, v === true ? '' : v); } for (const i of ic.flat()) if (i != null && i !== false) e.append(i); return e; }
const koy = (...e) => { S.replaceChildren(...e.flat().filter(Boolean)); };
const depo = { al(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, yaz(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch { } } };
async function liste() { if (!modlar) { const r = await fetch('liste.json', { cache: 'no-cache' }); if (!r.ok) throw 0; modlar = (await r.json()).modlar; } return modlar; }
const guvenli = m => /^https:\/\/github\.com\/ceyo0134\/ceyobeam-modlar\/releases\/download\/[\w.\/-]+\.cybem$/.test(m.url) ? m.url : null;
const kare = m => y('div', { c: 'kare' }, m.resim ? y('img', { src: m.resim, alt: m.ad, loading: 'lazy', width: 800, height: 450 }) : y('span', null, m.ad));

async function anasayfa() {
  const l = await liste(), ic = y('div'); const ciz = () => {
    const a = ara.toLocaleLowerCase('tr').trim(), s = l.filter(m => !a || (m.ad + ' ' + m.yapan).toLocaleLowerCase('tr').includes(a)); if (sira === 'cok') s.sort((p, q) => q.indirme - p.indirme); else if (sira === 'ad') s.sort((p, q) => p.ad.localeCompare(q.ad, 'tr')); else s.sort((p, q) => q.tarih.localeCompare(p.tarih));
    ic.replaceChildren(s.length ? y('div', { c: 'liste' }, s.map(m => y('a', { c: 'mod', href: '#/mod/' + m.id }, kare(m), y('div', { c: 'ad' }, m.ad), y('div', { c: 'alt' }, m.yapan + ', ' + sayi(m.indirme) + ' indirme'))))
      : l.length ? y('div', { c: 'bos' }, y('h2', null, 'Bu isimde mod yok'), 'Başka bir isim dene.') : y('div', { c: 'bos' }, y('h2', null, 'Henüz mod yok'), y('p', null, 'İlk modu sen gönder, herkes burada görsün.'), y('a', { c: 'dugme vur', href: '#/gonder' }, 'Mod gönder')));
  };
  const s = y('select', { 'aria-label': 'Sırala', onchange: e => { sira = e.target.value; ciz(); } }, [['yeni', 'En yeni'], ['cok', 'Çok indirilen'], ['ad', 'Ada göre']].map(([v, t]) => y('option', { value: v, selected: v === sira }, t)));
  koy(y('div', { c: 'ust' }, y('h1', null, 'Araba indir, ez, kendininkini paylaş'), y('p', null, 'En kolayı oyunun içinden: MODLAR sayfasında MOD İNDİR\'e bas.')), l.length ? y('div', { c: 'arac' }, y('input', { type: 'search', placeholder: 'Araba ya da yapan ara', 'aria-label': 'Ara', value: ara, oninput: e => { ara = e.target.value; ciz(); } }), s) : null, ic); ciz();
}

async function modSayfa(id) {
  const m = (await liste()).find(x => x.id === id); if (!m) return koy(y('div', { c: 'bos' }, y('h2', null, 'Mod bulunamadı'), 'Silinmiş olabilir.')); document.title = m.ad + ' - Ceyobeam Modlar'; const u = guvenli(m), sk = y('div', { hidden: true, c: 'bilgi' });
  koy(y('div', { c: 'ikili' }, kare(m), y('div', { c: 'bilgi' }, y('h1', null, m.ad), m.aciklama ? y('p', null, m.aciklama) : null, u ? y('a', { c: 'dugme vur tam', href: u }, 'İndir (' + mb(m.boyut) + ')') : null, y('p', { c: 'ipucu' }, 'İndirdikten sonra oyunda MODLAR sayfasını aç, MOD YÜKLE\'ye bas ve dosyayı seç.'),
    y('dl', null, y('dt', null, 'Yapan'), y('dd', null, m.yapan), /^[A-Za-z0-9-]{1,39}$/.test(m.gonderen || '') ? [y('dt', null, 'Yükleyen'), y('dd', null, y('a', { href: 'https://github.com/' + m.gonderen, rel: 'noopener' }, 'github.com/' + m.gonderen))] : null, m.kaynak ? [y('dt', null, 'Model'), y('dd', null, m.kaynak)] : null, y('dt', null, 'Tarih'), y('dd', null, m.tarih.split('-').reverse().join('.')), y('dt', null, 'Sürüm'), y('dd', null, String(m.surum)), y('dt', null, 'İndirme'), y('dd', null, sayi(m.indirme))),
    ayar.araci ? y('button', { type: 'button', onclick: e => { e.target.hidden = true; sk.hidden = false; sk.querySelector('textarea').focus(); } }, 'Şikâyet et') : y('a', { c: 'dugme', href: FORM + '?title=' + encodeURIComponent('Şikâyet: ' + m.ad) + '&body=' + encodeURIComponent('Mod: ' + m.id + '\n\nSorun ne?\n') }, 'Şikâyet et'), sk)));
  const d = y('p', { role: 'status' }), t = y('textarea', { maxlength: 400, 'aria-label': 'Şikâyet nedeni', placeholder: 'Sorun ne? Örnek: çalıntı model, uygunsuz resim' }), g = y('button', { type: 'button', onclick: async () => { if (t.value.trim().length < 4) { d.className = 'hata'; d.textContent = 'Sorunu kısaca yaz.'; return; } g.disabled = true; d.className = ''; d.textContent = 'Gönderiliyor...'; try { await cagir('/sikayet', { mod: m.id, neden: t.value, robot: await robot() }); sk.replaceChildren(y('p', { c: 'iyi' }, 'Şikâyetin iletildi, sağ ol.')); } catch (h) { d.className = 'hata'; d.textContent = h.message; g.disabled = false; } } }, 'Şikâyeti gönder'); sk.append(t, g, d);
}

// ---------------------------------------------------------------- araciyla konusma
async function cagir(yol, veri, bilet) {
  let r; try { r = await fetch(ayar.araci + yol, { method: veri === undefined ? 'GET' : 'POST', headers: { ...(veri !== undefined ? { 'Content-Type': 'application/json' } : {}), ...(bilet ? { 'X-Bilet': bilet } : {}) }, body: veri === undefined ? undefined : JSON.stringify(veri) }); } catch { throw new Error('Bağlantı kurulamadı. İnternetini kontrol et.'); }
  const c = await r.json().catch(() => ({})); if (!r.ok) throw new Error(c.hata || 'Bir sorun çıktı, yeniden dene.'); return c;
}
const robot = async () => { const s = await cagir('/soru'); return new Promise((ok, no) => { const w = new Worker('robot.js'); w.onmessage = e => { ok({ soru: s.soru, cevap: e.data }); w.terminate(); }; w.onerror = () => no(new Error('Robot denetimi çalışmadı.')); w.postMessage(s); }); };
const yukle = async (...a) => { for (let t = 0; ; t++) try { return await yukleBir(...a); } catch (h) { if (t === 2 || h.son) throw h; await new Promise(r => setTimeout(r, 1500)); } };
const yukleBir = (yol, dosya, bilet, ilerle) => new Promise((ok, no) => { const x = new XMLHttpRequest(); x.open('PUT', ayar.araci + yol); x.setRequestHeader('X-Bilet', bilet); x.upload.onprogress = e => e.lengthComputable && ilerle(e.loaded / e.total); x.onload = () => { let c = {}; try { c = JSON.parse(x.responseText); } catch { } x.status < 300 ? ok(c) : no(Object.assign(new Error(c.hata || 'Dosya yüklenemedi.'), { son: x.status < 500 })); }; x.onerror = () => no(new Error('Yükleme yarıda kesildi. Yeniden dene.')); x.send(dosya); });

// ---------------------------------------------------------------- aracisiz gonderme: zip hazirla, GitHub formuna ekle
const FORM = 'https://github.com/ceyo0134/ceyobeam-modlar/issues/new', CRC = (() => { const t = new Uint32Array(256); for (let i = 0; i < 256; i++) { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ c >>> 1 : c >>> 1; t[i] = c; } return t; })();
function crc(b) { let c = ~0; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ c >>> 8; return ~c >>> 0; }
async function zip(l) {
  const e = new TextEncoder(), p = [], m = []; let o = 0; for (const [ad, ham] of l) {
    const b = new Uint8Array(await new Blob([ham]).arrayBuffer()), n = e.encode(ad); let d = b, y8 = 0; if (self.CompressionStream) try { const q = new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new CompressionStream('deflate-raw'))).arrayBuffer()); if (q.length < b.length) { d = q; y8 = 8; } } catch { }
    const h = new DataView(new ArrayBuffer(26)); [[0, 20], [2, 2048], [4, y8], [6, 0], [8, 0x5C21]].forEach(([i, v]) => h.setUint16(i, v, true)); h.setUint32(10, crc(b), true); h.setUint32(14, d.length, true); h.setUint32(18, b.length, true); h.setUint16(22, n.length, true);
    p.push(new Uint8Array([80, 75, 3, 4]), h.buffer, n, d); const k = new DataView(new ArrayBuffer(16)); k.setUint32(12, o, true); m.push(new Uint8Array([80, 75, 1, 2, 20, 0]), h.buffer, k.buffer.slice(2), n); o += 30 + n.length + d.length;
  }
  const mb_ = new Blob(m), s = new DataView(new ArrayBuffer(22)); s.setUint32(0, 0x06054b50, true); s.setUint16(8, l.length, true); s.setUint16(10, l.length, true); s.setUint32(12, mb_.size, true); s.setUint32(16, o, true); return new Blob([...p, mb_, s.buffer], { type: 'application/zip' });
}
async function zipVer(ad, bilgi, dosya, img) {
  const z = await zip([['bilgi.json', JSON.stringify(bilgi)], ['mod.cybem', dosya], ...(img ? [['resim.jpg', img]] : [])]); if (z.size > 25 * 1048576) throw new Error('Mod paketi ' + mb(z.size) + ' oldu. GitHub en çok 25 MB kabul ediyor, modeldeki resimleri küçült.');
  const isim = ad.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ı/g, 'i').replace(/[^A-Za-z0-9]+/g, '_').replace(/^_+|_+$/g, '') || 'mod', u = URL.createObjectURL(z), i = y('a', { c: 'dugme vur tam', href: u, download: isim + '_mod.zip' }, '1. Zip\'i indir (' + mb(z.size) + ')');
  koy(y('div', { c: 'ust' }, y('h1', null, ad + ' hazır'), y('p', null, 'İki adım kaldı.')), y('div', { c: 'kutu' }, i, y('p', { c: 'ipucu' }, 'Dosya telefonunun İndirilenler klasörüne gelir.')), y('div', { c: 'kutu', style: 'margin-top:16px' }, y('a', { c: 'dugme vur tam', target: '_blank', rel: 'noopener', href: FORM + '?title=' + encodeURIComponent('Mod: ' + ad) + '&body=' + encodeURIComponent('Zip dosyasını buraya ekle:\n\n') }, '2. GitHub formunu aç'),
    y('p', null, 'Açılan sayfada yazı kutusunun altındaki ataç düğmesine (Paste, drop, or click to add files) bas ve ' + isim + '_mod.zip dosyasını seç. Kutuda dosyanın adı çıkınca yeşil Create düğmesine bas.'), y('p', { c: 'ipucu' }, 'Birkaç dakika sonra yazının altına sonuç gelir. Orada "yayında" yazınca mod oyundaki listede çıkar.')), y('p', null, y('a', { href: '#/' }, 'Ana sayfaya dön')));
  scrollTo(0, 0);
}

async function gonder(m, sifre, gun) {
  const s = depo.al('sonGonderi');
  const dos = y('input', { type: 'file', required: true, accept: '.cybem,.glb,application/octet-stream,model/gltf-binary', id: 'dosya' }), ad = y('input', { required: true, minlength: 2, maxlength: 24, value: m ? m.ad : '', autocomplete: 'off' }), yapan = y('input', { maxlength: 24, value: m ? m.yapan : depo.al('takma') || '', placeholder: 'Boş bırakırsan "Adsız" yazar' }), acik = y('textarea', { maxlength: 300 }), kay = y('input', { maxlength: 200, value: m ? m.kaynak : '', placeholder: 'Örnek: kendim yaptım / Sketchfab, yapanın adı' }), hak = y('input', { type: 'checkbox', required: true }), res = y('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp' }); if (m) acik.value = m.aciklama;
  const on = y('div', { hidden: true, c: 'bilgi' }), d = y('p', { role: 'status' }), cu = y('i'), cub = y('div', { c: 'cubuk', hidden: true }, cu), b = y('button', { c: 'vur tam', type: 'submit' }, m ? 'Yeni sürümü gönder' : ayar.araci ? 'Gönder' : 'Devam et'); let mv = null, hesap = null; const de = (t, k = '') => { d.className = k; d.textContent = t; };
  dos.onchange = async () => {
    on.hidden = true; on.replaceChildren(); mv = null; de(''); const f = dos.files[0]; if (!f) return; if (f.size > 104857600) { dos.value = ''; return de('Dosya 100 MB sınırını geçiyor.', 'hata'); }
    const h = new Uint8Array(await f.slice(0, 4).arrayBuffer()); if (String.fromCharCode(...h) !== 'glTF') { dos.value = ''; return de('Bu bir .cybem dosyası değil. Zip attıysan önce içinden çıkar.', 'hata'); }
    if (!ad.value) ad.value = f.name.replace(/\.(cybem|glb)$/i, '').replace(/\s*\(\d+\)$/, '').replace(/[^\p{L}\p{N}_ \-()]/gu, ' ').trim().slice(0, 24); if (ayar.araci) { hesap = hesap || robot(); hesap.catch(() => { hesap = null; }); }
    try { await import('./v/model-viewer.min.js'); const u = URL.createObjectURL(new Blob([f], { type: 'model/gltf-binary' })); mv = y('model-viewer', { src: u, 'camera-controls': true, 'camera-orbit': '35deg 74deg 72%', 'shadow-intensity': '1', exposure: '1.1', 'touch-action': 'pan-y', 'interaction-prompt': 'none', alt: 'Seçtiğin araba' }); const p = y('p', { c: 'ipucu' }, 'Araba açılıyor...'); mv.addEventListener('load', () => { p.textContent = 'Parmağınla çevir. Modun resmi bu görüntüden çekilecek.'; mv.hazir = true; }); mv.addEventListener('error', () => { p.textContent = 'Araba burada gösterilemedi. Aşağıdan bir ekran görüntüsü seç.'; mv = null; }); on.replaceChildren(mv, p); on.hidden = false; } catch { mv = null; }
  };
  const f = y('form', { onsubmit: async e => {
    e.preventDefault(); const dosya = dos.files[0]; if (!dosya) return; if (!m) { modlar = null; const l = await liste().catch(() => []), v = l.some(x => x.ad.toLocaleLowerCase('tr') === ad.value.trim().toLocaleLowerCase('tr')); if (v) { de('Bu isimde bir mod zaten var, gönderilemez. Başka isim yaz.', 'hata'); ad.focus(); return; } } b.disabled = true; cub.hidden = false; cu.style.width = '0';
    try {
      let img = res.files[0] || null; if (!img && mv && mv.hazir) img = await mv.toBlob({ mimeType: 'image/jpeg', qualityArgument: .9, idealAspect: true }).catch(() => null);
      if (!ayar.araci) { depo.yaz('takma', yapan.value.trim()); de('Dosya hazırlanıyor...'); return await zipVer(ad.value.trim(), { ad: ad.value.trim(), yapan: yapan.value.trim(), aciklama: acik.value.trim(), kaynak: kay.value.trim(), ...(gun ? { guncelle: '1' } : {}) }, dosya, img); }
      de('Robot denetimi yapılıyor...'); const r = await (hesap || robot()); hesap = null; depo.yaz('takma', yapan.value.trim());
      const c = await cagir('/basla', { ad: ad.value.trim(), yapan: yapan.value, aciklama: acik.value, kaynak: kay.value, hak: hak.checked, boyut: dosya.size, robot: r, ...(m ? { mod: m.id, sifre } : {}) }); if (img && img.size <= 8388608) await yukle('/dosya/resim', img, c.bilet, () => { }).catch(() => null);
      de('Yükleniyor, sayfayı kapatma...'); await yukle('/dosya/mod', dosya, c.bilet, p => { cu.style.width = (p * 100).toFixed(1) + '%'; }); await cagir('/bitir', {}, c.bilet);
      const g = { ad: ad.value.trim(), bilet: c.bilet, sifre: c.sifre || sifre }; depo.yaz('sonGonderi', g); modlar = null; izle(g);
    } catch (h) { de(h.message, 'hata'); b.disabled = false; cub.hidden = true; }
  } }, y('label', null, 'Mod dosyası (.cybem)', dos), on, y('label', null, 'Araba adı', ad), y('label', null, 'Takma adın', yapan), y('label', null, 'Açıklama', y('small', null, 'İstersen boş bırak.'), acik), y('label', null, '3D model kimin?', kay), y('label', null, 'Resim', y('small', null, 'Seçmezsen yukarıdaki görüntü kullanılır. Oyundan ekran görüntüsü daha güzel durur.'), res), y('label', { c: 'onay' }, hak, y('span', null, 'Bu modeli paylaşma hakkım var. Uygunsuz ya da çalıntı modlar kaldırılır.')), cub, b, d);
  koy(y('div', { c: 'ust' }, y('h1', null, m ? m.ad + ' modunu güncelle' : 'Modunu gönder'), y('p', null, ayar.araci ? 'Hesap açman gerekmiyor. Mod kontrolden geçince birkaç dakikada yayına girer.' : 'Ücretsiz bir GitHub hesabı gerekir. Mod kontrolden geçince birkaç dakikada yayına girer.')), s && !m && ayar.araci ? y('p', null, y('a', { href: '#/durum' }, 'Son gönderdiğin mod: ' + s.ad)) : null, f);
}

function izle(g) {
  const no = ++tur, k = y('p', { role: 'status' }, 'Sıraya alındı...'), a = y('p'), kop = y('button', { type: 'button', onclick: () => navigator.clipboard.writeText(g.sifre).then(() => { kop.textContent = 'Kopyalandı'; }, () => { }) }, 'Şifreyi kopyala');
  koy(y('div', { c: 'ust' }, y('h1', null, g.ad)), y('div', { c: 'kutu' }, k, a), g.sifre ? y('div', { c: 'kutu', style: 'margin-top:16px' }, y('h2', null, 'Mod şifren'), y('p', null, 'Modunu sonra güncellemek ya da silmek için gerekir. Bir yere yaz, başkasına verme.'), y('div', { c: 'sifre' }, g.sifre), kop) : null);
  const bak = async () => {
    if (no !== tur) return; try {
      const c = await cagir('/durum', undefined, g.bilet), t = { bekliyor: 'Modun kontrol ediliyor. 1-3 dakika sürebilir.', tekrar: c.mesaj, red: c.mesaj, yayinda: 'Modun yayında!', yukleniyor: 'Yükleme bitmemiş. Baştan gönder.' }; k.className = c.durum === 'yayinda' ? 'iyi' : c.durum === 'red' ? 'hata' : ''; k.textContent = t[c.durum] || c.mesaj || ''; a.textContent = c.durum === 'bekliyor' ? 'Sayfayı kapatabilirsin, işlem devam eder.' : '';
      if (c.durum === 'yayinda' && c.mod) { modlar = null; a.replaceChildren(y('a', { href: '#/mod/' + c.mod }, 'Modun sayfasını aç'), ' (görünmesi 1-2 dakika sürebilir)'); return; } if (c.durum === 'red') { a.replaceChildren(y('a', { href: '#/gonder' }, 'Düzeltip yeniden gönder')); return; }
    } catch (h) { k.textContent = h.message; } setTimeout(bak, 20000);
  }; bak();
}

async function yonet() {
  if (!ayar.araci) { const l = await liste(), se = y('select', { 'aria-label': 'Güncellenecek mod' }, y('option', { value: '' }, 'Modunu seç'), l.map(m => y('option', { value: m.id }, m.ad + ' (' + m.yapan + ')'))); return koy(y('div', { c: 'ust' }, y('h1', null, 'Modunu yönet')), y('div', { c: 'kutu' }, y('h2', null, 'Güncelle'), y('p', null, 'Modu ilk gönderdiğin GitHub hesabını kullan, yoksa kabul edilmez.'), se, y('button', { type: 'button', c: 'vur', onclick: () => { const m = l.find(x => x.id === se.value); if (m) gonder(m, null, true); } }, 'Yeni sürümü gönder')), y('div', { c: 'kutu', style: 'margin-top:16px' }, y('h2', null, 'Sil'), y('p', null, 'GitHub\'da modu gönderdiğin yazıyı aç, altına yorum olarak sil yaz.'), y('a', { c: 'dugme', href: 'https://github.com/ceyo0134/ceyobeam-modlar/issues?q=is%3Aissue+author%3A%40me' }, 'Gönderdiklerimi aç'))); } const l = await liste(), s = depo.al('sonGonderi'), se = y('select', { required: true }, y('option', { value: '' }, 'Modunu seç'), l.map(m => y('option', { value: m.id }, m.ad + ' (' + m.yapan + ')'))), si = y('input', { required: true, placeholder: 'XXXX-XXXX-XXXX-XXXX', autocomplete: 'off', autocapitalize: 'characters', value: s && s.sifre || '' }), d = y('p', { role: 'status' }), f = y('form', { onsubmit: e => { e.preventDefault(); gonder(l.find(m => m.id === se.value), si.value); } }, y('label', null, 'Mod', se), y('label', null, 'Mod şifresi', si), y('button', { c: 'vur', type: 'submit' }, 'Güncelle'));
  let emin = 0; const sil = y('button', { type: 'button', c: 'kotu', onclick: async () => { if (!f.reportValidity()) return; if (Date.now() > emin) { emin = Date.now() + 5000; sil.textContent = 'Emin misin? Kalıcı olarak sil'; return; } sil.disabled = true; d.className = ''; d.textContent = 'Siliniyor...'; try { await cagir('/sil', { mod: se.value, sifre: si.value, robot: await robot() }); d.className = 'iyi'; d.textContent = 'Onay bekleniyor. Site sahibi onaylayınca mod silinir.'; } catch (h) { d.className = 'hata'; d.textContent = h.message; sil.disabled = false; sil.textContent = 'Modu sil'; } } }, 'Modu sil'); f.append(sil, d);
  koy(y('div', { c: 'ust' }, y('h1', null, 'Modunu yönet'), y('p', null, 'Modu gönderirken verilen şifreyi yaz.')), f);
}

async function yol() {
  tur++; document.title = 'Ceyobeam Modlar'; scrollTo(0, 0); const [, a, b] = location.hash.split('/');
  try { if (a === 'mod') await modSayfa(b); else if (a === 'gonder') await gonder(); else if (a === 'yonet') await yonet(); else if (a === 'durum' && depo.al('sonGonderi') && ayar.araci) izle(depo.al('sonGonderi')); else await anasayfa(); }
  catch (e) { console.error(e); koy(y('div', { c: 'bos' }, y('h2', null, 'Liste açılamadı'), y('p', null, 'İnternetini kontrol edip yeniden dene.'), y('button', { type: 'button', onclick: yol }, 'Yeniden dene'))); }
}
addEventListener('hashchange', yol); ayar = await fetch('ayar.json', { cache: 'no-cache' }).then(r => r.json()).catch(() => ayar); yol();
