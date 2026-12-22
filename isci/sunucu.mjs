// Ayni araciyi Cloudflare yerine sade Node sunucusunda (Render) calistirir. Mantik isci.js'de.
import http from 'node:http';
import { Readable } from 'node:stream';
import isci from './isci.js';

globalThis.FixedLengthStream ??= class extends TransformStream { constructor() { super(); } };
// sayaclar bellekte: sunucu uyuyunca sifirlanir
const kayit = new Map();
const KV = {
  async get(a) { const k = kayit.get(a); return k && k.son > Date.now() ? k.v : null; },
  async put(a, v, { expirationTtl }) { if (kayit.size > 50000) for (const [x, k] of kayit) if (k.son < Date.now()) kayit.delete(x); kayit.set(a, { v, son: Date.now() + expirationTtl * 1000 }); },
};
const e = process.env;
const env = { KV, GH: (e.GH || '').trim(), REPO: e.REPO || 'ceyo0134/ceyobeam-modlar', SITE: e.SITE || 'https://ceyo0134.github.io/ceyobeam-modlar/', API: e.API || 'https://api.github.com', YUK: e.YUK || 'https://uploads.github.com' };
if (!env.GH) { console.error('GH anahtari girilmemis'); process.exit(1); }

const sunucu = http.createServer(async (q, c) => {
  try {
    const bas = new Headers();
    for (const [a, v] of Object.entries(q.headers)) if (typeof v === 'string') bas.set(a, v);
    if (!bas.get('cf-connecting-ip')) bas.set('cf-connecting-ip', (q.headers['x-forwarded-for'] || q.socket.remoteAddress || '?').split(',').pop().trim());
    const govde = q.method === 'GET' || q.method === 'HEAD' || q.method === 'OPTIONS' ? undefined : Readable.toWeb(q);
    const r = await isci.fetch(new Request('http://x' + q.url, { method: q.method, headers: bas, body: govde, duplex: 'half' }), env);
    const m = Buffer.from(await r.arrayBuffer());
    c.writeHead(r.status, Object.fromEntries(r.headers)); c.end(m); if (!q.readableEnded) q.resume();
  } catch (h) { console.log(h.stack || h); if (!c.headersSent) c.writeHead(500); c.end(); }
});
sunucu.requestTimeout = 3600e3;
sunucu.listen(+e.PORT || 10000, () => console.log('hazir'));
