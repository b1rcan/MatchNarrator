# OLCUM_23 — İng–Jap'ta yanlış topa kilitlenme: teşhis, Aday A, Aday B, A+B

Dal: `v3-temel`. Dondurulmuş dosyalara (`takim_gt`, `top_gt`, `kurulum_*`, `ornek_*`) ve TEST_KILIDI aralıklarına dokunulmadı. Takım yöntemi M3 kilitli kaldı. Olay testine geçilmedi.

**`top_gt` artık geliştirme verisidir.** Buradaki iyileşme nihai sonuç değildir; nihai sonuç kilitli aralıktaki olay testidir.

## 0. Sıra ve commit'ler

| Commit | İçerik |
|---|---|
| `76b0a44` | **Kabul kuralı** (`TOP_KABUL_KURALI.md`), deneylerden önce |
| `471fdd8` | **Aday A ön kaydı**: parametreler teşhisten, tek set (`olcum23_top.py: A_PARAM`); kayıtlı iz kopyası; teşhis, oyuncu ve zor negatif betikleri; görsel hata sınıfları |
| `f9f9b81` | **Aday B ön kaydı**: eğitim ayarları (`olcum23_egit.py`), veri hazırlama (`soccernet_top_veri.py`), B taraması (`olcum23_aday_b_tara.py`) |
| (bu commit) | Rapor ve ölçüm çıktıları. B eğitimi epoch 3/50'de bellek baskısıyla durdu (§3.2) |

Kabul kuralı (özet): bir aday ancak şu iki koşulun ikisini de sağlarsa kabul edilir.

- **(a)** İki maçta da sistem seviyesi 10 px isabet tabandan düşmez (Barcelona ≥ 64/96, İng–Jap ≥ 71/128) ve en az bir maçta ≥ 5 kare artar.
- **(b)** Görünmeyen karede yanlış top iki maçta da artmaz (Barcelona ≤ 33/53, İng–Jap ≤ 22/22).

Ölçüm OLCUM_22 ile aynı: aynı ±3 sn parçaları, aynı GT ve aynı ölçütler. Taban bu betikle yeniden üretildi; OLCUM_22 ile birebir aynı.

## 1. Teşhis (yeni top taraması yok; OLCUM_22 önbelleği)

Betikler:

- `olcum23_teshis.py`: hata başına özellikler; çıktısı `olcum23_top/teshis/hatalar.csv`.
- `olcum23_iz.py`: iz kararlarını kare kare kaydeden kopya. Kurallar kapalıyken taban izle 173 parçada, 36 903 karede 0 fark.
- `olcum23_oyuncu.py`: aynı parçalarda oyuncu kutuları. `extract_v2` ayarları kullanıldı: best.pt, sınıf 0–2, conf 0.30, imgsz 960. Yalnız konum gerektiği için `.track` yerine `.predict` çalıştı; 36 903 kare, saniyede yaklaşık 34 kare.

Teşhis kapsamı: sistem seviyesindeki 125 hata.

| Maç | Yanlış yer | Görünmeyen karede top |
|---|---|---|
| Barcelona | 14 | 33 |
| İng–Jap | 56 | 22 |

### 1.1 Sahte nesne ne? (görsel sınıflandırma)

Her hata için sistem konumunun çevresinden işaretsiz yakın plan kırpıldı ve hepsine tek tek bakıldı. Sınıflar `olcum23_top/teshis/hata_sinif.csv` dosyasında; örnek montajlar `olcum23_top/teshis/montaj_*.jpg`.

"Doldurma" (`MAX_INTERP_GAP` ara değerlemesi) satırlarında konum ara değerlemeyle hesaplanmış; iz o karede bir nesne seçmemiş. Tabloda bu satırlar konumda görülen şeyin sınıfıyla sayıldı. Örneğin Barcelona oyuncu ayağı 12'nin 5'i, İng–Jap görünmeyende oyuncu gövdesi 5'in 4'ü ve oyuncu başı 3'ün 2'si doldurma. "Boş çim" satırlarının hepsi doldurma. Kaynak sütunu: `hatalar.csv: kaynak`.

| Sınıf | Barcelona yanlış yer | Barcelona görünmeyende top | İng–Jap yanlış yer | İng–Jap görünmeyende top |
|---|---|---|---|---|
| **Taç çizgisi yakını durağan beyaz nesne** (uzak taç çizgisine 0,5–3 m) | – | – | **25** | **10** |
| Oyuncu ayağı / çorabı | 3 | 9 | 9 | 1 |
| Oyuncu gövdesi / kolu | 2 | 1 | 2 | 5 |
| Oyuncu / yardımcı hakem başı | – | – | 3 | 0 |
| Saha çizgisi (ceza sahası köşesi, boya işaretleri) | 1 | 2 | 3 | 0 |
| Beyaz nokta (penaltı / orta nokta) | 0 | 0 | 0 | 0 |
| Çim üstü logo (Spotify) | 0 | 9 | – | – |
| Yardımcı hakem bayrağı | 2 | 1 | – | – |
| Saha dışı (çömelmiş görevli) | – | – | 2 | 0 |
| İkinci top (GT topu başka yerde; kale ağında, köşe bayrağında) | – | – | 3 | 0 |
| Top benzeri nesne, GT "görünmüyor" (aşağıda GT şüphesi) | 0 | 8 | 0 | 4 |
| Boş çim (ara değerleme) | 6 | 3 | 9 | 1 |
| Diğer | – | – | 0 | 1 |

- **İng–Jap'ın baskın hatası taç çizgisi yakınındaki durağan beyaz nesneler:** 70 hatanın 35'i.
  - Top büyüklüğünde (yaklaşık 5–6 px), hareketsiz beyaz lekeler.
  - 35 hatanın yaklaşık 22'si iki bölgede toplanıyor: (97,4–98,9 m; ~3 m) ve (90 m; 0,6 m). Kalanlar dağınık.
  - 4 üye homografiye göre taç çizgisinden uzakta: E056, E059 ve E060 15–20 m içeride, E068 saha dışında. Kırpmada üçü de bir çizginin hemen altındaki aynı tür lekeye benziyor; o karelerde homografi muhtemelen hatalı.
  - OLCUM_22 önbelleğindeki parçalarda bu hücreler kare 10950–43100 arasında yoğun aday üretiyor. Seyrek zor negatif taramasında maçın ilerleyen bölümlerinde de görülüyorlar.
  - Görüntü çözünürlüğü yedek top ile sabit bir saha nesnesini ayırt etmeye yetmiyor. Belli bir süre görünüp sonra kaybolmaları oyun dışı yedek topa işaret edebilir.
- **Penaltı ve orta nokta hata üretmiyor:** mevcut beyaz nokta kuralı bunları zaten engelliyor.
- **Barcelona'da baskın sahte nesneler:** çim üstüne boyanmış beyaz logo (9) ve oyuncu ayağı (12).

### 1.2 GT şüphesi (dondurulmuş GT değiştirilmedi)

"Görünmeyen karede top" hatalarından bazılarında, sistemin gösterdiği yerde oyundaki top açıkça görünüyor. Bu kareler muhtemelen GT etiketleme hatası:

- Barcelona'da **10** kare (+1 olası). Örnekler: kare 13400 ve 13423'te serbest vuruşta baraj önünde duran top; kare 14901'de orta sahada top.
- İng–Jap'ta **4** kare (+1 olası). Örnek: kare 62001'de korner atacak oyuncunun yanındaki top.

Bu yüzden kabul kuralının (b) ölçütü bir miktar yanlı. Bu karelerde top vermek doğru olabilir, ama "yanlış top" sayılıyor. Kurala dokunulmadı. Liste `hata_sinif.csv` dosyasının `gt_suphe` sütununda.

### 1.3 Kilit süresi, sahte konumun hareketi, reddedilen gerçek top

Kilit süresi, hata karesinin çevresinde izin aynı sahte konumda (≤ 25 px) kalarak ardışık seçim yaptığı süredir.

Tabloda n hata karesi sayısıdır, bağımsız kilit sayısı değil. Birkaç hata aynı kilide düşebiliyor: taç yakını 35 hata 34 kilit, Barcelona logo 9 hata 5 kilit, İng–Jap saha çizgisi 3 hata 1 kilit. Kilit süresi piksel tabanlı (≤ 25 px) olduğu için kamera kayarken kısa çıkabilir.

| Maç | Sınıf | n | Kilit süresi (sn), medyan [çeyrekler] | Sahte konumun yayılımı (m), medyan [çeyrekler] | Kilitte en yakın oyuncu (px), medyan |
|---|---|---|---|---|---|
| İng–Jap | taç yakını durağan nesne | 35 | **3,7** [1,8–5,5], en çok 8,1 | **0,6** [0,3–1,6] (**sabit**) | 250 [91–425] |
| İng–Jap | saha çizgisi (ceza sahası köşesi) | 3 | 10,5 | 0,35 (sabit) | 8 |
| İng–Jap | oyuncu ayağı | 7 | 0,3 [0,2–0,8] | 0,5 (oyuncuyla hareketli) | 0 |
| Barcelona | çim logosu | 9 | 5,6 [5,5–7,2] | 0,85 (sabit) | 137 [69–201] |
| Barcelona | oyuncu ayağı | 7 | 0,6 [0,4–0,7] | 0,9 (hareketli) | 0 |

- Taç yakını kilitlerin 13/35'i ölçüm penceresinin başında başlıyor (iz pencere başında "kayıp" başlar). Bu kilitlerin gerçek süresi tablodakinden uzun.
- **Kilide giriş yolu** (taç yakını, 35 hata; "doğrudan" = kilit başı ile segment başı arasında ≤ 3 kare; tam eşitlikle 15/20):
  - 16'sı yeniden yakalamada doğrudan sahte nesneyle başlıyor. Durağan nesne `DOGRULAMA_KARE`'yi (0,4 sn'de 3 isabet) kolayca dolduruyor.
  - 19'u iz sürerken, sahte nesne pencereye girince ona geçerek başlıyor.
- **Dedektör gerçek topu bulmuş ama iz reddetmiş:**
  - İng–Jap'ta yanlış yer karelerinin **31/56**'sında dedektör GT'ye ≤ 10 px bir aday vermiş. 30'unda iz bu adayı **pencere dışı** diye reddetmiş; 1'inde o karede homografi yok.
  - Reddedilen gerçek top izden medyan **37 m** uzakta; pencere 2 m + 35 m/s × 1 kare = 3,4 m. Reddedilen gerçek top adayının güveni medyan 0,55.
  - Barcelona'da 5/14 (hepsi pencere dışı; güven medyan 0,28).
- **Gerçek top kontrolü** (isabet karelerinde, Aday A gerekçesi için):
  - Topun en yakın oyuncuya uzaklığı: %95'i 61 px (Barcelona 720p) ve 100 px (İng–Jap 1080p); en çok 115 / 133 px.
  - Topun 1 m içinde durağan kalma süresi: %95'i 1,4 / 2,95 sn.
  - Duran topta durağanlık 2,2–7,8 sn'ye çıkıyor. Bu sırada bir oyuncu genelde topun yanında (0 px); bir örnekte 58 px uzakta.

**Sonuç:** Kilitlenmenin nedeni iz kuralının yapısı. Top "biliniyor" durumundayken iz yalnız 3,4 m'lik pencereye bakıyor. Sahte nesne her 0,5 sn'de en az bir aday ürettiği sürece iz hiç "kayıp" durumuna düşmüyor. Dedektörün başka yerde verdiği gerçek top da bu yüzden reddediliyor.

## 2. Aday A — takılı kalma kontrolü (eğitim yok)

Kod: `olcum23_iz.py` (`A` sözlüğü). Parametreler `olcum23_top.py: A_PARAM` içinde, gerekçeleriyle birlikte, ölçümden önce `471fdd8` ile commit'lendi. `top_gt` üzerinde tarama yapılmadı; tek set ölçüldü.

| Kural | Parametre | Teşhisteki gerekçe |
|---|---|---|
| **Durağan ve oyuncusuz:** iz son 2 sn boyunca 1,5 m içinde kaldıysa ve bu sürede hiçbir oyuncu kutusuna 100 px'ten yakın olmadıysa izi bırak | 2,0 sn; 1,5 m; 100 px @1080p (Barcelona 66,7 px) | Sahte kilitler medyan 3,7–5,6 sn ve yayılımın %75'i 1,6 m. Gerçek topun durağanlığının %95'i ≤ 2,95 sn; durağan gerçek topta oyuncu yanında. Gerçek topun oyuncuya uzaklığının %95'i ≤ 100 px @1080p. |
| **Oyuncusuz:** iz 4 sn boyunca hiçbir oyuncuya 100 px yaklaşmadıysa izi bırak | 4,0 sn | Uzun pas yaklaşık 2–3 sn sürer. (Bu ölçümde hiç tetiklenmedi, §2.2.) |
| **Yasak bölge:** bırakılan konumun çevresi yeniden yakalamaya ve iz geçişine kapalı | 2,0 m; 60 sn | Sahte konumun yayılımının %75'i 1,6 m. Sıcak noktalar dakikalarca kalıyor. Kilitlerin 19/35'i iz sürerken geçişle başladı. |
| **Yeniden yakalama:** hazır aday izler arasında oyuncuya yakın olan önce seçilir | – | Kilitlerin 16/35'i doğrudan yeniden yakalamada başladı. |

### 2.1 Sonuç (`top_gt`, sistem seviyesi, 10 px)

| Maç | Seviye | İsabet | Yanlış yer | Kaçırma | Görünmeyende yanlış top |
|---|---|---|---|---|---|
| Barcelona | taban | 64/96 [57–75] | 14/96 | 18/96 | 33/53 [49–74] |
| Barcelona | **A** | **64/96** [57–75] | 14/96 | 18/96 | **29/53** [41–67] |
| İng–Jap | taban | 71/128 [47–64] | 56/128 | 1/128 | 22/22 [85–100] |
| İng–Jap | **A** | **77/128** [51–68] | 50/128 | 1/128 | **21/22** [78–99] |

Duran top kırılımı:

| Maç | Kırılım | İsabet: taban → A |
|---|---|---|
| Barcelona | yalnız duran_top | 4/7 → 4/7 |
| Barcelona | duran_top hariç | 60/89 → 60/89 |
| İng–Jap | yalnız duran_top | 7/15 → 6/15 |
| İng–Jap | duran_top hariç | 64/113 → 71/113 |

Görünmeyende yanlış top, duran_top hariç: Barcelona 26/45 → 24/45.

**Kabul kuralına göre:**

- (a) Barcelona 64 ≥ 64, İng–Jap 77 ≥ 71 ve +6 ≥ 5 → **sağlandı**.
- (b) 29 ≤ 33 ve 21 ≤ 22 → **sağlandı**.
- **A KABUL.**

Değişen karelerin hepsi (`tahminler_taban.csv` / `tahminler_A.csv`):

- **Düzelenler (13 kare):**
  - İng–Jap'ta 8 yanlış yer → isabet; hepsi taç yakını durağan nesne.
  - İng–Jap'ta 1 görünmeyende top → boş (taç yakını nesne).
  - Barcelona'da 4 görünmeyende top → boş; hepsi çim logosu.
- **Bozulanlar (2 kare):** İng–Jap kare 62614 ve 62644, isabet → yanlış yer. Aynı duran top anı:
  - Top 2 sn'den uzun durağan kaldı ve bu sürede hiçbir oyuncu 100 px içine girmedi; A gerçek topu kare 62608'de "durağan" diye bıraktı.
  - Ardından kale çevresindeki başka bir beyaz nesneyi (muhtemelen ikinci top) yakaladı.
  - Bu, A'nın bilinen bedeli: oyuncular uzaktayken uzun süre duran top.

**Maliyet:** İz kodu kare başına yaklaşık 0,3 ms ekliyor. Aynı çalıştırmada taban 0,59 / 0,92 ms, A 0,91 / 1,24 ms (Barcelona / İng–Jap). Mutlak değer o anki makine yüküne bağlı; ilk ölçümde, GPU işleri sürerken, taban 2,6 / 3,6 ms ve A 2,9 / 3,9 ms çıktı.

### 2.2 Sınırlar (bağımsız denetimden)

- **İstatistiksel güç zayıf.** +6 isabet, 8 düzelen ve 2 bozulan kareden geliyor. Eşleştirilmiş McNemar kesin testi p = 0,109; Wilson aralıkları da çakışıyor. Kabul kuralı sayıya bakıyor ve sağlandı, ama fark anlamlı değil.
- **Parametreler örneklem içi.** Oyuncu mesafesi eşiği (100 px ≈ İng–Jap isabet karelerinin %95'lik değeri 99,6 px) ve durağanlık süreleri aynı `top_gt`'nin kareleriyle seçildi. Kurallara uygun, çünkü tarama yapılmadı. Yine de A'nın `top_gt` sonucu bağımsız bir kestirim değil; bağımsız sınama kilitli olay testi.
- **Ölçümde fiilen yalnız durağanlık kuralı çalıştı.** Bütün bırakmalar "durağan" kuralından geldi: Barcelona 6, İng–Jap 32.
  - **"Oyuncusuz 4 sn" kuralı hiç tetiklenmedi.**
  - Yasak bölge her ±3 sn parçasında sıfırlanıyor; parçalar çoğunlukla 6 sn. Bu yüzden 60 sn süre burada denenmedi. Sürekli çalışan hatta yasak bölgenin gerçek topu engelleme etkisi ölçülmedi.
- **Kodun pencere koşulu rapordaki tanımdan sıkı.** Kural tam 2 sn önceki karede (±1 kare) de bir seçim olmasını istiyor. Seyrek aday üreten bir sahte nesnede kural gecikebilir. Denetçinin araçlandırmasına göre gevşek bir koşul 18 seçim karesinde daha bırakırdı. Ölçülen, ön kayıtlı koddur; değiştirilmedi.
- **Küçük notlar:**
  - Homografi olmayan karelerde (yedek dal) yasak bölge uygulanmıyor.
  - Oyuncu kutusu olmayan kare "oyuncusuz" sayılıyor.
  - Sonuç sınıfı değişmeden konumu değişen 25 kare var. Örneğin İng–Jap 34123–36763'te A, bir sahte nesneden başka bir sahte nesneye geçiyor.

A oyuncu kutularına ihtiyaç duyuyor. Asıl hatta bunlar zaten üretiliyor (`extract_v2` oyuncu izi), ayrı bir maliyet yok. Bu ölçümde kutular `olcum23_oyuncu.py` ile ayrıca üretildi.

## 3. Aday B — yalnız-top modeli: **TAMAMLANMADI (eğitim bellek baskısıyla durdu)**

### 3.1 Hazırlanan veri (ön kayıt `f9f9b81`)

**SoccerNet-Tracking train:**

- Hugging Face `SoccerNet/SN-Tracking-2023`, `train.zip`, 9 575 523 385 bayt. SHA-256 `1a185032…db5b` yayımlanan LFS hash'iyle aynı.
- 57 dizi, 1920×1080, 25 fps. Yalnızca 3 oyundan geliyor (gameID 4, 6, 9).
- `soccernet_top_veri.py`, ayarlar: 5 karede bir kare, tohum 0.
- Bölme oyun bazında: doğrulama = gameID 9.
- Top izleri `gameinfo.ini`'deki `ball;…` satırlarından; ikinci top da pozitif sayıldı. Atılan kutu 0.

| Bölüm | Pozitif parça | Negatif parça |
|---|---|---|
| Eğitim (gameID 4, 6) | 5243 | 5242 |
| Doğrulama (gameID 9) | 2822 | 2822 |

- Top kutusu: genişlik medyan 14 px [11–18], yükseklik 13 px [11–17]. İng–Jap'ta uzaktaki top yaklaşık 5–6 px, yani bu veriden daha küçük.
- Kontrol: rastgele pozitiflerde kutu topun üstünde. Bir örnekte kutu topun hemen yanında; hızlı topta etiket gecikmesi olabilir.

**Zor negatifler** (`olcum23_zor_negatif.py`): **625 parça** (İng–Jap 579, Barcelona 46).

- İki maçtan 2 sn'de bir kare örneklendi (İng–Jap 1763, Barcelona 1119 kare). Aynı dedektör ve dilimleme çalıştı.
- Sahada aynı 1 m hücrede ≥ 15 örnek karede ve ≥ 120 sn boyunca aday üreten "sıcak noktalar" seçildi (İng–Jap 39, Barcelona 3 hücre). Bu noktaların çevresinden 640 parça kesildi; parçada başka güçlü aday (≥ 0,25) varsa parça atlandı.
- Kodla doğrulandı (denetçi de bağımsız doğruladı):
  - top_gt + takim_gt karelerine en kısa uzaklık İng–Jap 5,08 sn, Barcelona 9,48 sn.
  - Kilitli aralıklara en kısa uzaklık 6,0 sn.
- İçerik (montaj `C:/Users/gorur/veri/top_zor_negatif/kontrol/montaj.jpg`): taç yakını küçük beyaz lekeler, kenardaki mikrofon, kale dibindeki şişe, kesikli boya işaretleri, yardımcı hakem; Barcelona'da penaltı noktası çevresi.
- **Riskler:**
  1. Taç yakını lekelerin bir kısmı oyun dışı yedek top olabilir. Bunları negatif saymak modele uzaktaki küçük topu bastırmayı öğretebilir.
  2. İng–Jap zor negatiflerinin 26'sı kilitli aralığa ≤ 30 sn, 59'u ≤ 60 sn yakın. Bunlar aynı maçtaki aynı sabit nesneler; B'nin kilitli olay testindeki sonucu bu yüzden iyimser olabilir.

### 3.2 Eğitim ve durma noktası

Ön kayıtlı ayarlar (`olcum23_egit.py`):

- yolov8s.pt (COCO), imgsz 640, **50 epoch**, batch 16, patience 10, seed 0, workers 2, önbellek yok.
- Kontrol noktası SoccerNet doğrulama bölümüyle seçilecekti.
- Süre ölçümü: %10 eğitim 30,2 sn, tam doğrulama 64,6 sn. Buradan epoch başına tahmin 6,1 dk, 50 epoch için 5,1 sa çıktı; 7 saatin altında olduğu için **epoch düşürülmedi**. Gerçek hız daha yüksekti: epoch başına eğitim 2:37, doğrulama dahil yaklaşık 3,6 dk, yani 50 epoch ≈ 3 sa.

**Durma:**

- 2026-12-11 14:06'da, **epoch 3/50'nin eğitim kısmı bitmiş, doğrulaması sürerken**, Claude Code arka plan işini sistem belleği kritik düzeye düştüğü için durdurdu. Komutun kendisinde bir hata yok.
- O sırada makinede başka uygulamalar da çalışıyordu (Dart/Flutter, Antigravity, Chrome; Godot kapatılmıştı).
- Aynı nedenle bu çalışmada daha önce SoccerNet indirmesi ve zor negatif taraması da birer kez durdu. İkisi de kaldığı yerden tamamlandı.
- Eğitime bağlı zincir (hız ölçümü → B taraması → B ve A+B ölçümü) aynı anda durduruldu ve **hiç çalışmadı**.

Tamamlanan epoch'lar (SoccerNet doğrulama, `runs/top_b/egitim/results.csv`):

| Epoch | Kesinlik | Duyarlılık | mAP50 | mAP50-95 |
|---|---|---|---|---|
| 1 | 0,441 | 0,465 | 0,308 | 0,105 |
| 2 | 0,615 | 0,473 | 0,445 | 0,158 |

Ön kayıtlı eğitim tamamlanmadığı için 2 epoch'luk ağırlıkla **B ölçülmedi**; bu, ön kayıttan farklı bir deney olurdu. **B ve A+B için kabul kararı yok.** Kare/sn ölçümü de yapılmadı. Not: best.pt YOLOv8n boyutunda (8,2 GFLOPs), YOLOv8s ise 28,6 GFLOPs; dilimli çıkarımın daha yavaş olması bekleniyor.

**Devam etmek için** (ayarlar `args.yaml`'da korunuyor, kaldığı epoch'tan sürer):

```
.venv\Scripts\python.exe -c "from ultralytics import YOLO; YOLO('runs/top_b/egitim/weights/last.pt').train(resume=True)"
.venv\Scripts\python.exe olcum23_aday_b_tara.py --model runs/top_b/egitim/weights/best.pt --hiz
.venv\Scripts\python.exe olcum23_aday_b_tara.py --model runs/top_b/egitim/weights/best.pt
.venv\Scripts\python.exe olcum23_top.py --aday B AB
```

Bellek baskısı sürerse bu adımlar ön planda bir terminalde çalıştırılmalı. Claude Code'un arka plan işlerini bellek baskısında durdurması, oturum `CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1` ortam değişkeniyle başlatılarak kapatılabilir.

## 4. Özet

| Aday | Barcelona sistem isabet | İng–Jap sistem isabet | Görünmeyende yanlış top (B / İJ) | Kabul |
|---|---|---|---|---|
| taban | 64/96 | 71/128 | 33/53 / 22/22 | – |
| **A** | 64/96 | **77/128** (+6) | **29/53 / 21/22** | **KABUL** (fark istatistiksel olarak anlamlı değil, p = 0,109) |
| B | – | – | – | **ölçülmedi** (eğitim epoch 3/50'de bellek baskısıyla durdu) |
| A+B | – | – | – | **ölçülmedi** |

Ham dedektör seviyesi: taban ve A'da aynı (Barcelona 45/96, İng–Jap 77/128); A dedektörü değiştirmiyor.

**Yapılmayanlar ve karar bekleyenler:**

- A varsayılan hatta (`events_v2.py`) **alınmadı**. Kabul edildi, ama varsayılan yapılması ayrı karar (`TOP_KABUL_KURALI.md`). Ayrıca A'nın 60 sn yasak bölgesi ve "oyuncusuz" kuralı bu ölçümde denenmiş olmadı (§2.2).
- B / A+B: eğitimin devam ettirilmesi gerekiyor (§3.2).
- GT şüphesi listesi (§1.2): dondurulmuş GT değiştirilmedi. Gözden geçirilip geçirilmeyeceği kullanıcının kararı.
- Olay testine geçilmedi.

**Çıktılar:**

- `olcum23_top/teshis/`: hatalar.csv, hata_sinif.csv, iz_sabitlik.csv, montajlar.
- `olcum23_top/sonuc_{taban,A}.json`, `olcum23_top/tahminler_{taban,A}.csv`.
- `olcum23_top/egitim_bilgi.json`, `olcum23_top/egitim_log.txt`.
- `olcum23_top/zor_negatif/ozet.json`.
- Commit dışı (büyük ya da yeniden üretilebilir): oyuncu kutuları (`olcum23_top/oyuncu/`, 23 MB), zor negatif tarama önbelleği, `runs/top_b/`, `C:/Users/gorur/veri/`.
