# OLCUM_24 — Nihai kilitli testte v3'ün hataları: betimleyici analiz

Tarih: 2026-12-13 · Dal: `v3-temel` · Girdi: nihai kilitli test koşuları (`42ef741`) ve puanlaması (`7e62cdf`, `kilitli_test/puanlama.md`).

## 1. Amaç ve ilke

Bu belge yalnızca **neden** sorusunu yanıtlıyor: v3 nihai testte neden 57 etiketi kaçırdı, neden 23 yanlış olay üretti, TOP KAYBI neden 0/16 kaldı.

- **Ayar yapılmadı, yapılmayacak.** Hiçbir algılama kodu, eşik ya da parametre değiştirilmedi. `analiz.py`, `events_v2.py`, `extract_v2.py` çalıştırılmadı, GPU/YOLO tespiti yapılmadı. Yalnızca mevcut CSV'ler ve video kareleri okundu.
- Buradaki bulgular **bu teste göre ayar yapmak için kullanılmamalı.** Test bir kez kullanıldı. Buradan çıkan bir değişiklik bu test üzerinde yeniden ölçülürse sonuç iyimser olur. İleride bir değişiklik yapılırsa, yeni ve kilitli bir veri üzerinde, önceden kayda alınarak ölçülmeli.
- Puanlama sonucu değişmedi: BİRLEŞİK/A v3 TP 20, FP 23, FN 57 (77 etiket). TOP KAYBI TP 0, FP 14, FN 16.

## 2. Veri ve yöntem

**Girdiler (yalnızca okundu):**
- Etiketler: `gercek_olaylar_engjpn_test.csv`, `oyun_disi_engjpn_test.csv`. Puanlamanın ara girdileri: `kilitli_test/puanlama_girdi/ev_v3_{T1,T2,BIRLESIK}_A.csv`, `gt_*.csv`.
- v3 koşu çıktıları: `kilitli_test/v3_T1/`, `kilitli_test/v3_T2/`. Kullanılanlar: `olaylar.csv`, `events_adaylar.csv`, `possession.csv`, `players_fixed.csv`, `ball_track.csv`, `top_izi.csv`, `ball_candidates.csv`, `teams_m3.csv`, `izler_m3.csv`.
- v2.1 koşuları (`kilitli_test/v21_T1/`, `v21_T2/`) yalnızca dağılım karşılaştırmasında kullanıldı.
- Video: `videolar/england_japan_tactical_1080p.mp4`. Kareler doğrudan `cv2` ile okundu. Kullanıcı bu analiz için izin verdi; test zaten kullanıldı.
- **Barcelona karşılaştırması:** `veri_360_540/` ve `veri_540_720/` klasörleri (geliştirme maçı, v2.1 hattı, 1280×720, 2 × 4500 kare = 2 × 180 sn). Uzunluk T1+T2 ile aynı. v3 hattı Barcelona'da hiç koşturulmadı, o yüzden Barcelona'nın v3 çıktısı yok. Aynı hat üzerinden karşılaştırma için İng–Jap'ın v2.1 koşuları da tabloya eklendi.

**Eşleştirme:** Puanlamanın kendisi yeniden üretildi: `degerlendir.run` (±1 sn, birebir eşleştirme, en yakın çift önce, tip aynı olmalı), A analizi. Sonuç puanlama.md ile aynı: FN 57, FP 23, TP 20, tip karışıklığı 8. BİRLEŞİK = T1 + T2 (betik bunu `assert` ile denetliyor). Not: merge ile `degerlendir.py`'ye `haric`/`veri_dir` seçenekleri eklendi. Varsayılanları eski davranışla aynı, eşleştirme fonksiyonu değişmedi.

**Ölçümler** (`olcum24/ozellik.py`). Her FN için etiket anının ±1 sn'si (±25 kare), her FP için olay karesinin ±1 sn'si kullanıldı:
- **nd** (`events_v2.py` ile aynı formül): `hypot(ayak_x − top_x, ayak_y − top_y) / kutu_boyu`. Ayak = kutunun alt ortası. Top = `ball_track.csv` (interpolasyonlu son iz). "Uygun oyuncu" = sınıf 0/1 (oyuncu, kaleci). M3'ün hakem dediği izler (sınıf 2) sahipliğe girmez.
- Pencerede topun bilindiği kare oranı; `top_izi.csv`'deki gerçek seçimlerin oranı.
- En yakın uygun oyuncunun pencerede en küçük nd'si.
- Top izinin saha üzerindeki yayılımı (m): pencere içindeki saha koordinatlarının sınır kutusunun köşegeni.
- `possession.csv` sahiplik dizisi ve pencere içindeki `events_adaylar.csv` adayları (karar ve red nedeni).
- FP'ler için ek ölçümler: alıcı serisinde topun gerçek tespit oranı; kimden/kime izlerinin M3 ham izi (`izler_m3.csv`); eski sahibin son karesinde ve olay karesinde **karşı takımın** en yakın uygun oyuncusunun nd'si.
- Parametreler `events_v2.py`'den **metin olarak** okundu (dosya içe aktarılmadı): POSS_DIST 0,45, MIN_RECEIVE_FRAMES 4, MIN_RECEIVE_FRAMES_LOSS 5, MAX_PASS_GAP_SEC 3,0.

**Komutlar** (hepsi `-B` ile, `__pycache__` yazılmadı; sırayla):
```
.venv\Scripts\python.exe -B olcum24\ozellik.py     # ölçümler -> olcum24/ozellikler.csv
.venv\Scripts\python.exe -B olcum24\kategori.py    # kurallar -> olcum24/hata_kategorileri.csv, kategori_ozet.csv
.venv\Scripts\python.exe -B olcum24\dagilim.py     # dağılımlar -> olcum24/dagilim_ozet.csv, olcum24_gorseller/dagilim_karsilastirma.png
.venv\Scripts\python.exe -B olcum24\top_kaybi.py   # TOP KAYBI tablosu -> olcum24/top_kaybi.csv, top_kaybi_ozet.json
.venv\Scripts\python.exe -B olcum24\gorsel.py      # örnek görseller -> olcum24_gorseller/1_..6_*.png
```
Ortak yükleyiciler `olcum24/ortak.py`'de, çizim `olcum24/cizim.py`'de. Kuralları gözle sınamak için üretilen kontrol kareleri geçici klasörde kaldı, repoya yazılmadı.

## 3. Kategori kuralları

Kurallar **öncelik sırasıyla** uygulanır: ilk tutan kural kategoriyi belirler. Eşikler bu analiz için önceden seçildi ve sonuca bakılarak değiştirilmedi. Tek istisna aşağıda "belirsiz sahip" maddesinde yazılı. Görev tanımındaki yedi kategoriye iki kategori eklendi: **zaman kayması** ve **belirsiz sahip**. İkisi de sık görülüyor ve "diğer" içinde kaybolmasın diye ayrı tutuldu.

**FN (kaçırılan etiket), etiket anı ±1 sn:**
1. **tip karışıklığı:** ±1 sn içinde diğer tipte, eşleşmemiş bir sistem olayı var (`degerlendir`'in tipsiz eşleşmesi).
2. **zaman kayması (1–3 sn):** aynı tipte, eşleşmemiş bir sistem olayı 1–3 sn uzakta var (`degerlendir.match`, tol 3).
3. **top yok:** pencerede top izinin bilindiği kare oranı < 0,5.
4. **yanlış topa kilit:** top izinin saha üzerindeki yayılımı < 3 m (top neredeyse kıpırdamıyor) **ve** hiçbir uygun oyuncu topa nd ≤ 1,0 kadar yaklaşmıyor. Etiket, alıcının topa ilk temas anı. O anda gerçek top bir oyuncunun ayağında olmalı. İki saniye boyunca oyunculardan uzak ve sabit duran bir "top" bu yüzden yanlış nesne sayıldı.
5. **takım hatası (rol):** topa en yakın kişi ≥ 3 karede M3 hakemi ve nd < 0,45. Bu kural hiç tutmadı.
6. **sahiplik mesafesi dışında:** pencerede hiç sahiplik karesi yok, yani en yakın uygun oyuncu hep nd ≥ 0,45. Ya da pencerede yalnızca tek bir oyuncu sahip ve değişim adayı yok.
7. Sahiplik varsa, etikete zamanca en yakın aday (`events_adaylar.csv`, ±1 sn) incelenir:
   - Adayın tipi etiketle çelişiyorsa (PAS ↔ TOP KAYBI) ve alıcının karşı takımından bir oyuncu adayın karesinde nd < 1,0 kadar yakınsa → **belirsiz sahip**. Yakın oyuncu yoksa → **takım hatası (olası)**.
   - Aday red edilmişse ve neden `kisa_alim`, `kisa_kayip`, `bosluk_buyuk`, `ayni_kisi_id_degisimi`, `min_mesafe` ya da `imkansiz_hiz` ise → **kısa sahiplik / olay filtresi**. Alt neden CSV'de yazılı.
   - Aday `ayni_oyuncu` ise ya da kabul edilip başka bir etiketle eşleşmişse → **diğer**.

**FP (yanlış olay), olay karesi ±1 sn:**
1. **tip karışıklığı:** FN'deki gibi. Aynı 8 çift iki tarafta da sayılır.
2. **zaman kayması (1–3 sn):** aynı tipte eşleşmemiş bir etiket 1–3 sn uzakta.
3. **diğer (çift sayım):** ±1 sn'deki aynı tip etiket başka bir tahminle eşleşmiş. Bu kural hiç tutmadı.
4. **top yok:** alıcı serisinde topun gerçek tespit oranı < 0,5 ve olay karesinde top interpolasyonla doldurulmuş. Yani sahiplik interpolasyonlu topla kuruldu.
5. **yanlış topa kilit:** FN'deki gibi (sabit top, nd > 1,0). FP'de hiç tutmadı.
6. **takım hatası:** kimden ve kime aynı ham iz. M3, iz içinde takım kararını değiştirmiş ve iz bölünmüş.
7. **belirsiz sahip:** eski sahibin son karesinde ya da olay karesinde, sahip sayılan oyuncunun karşı takımından bir oyuncu topa nd < 1,0 kadar yakın.
8. **kısa sahiplik / olay filtresi:** alıcı ≤ 8 kare tutmuş ve top 1 sn içinde eski takıma dönmüş. Kısa bir sahiplik filtreden geçmiş.
9. **diğer:** karşılıksız tespit. Gerçek bir değişim olabilir, etiket yok.

"Sahiplik mesafesi dışında" yalnızca FN'ler için anlamlıdır. FP'ler sahiplikten doğduğu için o kategoriye düşemez.

**Kuralların gözle sınanması:** Kurallar yazıldıktan sonra kontrol karelerine bakıldı. Kurallar bu bakışa göre değiştirilmedi; tek istisna "belirsiz sahip"in FN tarafına da eklenmesi.
- **Yanlış topa kilit:** 15 olayın 10'una bakıldı. Hepsinde top izi boş zeminde, çoğunlukla uzak taç çizgisine yakın bir noktada duruyor; oyuncular uzakta (Görsel 1). Bakılmayan 5 olay aynı kilit dönemlerinin içinde.
- Kural dışında kalan bir sınır olay var: 80:13.92. Top izi interpolasyonlu ve 43001B'nin baş hizasında, nd 0,82. Kural bu olayı "sahiplik mesafesi dışında" saydı.
- **TOP KAYBI:** 14 TOP KAYBI FP'sinin hepsine ve 11 TOP KAYBI FN'sine bakıldı. Notlar 6. bölümde.
- "Belirsiz sahip" kuralı başta yalnızca FP için yazılmıştı. FN'lerde adayın tipinin etiketle çeliştiği üç olaya bakılınca, aynı gerekçe tutarlı olsun diye FN'lere de uygulandı. Bu yalnızca 62:20.52'yi "takım hatası"ndan "belirsiz sahip"e taşıdı.

## 4. Sonuç tabloları

Olay başına tablo: `olcum24/hata_kategorileri.csv` (80 satır: 57 FN + 23 FP). Satırda kategori, kuralın açıklaması ve bütün ölçümler var.

### 4.1 Kaçırmalar (FN)

| Kategori | T1 | T2 | Birleşik | PAS / TK |
|---|---|---|---|---|
| yanlış topa kilit | 5 | 10 | **15** | 10 / 5 |
| kısa sahiplik / olay filtresi | 9 | 6 | **15** | 13 / 2 |
| tip karışıklığı (PAS↔TK) | 6 | 2 | 8 | 6 / 2 |
| sahiplik mesafesi dışında | 2 | 6 | 8 | 6 / 2 |
| zaman kayması (1–3 sn) | 4 | 2 | 6 | 3 / 3 |
| takım hatası (olası) | 2 | 0 | 2 | 1 / 1 |
| belirsiz sahip | 1 | 0 | 1 | 0 / 1 |
| top yok | 1 | 0 | 1 | 1 / 0 |
| diğer | 0 | 1 | 1 | 1 / 0 |
| **Toplam** | **30** | **27** | **57** | **41 / 16** |

Toplamlar puanlama.md ile aynı: T1 FN 30, T2 FN 27; PAS FN 41, TOP KAYBI FN 16.

"Kısa sahiplik / olay filtresi" altındaki 15 olayın alt nedenleri:

| Alt neden | Sayı |
|---|---|
| `MAX_PASS_GAP_SEC` (önceki sahiplikle boşluk > 3 sn) | 9 (T1 6, T2 3) |
| `MIN_RECEIVE_FRAMES` (alıcı < 4 kare) | 4 |
| `MIN_RECEIVE_FRAMES_LOSS` (rakip < 5 kare) | 1 |
| aynı kişi / ID değişimi birleştirmesi | 1 |

### 4.2 Yanlış olaylar (FP)

| Kategori | T1 | T2 | Birleşik | PAS / TK |
|---|---|---|---|---|
| tip karışıklığı (PAS↔TK) | 6 | 2 | **8** | 2 / 6 |
| zaman kayması (1–3 sn) | 3 | 2 | 5 | 4 / 1 |
| belirsiz sahip | 1 | 3 | 4 | 1 / 3 |
| top yok (interpolasyonla sahiplik) | 1 | 2 | 3 | 1 / 2 |
| takım hatası (iz içi takım değişimi) | 1 | 0 | 1 | 0 / 1 |
| kısa sahiplik / olay filtresi | 1 | 0 | 1 | 1 / 0 |
| diğer (karşılıksız) | 0 | 1 | 1 | 0 / 1 |
| yanlış topa kilit | 0 | 0 | 0 | – |
| **Toplam** | **13** | **10** | **23** | **9 / 14** |

Toplamlar puanlama.md ile aynı: T1 FP 13, T2 FP 10; PAS FP 9, TOP KAYBI FP 14.

Tutarlılık notları:
- 8 tip karışıklığı FN tablosunda 8, FP tablosunda 8 satır olarak görünür. Bunlar 8 olay çiftidir; sistem olayı doğru anda ama yanlış tiple üretti.
- FN tarafındaki 6 zaman kaymasından biri (82:15.36 TK) FP tarafında 82:12.68'deki tahminle eşleşiyor. O tahmin FP tablosunda "tip karışıklığı" olarak sayıldı, çünkü öncelik sırası böyle. Bu yüzden zaman kayması FN'de 6, FP'de 5.
- Yukarıdaki toplamlar 57 ve 23'ü tutuyor. Çelişen sayı yok.

### 4.3 Ne anlama geliyor (betimleyici)

- **İki ana kaçırma kaynağı var: top izi ve sahiplik süreci.** Yanlış topa kilit (15) ile sahiplik mesafesi dışında + top yok (9) birlikte 24 eder. Bunlar topun ya da ayağa yakınlığının hiç görülemediği kaçırmalar (%42).
- Filtrelerin çoğu `MAX_PASS_GAP_SEC`. Bunun ardında genellikle uzun bir sahipliksiz dönem var: top izi yanlış nesnede ya da top oyuncuya 0,45'ten fazla yaklaşmıyor. Yani filtreler de çoğunlukla aynı kökten besleniyor.
- **Sabit kilit dönemleri.** Kare düzeyinde tanım: top izinin saha konumu 1 sn önce ve 1 sn sonra 1 m'den az farklı **ve** (hakem dahil) en yakın kişi nd > 1. T1'de 454 kare, T2'de 444 kare, toplam 9000 karenin **%10**'u.
  - Uzun dönemler: T1'de 62:29.84–62:36.76 (174 kare), saha konumu yaklaşık (31, 6) m; ayrıca 60:04–60:08 ve 61:30–61:33.
  - T2'de 80:01–80:28 arasında birkaç parça (y ≈ 3 m, uzak taç çizgisi boyunca) ve 82:37.00–82:41.28 (108 kare).
  - T2'nin ilk 30 saniyesinde 11 etiket var; 11'i de kaçırıldı ve 9'u "yanlış topa kilit". Kalan ikisi (80:13.92, 80:15.60) aynı dönemin kenarında.
  - "Yanlış topa kilit" sayılan olaylarda, pencerenin 51 karesinin medyan 10'unda bir oyuncunun ayağında (nd < 0,45, güven ≥ 0,3) top izinden uzak başka bir aday var (`alt_aday_kare`). Gerçek top büyük olasılıkla tespit ediliyor ama iz ona geçmiyor.
- Doğru anda üretilen ama yanlış tip alan 8 olayın 6'sında sistem **TOP KAYBI** dedi, etiket PAS. TOP KAYBI tarafının hikâyesi 6. bölümde.

## 5. Dağılım karşılaştırması: kutu yüksekliği ve sahiplik mesafesi

Aynı yöntem: `olcum24/dagilim.py`, tablo `olcum24/dagilim_ozet.csv`.
- **Kutu yüksekliği:** bütün oyuncu (sınıf 0) kutuları.
- **nd:** topun **gerçekten tespit edildiği** karelerde (interpolasyon hariç) en yakın uygun oyuncu (sınıf 0/1).
- **Karşı takım yakınlığı:** sahiplik karelerinde (nd < 0,45), sahibin karşı takımından en yakın oyuncunun nd'si.

| Ölçü | Barcelona v2.1 | İng–Jap v2.1 | İng–Jap v3 |
|---|---|---|---|
| Kare | 9000 | 9000 | 9000 |
| Kutu yüksekliği medyan (Ç1–Ç3) px | **36 (32–42)** | 64 (56–73) | **64 (56–73)** |
| p10–p90 px | 29–50 | 50–82 | 50–81 |
| Medyan, 1080p ölçeğinde | 54 | 64 | 64 |
| Top tespit / bilinen kare | %57 / %73 | %95 / %99,5 | %55 / %70 |
| **Sabit kilit karesi** | **%3,2** | **%56,1** | **%10,0** |
| nd medyan (Ç1–Ç3), tespitli kareler | **0,62 (0,34–1,18)** | 2,45 (1,36–3,61) | **1,09 (0,59–1,99)** |
| nd < 0,45 (sahiplik eşiği içinde) | **%35** | %11 | **%20** |
| nd 0,45–1,0 bandı | %34 | %9 | %27 |
| nd < 1,0 | %70 | %20 | %48 |
| nd medyan, sabit kilit hariç | 0,59 | 1,07 | 0,84 |
| nd < 0,45, sabit kilit hariç | %37 | %26 | %25 |
| 0,45–1,0 bandında top ayak hizasının üstünde (dy < −0,3 boy) | %23 | %32 | **%47** |
| Topun bir oyuncuda olduğu kare (bütün kareler) | %29 | %12 | %18 |
| Sahiplik karelerinde karşı takımdan oyuncu nd < 1,0 | %14 | %17 | %24 |
| Sahiplik karelerinde karşı takımdan oyuncu nd < 0,45 | %3 | %4 | %6 |

![Dağılım karşılaştırması](olcum24_gorseller/dagilim_karsilastirma.png)

Okuma:
- **Kutular İng–Jap'ta daha büyük.** Videonun kendi pikselinde 1,8 kat. Çözünürlük farkı (720p → 1080p) giderildiğinde bile 1080p ölçeğinde medyan 64'e 54 px (1,19 kat); kamera daha yakın. nd oyuncu boyuna bölündüğü için ölçek tek başına nd'yi büyütmez, bu yöndeki etki nd'yi küçültür. Yani **kutu boyu farkı nd'deki farkı açıklamıyor.**
- **nd dağılımı belirgin biçimde sağa kaymış.** v3'te medyan 1,09, Barcelona'da 0,62. Eşik içi kare oranı %20'ye %35. Farkın bir kısmı sabit kilitten geliyor: v3 kilitli karelerin %10'unda, Barcelona %3'ünde.
- Sabit kilit kareleri çıkarıldığında da fark kalıyor: medyan 0,84'e 0,59, eşik içi %25'e %37.
- Kalan farkın belirgin bir izi var. İng–Jap'ta **0,45–1,0 bandında ikinci bir tepe** (≈ 0,7) görülüyor ve bu bandın %27'si (sabit kilit hariç %33) burada. Bu bantta top İng–Jap'ta karelerin %47'sinde ayak hizasının belirgin üstünde, Barcelona'da %23'ünde. Yani top kutunun içinde, bacak/gövde hizasında görülüyor.
- Olası açıklamalar (ölçülmedi): yakın ve yüksek kamera açısında topun oyuncunun önünde/arkasında görünmesi; koşarak top sürerken topun ayaktan uzaklaşması (Görsel 4'te +0,5 sn karesinde nd 0,85); topun havada olması.
- Hangi açıklama doğru olursa olsun, sonuç aynı: **POSS_DIST 0,45 eşiği bu maçta topun ayakta olduğu karelerin daha küçük bir kısmını yakalıyor.** Sahiplik kurulan kare oranı %18, Barcelona'da %29.
- **v2.1'in İng–Jap'taki top izi karelerin %56'sında sabit kilitte.** v2.1'in yerleşik izi topu "bulunmuş" sayıyor (%95 tespit), ama çoğunlukla yanlış nesnede. OLCUM_22'de sistem top izinin yanlış yer oranının yüksek çıkmasıyla tutarlı.
- **Karşı takım yakınlığı İng–Jap'ta daha sık.** Sahiplik karelerinin %24'ünde karşı takımdan bir oyuncu nd < 1,0 içinde; Barcelona'da %14. Belirsiz sahiplik bu maçta daha sık. TOP KAYBI FP'lerinin kaynağı bu (6. bölüm).

## 6. TOP KAYBI neden 0/16?

Tablo: `olcum24/top_kaybi.csv`, özet: `olcum24/top_kaybi_ozet.json`. "Görsel not" sütunu otomatik değil; kontrol karelerine bakılarak elle yazıldı.

### 6.1 16 TOP KAYBI etiketi: sistem o anda ne yaptı?

| Aralık | Etiket | Sistem ne yaptı | Kategori | Görsel not |
|---|---|---|---|---|
| T1 | 60:55.80 | TOP KAYBI dedi, **+1,16 sn** geç (60:56.96) | zaman kayması | 11000A (A) kutusu bir beyaz ve bir lacivert oyuncuyu birlikte kapsıyor (kutu birleşmesi). Sistemin TK'sı rakibin nd < 0,45 olduğu ilk karede (Görsel 6). |
| T1 | 61:14.80 | olay yok | yanlış topa kilit | Top izi taç çizgisine yakın boş zeminde sabit. |
| T1 | 61:18.84 | **PAS dedi** (61:19.56, 11001B→1000B) | tip karışıklığı | Top beyaz 17001A'da. Ham iz 17, M3'te A (17001) ve B (17002) parçalarına bölünmüş. |
| T1 | 61:37.80 | TOP KAYBI dedi, **+1,76 sn** geç | zaman kayması | Top beyaz/lacivert kümede. |
| T1 | 61:56.24 | **PAS dedi** (61:57.24, 10001B→820002B) | tip karışıklığı | Etiket anında top izi yok, kamera hızla kayıyor. |
| T1 | 62:19.40 | olay yok; aday 883000B→1642000B PAS, `kisa_alim` (3 kare) | takım hatası (olası) | Görselde ikili mücadele: lacivert 1642000B ile beyaz 10002A kutuları üst üste. Kural "takım", görsel "belirsiz sahip" diyor. |
| T1 | 62:20.52 | olay yok; aday 883000B→1607000B PAS, `kisa_alim` (2 kare) | belirsiz sahip | Rakip beyaz 5001A az önce yakındı; sistem yalnız iki B oyuncusu gördü. |
| T1 | 62:31.12 | olay yok | yanlış topa kilit | 62:29–62:36 sabit kilit döneminde. |
| T2 | 80:18.84 | olay yok | yanlış topa kilit | 80:01–80:28 kilit dönemi. |
| T2 | 80:23.32 | olay yok | yanlış topa kilit | Aynı dönem (Görsel 1). |
| T2 | 80:29.76 | olay yok | yanlış topa kilit | Aynı dönem. |
| T2 | 80:38.20 | olay yok; aday 89000B→562000A, `bosluk_buyuk` | filtre (MAX_PASS_GAP_SEC) | Uzun top A kalecisine; önceki sahiplikle boşluk > 3 sn. |
| T2 | 80:46.64 | olay yok; aday 9000A→654002B TK, `kisa_kayip` (2 kare) | filtre (MIN_RECEIVE_FRAMES_LOSS) | Lacivert 654002B topu kazanıp koşuyor, ama top ayağın önünde (nd 0,85) ve sahiplik yalnızca 2 kare (Görsel 4). |
| T2 | 81:51.16 | olay yok | sahiplik mesafesi dışında | Top boş alanda serbest; temas eden oyuncu nd < 0,45'e girmiyor. |
| T2 | 82:15.36 | TOP KAYBI dedi, **−2,68 sn** erken (82:12.68) | zaman kayması | Top 487000B ile 11000A arasında, nd 0,59. |
| T2 | 82:20.08 | olay yok | sahiplik mesafesi dışında | Beyaz ve lacivert kutular üst üste; top izi o karede yok. |

Özet:

| Ne oldu | Sayı |
|---|---|
| Yanlış topa kilit | 5 |
| TOP KAYBI üretildi ama zaman kaydı (+1,16, +1,76, −2,68 sn) | 3 |
| PAS dedi (tip karışıklığı) | 2 |
| Filtre (`kisa_kayip` 1, `bosluk_buyuk` 1) | 2 |
| Sahiplik mesafesi dışında | 2 |
| Takım / belirsiz sahip: iki B oyuncusu arasında kısa alım | 2 |

- Etiket tanımı (rakibin **ilk temas** anı) ile sistemin olay anı (rakibin **nd < 0,45 olan ilk sahiplik karesi**) ikili mücadelelerde birbirinden kayıyor. 60:55.80 toleransı yalnızca 0,16 sn aşıyor.
- Aday kayıtlarında T1'de 15, T2'de 9 TOP KAYBI adayı `kisa_kayip` ile reddedildi. Kabul edilenler T1'de 8, T2'de 6 (hepsi FP çıktı). Yani filtre, TK adaylarının çoğunu eliyor.
- Elenen 24 adaydan yalnızca 2'si bir TOP KAYBI etiketinin ±1 sn'sinde (61:18.84 +0,6 sn, 80:46.64 +0,12 sn). 10'u bir **PAS** etiketinin ±1 sn'sinde. Bu 10 adayda mücadeledeki kısa "rakip sahipliği" büyük olasılıkla gerçek bir top kaybı değil: takım arkadaşları arasındaki geçişte top kısa süre karşı takımdan bir oyuncuya atfedilmiş. Kalan 12 adayın ±1 sn'sinde hiç etiket yok. Sayım `top_kaybi_ozet.json` içinde (`kisa_kayip_red_adaylarinin_1sn_icindeki_etiket`).

### 6.2 14 TOP KAYBI FP'si: gerçekte ne?

| Aralık | Zaman | kimden → kime | Kategori | Karşı takım min nd | Görsel not |
|---|---|---|---|---|---|
| T1 | 60:50.92 | 425003A → 1000B | belirsiz sahip | 0,67 | **Oyun dışı kesit içinde**; B analizinde düşen tek FP bu. 425003A kutusundaki oyuncu koyu formalı görünüyor (ham iz 425 A/B karışık). |
| T1 | 60:56.96 | 1000B → 543000A | zaman kayması | 0,17 | Gerçek geçiş gibi görünüyor; etiket 1,16 sn önce (Görsel 6). |
| T1 | 61:05.48 | 437003A → 437004B | takım hatası | 0,41 | Aynı lacivert oyuncu; M3 izi A ve B parçalarına bölmüş (Görsel 3). |
| T1 | 61:08.48 | 437004B → 492000A | tip karışıklığı (etiket PAS) | 0,71 | Eski "sahip" lacivertin kutusu beyaz 684000A ile üst üste; top beyaz 492000A'ya. |
| T1 | 61:22.08 | 1000B → 5001A | top yok | 2,20 | Mücadele; alıcı serisinde top %33 tespitli, interpolasyonla. |
| T1 | 61:39.56 | 10001B → 9001A | tip karışıklığı (etiket PAS) | 0,49 | Eski sahip lacivertin kutusu beyaz 502001A ile üst üste; top beyaz 9001A'ya. |
| T1 | 61:54.08 | 668000A → 10001B | tip karışıklığı (etiket PAS) | 0,74 | Alıcı lacivertin kutusu beyaz 9001A ile üst üste. |
| T1 | 62:49.68 | 1875000A → 2019000B | tip karışıklığı (etiket PAS) | 0,25 | Alıcı lacivertin kutusu beyaz 1554000A ile üst üste (Görsel 2). |
| T2 | 82:10.80 | 1391000A → 1025000B | belirsiz sahip | 0,50 | Kamera kayıyor, top izi kayboluyor. |
| T2 | 82:12.68 | 1453000B → 1439000A | tip karışıklığı (etiket PAS) | 0,44 | Lacivert ve beyaz yan yana; alıcı serisinde top %17 tespitli. |
| T2 | 82:23.48 | 459000A → 1647000B | top yok | 0,56 | Top interpolasyonla; alıcı kutusu beyaz 1534001A ile üst üste. |
| T2 | 82:24.52 | 12000B → 1534001A | diğer | 1,62 | Beyaz 1534001A topu kümeden alıp sürüyor: **gerçek top kaybı gibi**, ±1 sn'de etiket yok. |
| T2 | 82:43.84 | 1725000A → 1705000B | belirsiz sahip | 0,34 | Beyaz ve lacivert üst üste; 1 sn sonra top yine 1725000A'da. |
| T2 | 82:47.32 | 1705000B → 1872000A | tip karışıklığı (etiket PAS) | 0,15 | Eski sahip lacivert, beyaz 1725000A'nın yanında; top beyaz 1872000A'ya. |

"Karşı takım min nd" sütunu: eski sahibin son karesinde ya da olay karesinde (hangisi küçükse), sahip sayılan oyuncunun karşı takımından en yakın oyuncunun nd'si.

- **14 FP'nin 12'sinde** sahip sayılan oyuncunun karşı takımından bir oyuncu da topa nd < 1,0 kadar yakın. Karşılaştırma tabanı: doğru eşleşen 20 olayda bu oran **3/20**.
- 6 tip karışıklığının hepsinde etiket PAS. Kutular üst üste binmiş durumda ve sistem topu karşı takımın oyuncusuna atfediyor. Bu yüzden takım arkadaşları arasındaki bir pas TOP KAYBI oluyor.
- Görselde gerçek top kaybına benzeyen yalnızca iki FP var: 60:56.96 (zaman kayması) ve 82:24.52.

### 6.3 TOP KAYBI teşhisinin özeti

1. **Gerçek top kayıpları ikili mücadelede oluyor.** Bu maçta mücadelede iki oyuncunun kutuları üst üste biniyor. Sahiplik "topa en yakın tek oyuncu" kuralıyla verildiği için top sık sık yanlış oyuncuya atfediliyor. 14 TK FP'sinin 12'sinde karşı takımdan bir oyuncu nd < 1,0 içinde; doğru olaylarda bu 3/20. Bu yüzden FP'lerin çoğu aslında PAS (6'sı doğrudan tip karışıklığı).
2. **TK etiketlerinin 5'i top izinin sabit bir nesneye kilitlendiği dönemlere denk geliyor.** 3'ü TOP KAYBI olarak üretildi ama 1–3 sn kaydı: etiket rakibin ilk teması, sistem rakibin nd < 0,45 ilk karesi; ±1 sn toleransı aşılıyor.
3. Kalan 8 etiketin kaynakları: 2 PAS dedi, 2 filtre, 2 sahiplik mesafesi dışında, 2 kısa alım (yalnızca B oyuncuları görüldü).
4. **Takım ataması tek başına ana neden değil.** Yalnızca 1 FP doğrudan M3'ün iz içi takım değişiminden geliyor (61:05.48). Ancak ham izlerin 90'ı (bunlar bütün kutuların %40'ını taşıyor) M3 tarafından hem A hem B parçalarına bölünmüş. Bu, izleyicinin kimlik değişimi de olabilir, M3 hatası da; burada ayrıştırılmadı.

## 7. Örnek görseller

Çizim anahtarı:
- Kutular: beyaz = A (İngiltere), mavi = B (Japonya), sarı = kaleci, mor = M3 hakemi. Etiket = iz no + takım.
- Kırmızı artı = top izi (gerçek tespit). Turuncu artı = interpolasyonla doldurulmuş top.
- Gri daireler = top adayları. Yeşil çizgi = en yakın uygun oyuncunun ayağına mesafe ve nd.
- Sağ panel: top izi merkezli yakın plan.

1. ![yanlış topa kilit](olcum24_gorseller/1_yanlis_topa_kilit_80-23.32.png)
   80:23.32 TK etiketi. Top izi uzak taç çizgisine yakın boş zeminde kıpırdamıyor (±1 sn'de 0,6 m), en yakın oyuncu nd 2,5. Oyun ve gerçek top ceza sahası çevresinde.
2. ![belirsiz sahip / tip karışıklığı](olcum24_gorseller/2_belirsiz_sahip_tip_karisikligi_62-49.68.png)
   62:49.68 TK FP'si (etiket 62:49.56 PAS). Alıcı sayılan lacivert 2019000B'nin kutusu, topu gerçekte alan beyaz 1554000A ile üst üste (nd 0,03). Takım arkadaşları arası pas TOP KAYBI'na dönüşüyor.
3. ![takım hatası](olcum24_gorseller/3_takim_hatasi_iz_bolme_61-05.48.png)
   61:05.48 TK FP'si. Aynı lacivert oyuncunun izi (437), M3 kararı değişince A (437003) ve B (437004) parçalarına bölünmüş. 0,04 sn arayla "kendinden kendine" TOP KAYBI.
4. ![kısa sahiplik filtresi](olcum24_gorseller/4_kisa_sahiplik_filtresi_80-46.64.png)
   80:46.64 TK etiketi. Lacivert 654002B, beyaz 674000A'dan topu kazanıyor. Top koşarken ayağın önünde (+0,5 sn'de nd 0,85) ve sahiplik yalnızca 2 kare kuruluyor; `MIN_RECEIVE_FRAMES_LOSS = 5` adayı eliyor.
5. ![sahiplik mesafesi dışında](olcum24_gorseller/5_sahiplik_mesafesi_disinda_62-05.24.png)
   62:05.24 PAS etiketi. Top gerçekten tespit ediliyor ve 668000A'nın önünde, ama ±1 sn boyunca hiçbir oyuncu nd < 0,45'e girmiyor (en küçük 0,69). Sahiplik hiç kurulmuyor.
6. ![zaman kayması](olcum24_gorseller/6_zaman_kaymasi_TK_60-55.80.png)
   60:55.80 TK etiketi. Etiket karesinde 11000A kutusu beyaz ve lacivert iki oyuncuyu birlikte kapsıyor. Sistemin TOP KAYBI'sı (1000B→543000A) 1,16 sn sonra, alıcının nd < 0,45 olduğu ilk karede: toleransın 0,16 sn dışında.

Ek: `olcum24_gorseller/dagilim_karsilastirma.png` (5. bölüm).

## 8. Sınırlamalar

- **Otomatik kategorizasyon yanılabilir.** Kurallar öncelik sırasına ve seçilen eşiklere bağlı (nd 1,0, yayılım 3 m, top bilinen 0,5).
  - Bir olayın birden çok nedeni olabilir. Tabloda yalnızca ilk tutan kural görünür. Örnek: bir tip karışıklığının kökü belirsiz sahiplik; bir `bosluk_buyuk` filtresinin kökü önceki yanlış kilit.
  - Gözle bakıldığında kuralla çelişen bir olay var: 62:19.40 (kural "takım hatası", görsel "belirsiz sahip").
  - Bir sınır olay var: 80:13.92 ("sahiplik mesafesi dışında" sayıldı, top izinin doğruluğu belirsiz).
- **Gerçek top konumu bilinmiyor.** Test aralıklarında top GT'si yok. "Yanlış topa kilit" dolaylı bir ölçüt; 15 olayın 10'una gözle bakıldı. Sabit olmayan yanlış kilitler (iz başka bir hareketli nesneye geçtiğinde) bu ölçütle yakalanmıyor. Bunlar "sahiplik mesafesi dışında" ya da "filtre" içinde kalmış olabilir.
- **Gerçek takım bilinmiyor.** "Takım hatası" yalnızca kesin durumda (aynı ham iz) ya da olası olarak (aday tipi etiketle çelişiyor) verildi. Ham izdeki A/B karışımının ne kadarının M3 hatası, ne kadarının izleyici kimlik değişimi olduğu ayrılmadı.
- Görsel notlar tek kişinin 1080p kırpımlara bakarak yaptığı gözlem. Kutular 50–80 px, top 7–10 px. Havadaki top ve üst üste binen oyuncular yorumu zorlaştırıyor.
- **Barcelona karşılaştırması v2.1 hattıyla yapıldı.** v3 Barcelona'da koşturulmadı. Top izleri farklı yöntemlerle kurulduğu için nd dağılımı, oyun ve kamera kadar top izinin doğruluğunu da yansıtıyor. İng–Jap v2.1 satırı bu yüzden eklendi.
- Etiketler doğru kabul edildi. 82:24.52 gibi bazı FP'ler etiketlenmemiş gerçek olaylar olabilir.
- 80 olay, iki aralık, tek maç. Oranlar küçük örneklemden geliyor; güven aralığı verilmedi.

## 9. Oluşturulan dosyalar

- `OLCUM_24_NIHAI_ANALIZ.md` (bu belge)
- `olcum24/`:
  - Betikler: `ortak.py`, `ozellik.py`, `kategori.py`, `dagilim.py`, `top_kaybi.py`, `cizim.py`, `gorsel.py`
  - Çıktılar: `ozellikler.csv`, `hata_kategorileri.csv`, `kategori_ozet.csv`, `dagilim_ozet.csv`, `top_kaybi.csv`, `top_kaybi_ozet.json`
- `olcum24_gorseller/`: `dagilim_karsilastirma.png` ve `1_…6_*.png` (6 örnek)

Mevcut hiçbir dosya değiştirilmedi. `kilitli_test/` içine yazılmadı. Git yalnızca okundu.
