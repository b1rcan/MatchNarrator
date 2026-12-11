# Top modeli seçim kuralı — SONRADAN (post hoc) kurulan kural, ön kayıt

Tarih: 2026-12-11. Dal: `v3-temel`. Bu belge, kuralı uygulayan entegrasyon kodundan (`analiz.py`) ve kilitli olay testinden **önce** commit'lenir. Kural ve eşik sonradan değiştirilmez; değişiklik gerekirse yeni bir belge yazılır.

## Kural

| Video yüksekliği | Top modeli | Top sınıfı | Top izi |
|---|---|---|---|
| **≥ 1000 px** | **B2**: `runs/top_b/egitim_b2/weights/best.pt` (SHA-256 `a314d4a642ceeffe37adc34ebb6084ddc23a5f215dc5f8e39ae14dd257c4812e`) | 0 (tek sınıf) | events_v2 izi + **Aday A** |
| **< 1000 px** | **best.pt** (proje kökü, SHA-256 `e0593b8c24434336677bcb5ce46d86974adad991749afb48546f180f8e43fa90`) | 3 (ball) | events_v2 izi + **Aday A** |

- Yükseklik, videonun kendi bildirdiği kare yüksekliğidir (`cv2.CAP_PROP_FRAME_HEIGHT`). Eşik 1000 px; tam 1000 px "≥" tarafındadır.
- **A kuralı her iki durumda da açıktır.** Parametreler `olcum23_top.py: A_PARAM` (ön kayıt `471fdd8`); oyuncu mesafesi eşiği video yüksekliğiyle ölçeklenir (`a_param`).
- Dilimleme ve dedektör ayarları iki modelde de aynıdır: 640×640 dilim, örtüşme 128, imgsz 640, conf 0,10.
- Oyuncu tespiti ve takibi her iki durumda `best.pt` ile yapılır (değişmedi). B2 yalnız top adayı üretir.

## Gerekçe (OLCUM_23, dondurulmuş `top_gt` = v10, sistem seviyesi, 10 px; `OLCUM_23_TOP.md` §4.2)

| Maç (çözünürlük) | Aday | İsabet | Yanlış yer | Kaçırma | Görünmeyende yanlış top |
|---|---|---|---|---|---|
| İng–Jap (1920×1080) | taban (best.pt) | 71/128 | 56 | 1 | 22/22 |
| İng–Jap (1920×1080) | A | 77/128 | 50 | 1 | 21/22 |
| İng–Jap (1920×1080) | **A+B2** | **86/128** | **15** | 27 | **10/22** |
| Barcelona (1280×720) | taban (best.pt) | 64/96 | 14 | 18 | 33/53 |
| Barcelona (1280×720) | **A** | **64/96** | 14 | 18 | **29/53** |
| Barcelona (1280×720) | A+B2 | 36/96 | 5 | **55** | 8/53 |

- B2, İng–Jap'ta yanlış yeri 56 → 15'e indiriyor; Barcelona'da (720p) kaçırmayı 18 → 55'e çıkarıyor.
- Kural, her videoda bu ölçümde daha iyi olan seçeneği seçiyor: İng–Jap → A+B2, Barcelona → A.

## Bu kuralın sınırları (açıkça)

1. **Post hoc.** Kural, `top_gt` sonuçlarına **bakıldıktan sonra** kuruldu. Eşik ve dal seçimi bu iki videonun sonucundan türetildi. Bu yüzden `top_gt` üzerindeki sayılar kuralın **kanıtı değildir**: kural kendi kurulduğu veride doğal olarak iyi görünür.
2. **İki video, iki çözünürlük.** Çözünürlük, maçla, stadyumla, kamera açısıyla, forma renkleriyle ve yayın kalitesiyle iç içe. "720p'de B2 kötü" ile "Barcelona videosunda B2 kötü" bu veriyle ayrılamıyor. 1000 px eşiği iki değer (720 ve 1080) arasında keyfi bir nokta; aradaki çözünürlükler hiç gözlenmedi.
3. **Kabul kuralıyla çelişki.** `TOP_KABUL_KURALI.md` (`76b0a44`) "kabul edilmeyen aday varsayılan yapılmaz" diyor. B2 ve A+B2 bu kurala göre **reddedildi** (Barcelona 64 → 36). Bu belge, B2'yi yalnız ≥ 1000 px videolarda kullanarak bu ilkeden **bilerek sapıyor**; sapma kullanıcı kararıdır ve kabul kuralının kendisini değiştirmez. B2'nin reddi geçerli kalır.
4. **Sızıntı riski (B2).** B2'nin zor negatiflerinin 111'i İng–Jap'ın sabit nesnelerinden (mikrofon, şişe, havlu). Bu nesneler kilitli aralıklarda da görünür (`OLCUM_23_TOP.md` §4). B2'nin İng–Jap olay testindeki sonucu bu yüzden iyimser olabilir.

## Doğrulama

- Kuralın doğrulaması **yalnızca kilitli olay testinde** yapılır (`TEST_KILIDI.md`: İng–Jap 3600–3780 ve 4800–4980 sn). Bu video 1080p olduğu için testte sınanan dal **≥ 1000 px → B2 + A**'dır.
- **< 1000 px dalı (best.pt + A) kilitli testte sınanmaz**; bunun için kilitli bir 720p test aralığı yok. O dal için yalnız `top_gt` (geliştirme verisi) sonucu var.
- Olay testinden önce sırasıyla şunlar commit'lenir: bu belge, entegrasyon kodu (`analiz.py`) ve kilitli aralık etiketleri (`gercek_olaylar_engjpn_test.csv`). Test bir kez yapılır; sonuca göre kural, eşik ya da modeller değiştirilmez.
- `top_gt` üzerinde bu kural için başka ölçüm ya da eşik taraması yapılmaz.
