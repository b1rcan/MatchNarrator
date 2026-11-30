# TEST KİLİDİ — İngiltere–Japonya nihai olay test aralıkları

Tarih: 2026-11-30 · Dal: `v3-temel`

## Kilitli aralıklar
Video: `videolar/england_japan_tactical_1080p.mp4` (1 847 978 840 B). Kaynak dosya: "England vs Japan Tactical Cam _ Full Match 0-1 Upset (31_03_2026).mp4". Zaman ekseni videonun kendi zaman ekseni, iki aralık da 2. devrede (2. devre 2788.12 sn'de başlıyor).

| # | Başlangıç (sn) | Bitiş (sn) | Video zamanı |
|---|---|---|---|
| T1 | 3600 | 3780 | 60:00 – 63:00 |
| T2 | 4800 | 4980 | 80:00 – 83:00 |

Aralıklar yarı açık: [başlangıç, bitiş).

## Kural
1. Bu aralıklarda **hiçbir çıktı üretilmez**, **hiçbir kare okunmaz veya kaydedilmez**, **hiçbir ölçüm yapılmaz**. Tespit, homografi, takım kümeleme, görsel, kontrol karesi ve sahne taraması bu kapsamda.
2. Aralıklar yalnızca nihai olay testi için **tek sefer** açılır. Açılmadan önce yöntem, parametreler ve etiketler dondurulup commit'lenir (OLCUM_20'deki ön kayıt düzeni).
3. Aralıklar ve kural sonradan değiştirilmez. Değişiklik gerekirse yeni bir belge yazılır, gerekçesiyle birlikte.
4. Etiketleme ve geliştirme setleri bu aralıklardan örnek alamaz.

## Kod kontrolü
- `test_kilidi.py`: kilit tablosu ve kontrol fonksiyonları (`kilit_kontrol`, `aralik_kilitli`, `kare_kilitli`).
  - Video dosya adı **veya** dosya boyutuyla tanınır, yani dosyayı yeniden adlandırmak kilidi açmaz.
  - Oz-test: `python test_kilidi.py`.
- Kontrol eklenen video okuyan araçlar (işlenecek aralık kilide değerse `SystemExit`):
  - `extract_v2.py`
  - `saha_kalibrasyon.py`
  - `takim_siglip.py`
  - `olcum21a_olc.py`
- Bundan sonra yazılan, video okuyan her araç (örneğin `top_etiket.py`, `takim_etiket.py`) `test_kilidi` modülünü kullanmak zorunda. Hem örnek seçerken hem kare okurken kontrol eder.
- Doğrulama: `olcum21a_olc.py --start 3590 --dur 20` hiçbir çıktı üretmeden "TEST KILIDI" hatasıyla durdu.

## Kilitten önce olan temaslar (dürüstlük kaydı)
OLCUM_21a sırasında, bu kilit konmadan önce iki temas oldu:
- 3 dakikalık kontrol karelerinden ikisi bu aralıklara düşüyordu: `kare_3600s_60dk.jpg` ve `kare_4860s_81dk.jpg`. İkisi de küçük boyutlu bir kontak sayfasında (yaklaşık 480×270) bir kez görüldü. Yalnızca kamera açısı ve forma renkleri için bakıldı. Olay, top ya da oyuncu konumu incelenmedi.
- Bütün videoya tek tek karelerde ffmpeg sahne skoru (160 px) hesaplandı. Bu aralıklarda tespit veya ölçüm yapılmadı.

Kilit konduğunda bu iki kare, kontak sayfası ve sahne skoru dosyaları silindi. OLCUM_21a raporunda bu aralıklara ait hiçbir değer yok.
