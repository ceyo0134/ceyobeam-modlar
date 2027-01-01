// kucuk is ispati: sha256(soru + ":" + sayi) basinda 'zorluk' kadar sifir bit olana dek dener
const K = new Uint32Array(64); { let n = 0; for (let p = 2; n < 64; p++) { let a = 1; for (let i = 2; i * i <= p; i++) if (p % i === 0) { a = 0; break; } if (a) { const c = Math.cbrt(p); K[n++] = (c - Math.floor(c)) * 4294967296; } } }
const W = new Uint32Array(64);
function ilk(b) { // ilk 32 bit
  const n = b.length, m = new Uint8Array(((n + 8 >> 6) + 1) * 64); m.set(b); m[n] = 128; new DataView(m.buffer).setUint32(m.length - 4, n * 8); const v = new DataView(m.buffer); let h = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19];
  for (let o = 0; o < m.length; o += 64) {
    for (let i = 0; i < 16; i++) W[i] = v.getUint32(o + i * 4); for (let i = 16; i < 64; i++) { const x = W[i - 15], y = W[i - 2]; W[i] = W[i - 16] + ((x >>> 7 | x << 25) ^ (x >>> 18 | x << 14) ^ x >>> 3) + W[i - 7] + ((y >>> 17 | y << 15) ^ (y >>> 19 | y << 13) ^ y >>> 10); }
    let [a, c, d, e, f, g, j, k] = h; for (let i = 0; i < 64; i++) { const t = k + ((f >>> 6 | f << 26) ^ (f >>> 11 | f << 21) ^ (f >>> 25 | f << 7)) + (f & g ^ ~f & j) + K[i] + W[i] | 0, u = ((a >>> 2 | a << 30) ^ (a >>> 13 | a << 19) ^ (a >>> 22 | a << 10)) + (a & c ^ a & d ^ c & d) | 0; k = j; j = g; g = f; f = e + t | 0; e = d; d = c; c = a; a = t + u | 0; }
    h = [h[0] + a | 0, h[1] + c | 0, h[2] + d | 0, h[3] + e | 0, h[4] + f | 0, h[5] + g | 0, h[6] + j | 0, h[7] + k | 0];
  } return h[0] >>> 0;
}
onmessage = e => { const { soru, zorluk } = e.data, t = new TextEncoder(); for (let i = 0; ; i++) if (ilk(t.encode(soru + ':' + i)) >>> (32 - zorluk) === 0) { postMessage(String(i)); return; } };
