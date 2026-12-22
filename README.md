# Ceyobeam Modlar

Ceyobeam oyununun mod sitesi: **https://ceyo0134.github.io/ceyobeam-modlar/**

Modlar siteden hesapsız gönderilir, otomatik denetlenir ve yayınlanır. Mod dosyaları Releases bölümünde durur.

1. Dosya gerçekten 3D model mi diye bakılır, modele ait olmayan her şey reddedilir ya da atılır (`araclar/glb.py`).
2. Araba oyunda çalışır mı diye bakılır (`araclar/kontrol.py`).
3. ClamAV ve VirusTotal ile taranır. VirusTotal'da 4'ten çok motor virüs derse mod yayınlanmaz, depo sahibine sorulur.
4. Temizse sitede ve oyundaki MOD İNDİR sayfasında çıkar.

## Depo sahibinin komutları

Herhangi bir konuya (Issues) yorum olarak yazılır, yalnızca depo sahibininki geçerlidir.

| Komut | Ne yapar |
|---|---|
| `onayla` | Şüpheli mod konusunda: yayınlar |
| `sil` | Şüpheli modu ya da şikâyet edilen modu siler |
| `tamam` | Şikâyeti kapatır, mod durur |
| `liste` | Bütün modları yazar |
| `sil mod-adi` | Yayındaki bir modu kaldırır |

Modların hakları yapanlarına aittir. Kaldırılmasını istediğin bir mod için sitedeki "Şikâyet et" düğmesini kullan.
