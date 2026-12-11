# OLCUM_23 — İng–Jap'ta yanlış topa kilitlenme: teşhis, Aday A, B, B2, C, A+C; GT gözden geçirme aracı

Dal: `v3-temel`. Dondurulmuş dosyalara (`takim_gt`, `top_gt`, `kurulum_*`, `ornek_*`) ve TEST_KILIDI aralıklarına dokunulmadı. Takım yöntemi M3 kilitli kaldı. Olay testine geçilmedi.

**`top_gt` artık geliştirme verisidir.** Buradaki iyileşme nihai sonuç değildir; nihai sonuç kilitli aralıktaki olay testidir.

## 0. Sıra ve commit'ler

| Commit | İçerik |
|---|---|
| `76b0a44` | **Kabul kuralı** (`TOP_KABUL_KURALI.md`), deneylerden önce |
| `471fdd8` | **Aday A ön kaydı**: parametreler teşhisten, tek set (`olcum23_top.py: A_PARAM`); kayıtlı iz kopyası; teşhis, oyuncu ve zor negatif betikleri; görsel hata sınıfları |
| `f9f9b81` | **Aday B ön kaydı**: eğitim ayarları (`olcum23_egit.py`), veri hazırlama (`soccernet_top_veri.py`), B taraması (`olcum23_aday_b_tara.py`) |
| `6e3b1a8` | Rapor ilk sürümü. B eğitimi epoch 3/50'de bellek baskısıyla durdu (§3.2) |
| `c45d4c1` | **Aday C ve B2 ön kaydı**: C kuralları ve parametreleri (`olcum23_iz.py`, `olcum23_top.py: C_PARAM`), B2 veri süzmesi (`olcum23_b2_veri.py`, `olcum23_top/b2_sicak_sinif.csv`), GT gözden geçirme aracı (`top_gt_gozden.py`, `top_gt_v11_oku.py`), `--gt v11` ölçüm seçeneği |
| `b1712fb` | C ve A+C ölçümü; bağımsız denetimden düzeltmeler: `--gt` sıra hatası, v11 tamlık kaydı, `hiz_b2` anahtarı, montaj betiği |
| `6923c23` | GT aracına 30 görünür kontrol karesi |
| `f3a00cf`, `d9ba0b4` | B2 için Colab: veri paketi, SHA-256, defter |
| `d48df86` | GT v11 sonucu ve kontrol tutarlılığı (§6.1) |
| `382a12a` | B2 eğitimi Colab'da bitti; `best.pt` yerele alındı, SHA-256 doğrulandı (§4.1) |
| (bu commit) | B2 ve A+B2 ölçümü: **RET** (§4.2); erken durdurma açıklaması (§4.1); bütün adaylar v11 ile (§4.3) |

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

## 3. Aday B — yalnız-top modeli: **TAMAMLANMADI (eğitim bellek baskısıyla durdu); yerine B2 (§4)**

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

## 4. Aday B2 — temiz başlangıç (veri süzüldü; eğitim kullanıcıda, ön planda)

B'nin 3 epoch'luk yarım eğitimi kullanılmıyor. B2 aynı ön kayıtlı ayarlarla sıfırdan eğitilecek: yolov8s.pt, imgsz 640, 50 epoch (7 sa sınırı), batch 16, patience 10, seed 0, **workers 2, cache False**. Yalnız zor negatif kümesi değişti. SoccerNet parçaları aynı (eğitim 10 485, doğrulama 5644).

**Süzme** (`olcum23_b2_veri.py`):

- Sıcak nokta (1 m saha hücresi) başına sınıflandırma yapıldı: her hücreden 3 işaretsiz yakın plan kırpmaya bakıldı (`olcum23_top/b2_kontrol/sicak_*.jpg`). Sınıflar ve gerekçe `olcum23_top/b2_sicak_sinif.csv` dosyasında.
- **yedek_top** (çıkarıldı): taç ya da kale çizgisi yakınında, durağan, top görünüşlü küçük yuvarlak beyaz nesne. Homografi sapmasıyla çizgiden birkaç metre içeri düşenler de bu sınıfta (ör. 3 m ve 6 m'deki hücreler; görüntüde nesne çizginin hemen yanında).
- **Kalanlar**: Barcelona'da çim üstü boya işaretleri; İng–Jap'ta kenar mikrofonları, kale dibindeki şişe ve havlular, direk dibi, köşeli düz beyaz nesne (kâğıt ya da bardak benzeri).
- Ayrıca **kilitli aralıklara 30 sn'den yakın** parçalar çıkarıldı.
- Montajlar `olcum23_b2_montaj.py` ile yeniden üretilebilir. İlk kez scratchpad'de aynı kodla üretilip sınıflandırma ona bakılarak yapıldı, sonra kopyalandı; yeniden üretim birebir aynı. Bir hücrede (93,3) 2 parça var.

| Maç | Önceki | Çıkan: yedek top | Çıkan: kilide < 30 sn | (ikisi birden) | **Kalan** | Kalan sınıflar |
|---|---|---|---|---|---|---|
| Barcelona | 46 | 0 | 0 | 0 | **46** | boya işareti 46 |
| İng–Jap | 579 | 467 | 22 | 21 | **111** | ekipman 90, diğer 21 |
| Toplam | 625 | 467 | 22 | 21 | **157** | |

- Kalan parçalarda kilitli aralığa en kısa uzaklık 70 sn, GT karelerine 5,56 sn.
- **Not:** Zor negatiflerin %75'i yedek top sınıfındaydı. B2'nin zor negatif etkisi B'ye göre çok daha zayıf; SoccerNet'in top içermeyen parçaları (5242) aynı kalıyor.
- Belirsiz iki hücre (İng–Jap 55,68 ve 56,68; taç dışında kesikli işaretlerin arasında kompakt beyaz nesne) çekingen davranılarak yedek top sayıldı.
- Bırakılanlar arasında en belirsizleri 6,40 (siyah direk dibinde beyaz nesne, 24 parça) ve 79,68 (mikrofon dibindeki beyaz parça). Bu çözünürlükte top olmadıkları kesinleştirilemiyor.
- **Sızıntı riski sürüyor:** kalan 111 İng–Jap negatifi aynı maçın sabit nesneleri (mikrofon, şişe, havlu). Bu nesneler kilitli aralıkta da görünecek; 30 sn kuralı yalnız zamansal yakınlığı kaldırıyor. B2'nin olay testindeki sonucu bu yüzden iyimser olabilir.

Eğitim ve ölçüm komutları §8'de. **Sonuç: B2 ve A+B2 RET (§4.2).**

### 4.1 Eğitim yeri: Google Colab

B2 eğitimi yerelde değil Colab'da yapılacak. Ayarlar aynı: yolov8s.pt, imgsz 640, 50 epoch (7 sa kuralı), batch 16, patience 10, seed 0, deterministic, workers 2, cache yok. ultralytics sürümü yereldekiyle aynı: 8.4.175. Torch ve GPU Colab'ınki olacak; bu yüzden sonuç yerel eğitimle bit düzeyinde aynı olmaz. GPU adı, sürümler ve batch, `egitim_bilgi_b2.json` dosyasına yazılıyor. Batch 16'dan değiştirilirse burada raporlanacak. ultralytics zaten nominal batch 64'e gradyan biriktiriyor.

**Veri paketi** (`olcum23_colab_paket.py`; özet `olcum23_top/colab_b2_veri.json`):

- `top_b2.zip`: **32 573 dosya** (data.yaml dahil), **1 960 934 276 bayt** (~1,96 GB). Sıkıştırmasız; veri 1 955 764 062 bayt.
- SHA-256: `02e57e8890d0943eabc005533d3ef59f8b74559d8193ad0aa8084cbcfa16a3b4`.

| Klasör | Dosya |
|---|---|
| `images/train` | 10 485 |
| `labels/train` | 10 485 |
| `images/val` | 5644 |
| `labels/val` | 5644 |
| `zor/images` | 157 |
| `zor/labels` | 157 (boş) |

- Yollar zip içinde göreli. `data.yaml`'da `path` yok; ultralytics, yaml'ın bulunduğu klasörü kök sayıyor.
- Zip yerelde açılıp ultralytics ile tarandı: eğitim 10 642 görüntü (5243 pozitif), doğrulama 5644 (2822 pozitif), bozuk 0.

**Defter:** `colab_egit_b2.ipynb`.

- Drive'ı bağlar; zip'i `/content`'e kopyalayıp SHA-256'sını doğrular ve dosya sayılarını kontrol eder.
- GPU adını ve sürümleri yazdırır; ultralytics 8.4.175'i kurar.
- Önce süre ölçümü, sonra tam eğitim yapar. Proje klasörü Drive'da (`MyDrive/futbol_b2/runs/egitim_b2`); ultralytics `last.pt`'yi her epoch sonunda oraya yazar.
- Bağlantı koparsa bir devam hücresi var. Sonunda `best.pt`, `last.pt`, `results.csv`, `args.yaml` ve `egitim_bilgi_b2.json` Drive'da kalır; `best.pt`'nin SHA-256'sı da yazdırılır.

**Colab MCP** (`googlecolab/colab-mcp`): README'deki yolla kuruldu (`pip install uv`, ardından `uvx git+https://github.com/googlecolab/colab-mcp` yapılandırması, `claude mcp add-json` ile yerel kapsamda). İlk bağlantı 30 sn'lik zaman aşımına takıldı, çünkü paket ilk kez git'ten derleniyordu. Önbellek ısıtılınca `claude mcp list` "Connected" verdi. Araçları bu oturumda yüklenmedi; Claude Code yeniden başlatılınca gelir. README'ye göre sunucu tarayıcıda açık bir Colab oturumuna köprü kuruyor. Bu yüzden eğitim için asıl yol defter.

**Eğitim sonucu (Colab):**

- Eğitim Colab'da bitti. Drive'daki eğitim klasörünün adı, defterin beklediği `egitim_b2` değil, **`egitim`** çıktı: `MyDrive/futbol_b2/runs/egitim/...` (kullanıcının bildirimi). Defterde `AD = 'egitim_b2'`, `best.pt` içindeki eğitim argümanlarında da `name: egitim_b2` kayıtlı; farkın nedeni incelenmedi.
- `best.pt` Drive'dan indirildi (22 517 930 bayt). SHA-256 `a314d4a642ceeffe37adc34ebb6084ddc23a5f215dc5f8e39ae14dd257c4812e`; indirilen dosyada da yerel kopyada da bu değer çıktı.
- Kopyanın yeri `runs/top_b/egitim_b2/weights/best.pt`. Yarıda kalan eski B eğitimine (`runs/top_b/egitim/`) dokunulmadı. `runs/` git dışında; ağırlık commit'lenmedi.
- `results.csv`, `args.yaml` ve `egitim_bilgi_b2.json` yerelde yok. Eğitim argümanları ve epoch geçmişi `best.pt`'nin içinden okundu (`train_args`, `train_results`; ultralytics bunları ağırlıkla birlikte saklıyor). Colab GPU adı ağırlıkta kayıtlı değil; doğrulanmadı.
- **Kullanılan ayarlar** (`train_args`): yolov8s.pt, epochs 50, **patience 10**, batch 16 (ön kayıtla aynı; artırılmadı), imgsz 640, workers 2, seed 0, deterministic, cache False, AdamW lr0 0,002 (ultralytics otomatik), close_mosaic 10, AMP açık, ultralytics 8.4.175. Toplam eğitim süresi 3586 sn (≈ 1 sa).

**Neden 37. epoch'ta durdu: erken durdurma.** Doğrulama ölçütü (fitness = mAP50-95) en yüksek değerine **epoch 27**'de ulaştı (0,2539; mAP50 0,609, kesinlik 0,706, duyarlılık 0,591). Sonraki 10 epoch'ta (28–37) bu değer aşılmadı; en yakını epoch 34 (0,2524). patience 10 dolunca ultralytics eğitimi 37'de durdurdu ve `best.pt` olarak epoch 27'nin ağırlıklarını bıraktı. Bu bir hata ya da Colab kopması değil, ön kayıtlı ayarın (patience 10, `olcum23_egit.py`) beklenen davranışı.

- Bir yan sonuç: `close_mosaic 10` son 10 epoch'ta (41–50) mozaiği kapatacaktı. Eğitim 37'de durduğu için mozaiksiz evreye hiç girilmedi.

| Epoch | 1 | 5 | 10 | 20 | 27 (en iyi) | 30 | 34 | 37 (son) |
|---|---|---|---|---|---|---|---|---|
| mAP50-95 | 0,157 | 0,176 | 0,219 | 0,230 | **0,254** | 0,237 | 0,252 | 0,249 |
| mAP50 | 0,444 | 0,478 | 0,543 | 0,556 | **0,609** | 0,580 | 0,608 | 0,600 |

### 4.2 Sonuç: B2 ve A+B2 **RET** (dondurulmuş `top_gt` = v10, sistem seviyesi, 10 px)

| Maç | Aday | İsabet | Yanlış yer | Kaçırma | Görünmeyende yanlış top | Duran top isabet | Duran top hariç isabet | Ham isabet | Ham yanlış yer |
|---|---|---|---|---|---|---|---|---|---|
| Barcelona | taban | 64/96 [57–75] | 14 | 18 | 33/53 [49–74] | 4/7 | 60/89 | 45/96 | 43 |
| Barcelona | A | 64/96 [57–75] | 14 | 18 | 29/53 [41–67] | 4/7 | 60/89 | 45/96 | 43 |
| Barcelona | **B2** | **36/96** [28–47] | 5 | **55** | 9/53 [9–29] | 0/7 | 36/89 | 25/96 | 21 |
| Barcelona | **A+B2** | **36/96** [28–47] | 5 | **55** | 8/53 [8–27] | 0/7 | 36/89 | 25/96 | 21 |
| İng–Jap | taban | 71/128 [47–64] | 56 | 1 | 22/22 [85–100] | 7/15 | 64/113 | 77/128 | 51 |
| İng–Jap | A | 77/128 [51–68] | 50 | 1 | 21/22 [78–99] | 6/15 | 71/113 | 77/128 | 51 |
| İng–Jap | **B2** | **86/128** [59–75] | **15** | 27 | **10/22** [27–65] | 7/15 | 79/113 | 69/128 | 24 |
| İng–Jap | **A+B2** | **86/128** [59–75] | **15** | 27 | **10/22** [27–65] | 7/15 | 79/113 | 69/128 | 24 |

**Karar (kabul kuralı `76b0a44`):**

- **B2: RET.** (a) koşulu Barcelona'da bozuluyor: isabet 64 → 36 (−28). İng–Jap'taki +15 (71 → 86) bunu telafi etmiyor; kural iki maçta da düşüş olmamasını istiyor. (b) koşulu iki maçta da sağlanıyor (Barcelona 33 → 9, İng–Jap 22 → 10), ama (a) tek başına reddi gerektiriyor.
- **A+B2: RET.** Aynı gerekçe: Barcelona 64 → 36.

**Ne oldu (teşhis; karar değil):**

- **İng–Jap (1080p):** B2 yanlış yeri 56 → 15'e, görünmeyende yanlış topu 22 → 10'a indiriyor. Ham dedektörde de yanlış yer 51 → 24. Bedeli kaçırma 1 → 27. Yani B2 sahte nesnelere daha az yanıt veriyor, ama gerçek topu da daha sık kaçırıyor; net isabet +15.
- **Barcelona (720p):** Ham isabet 45 → 25, kaçırma 18 → 55. Duran topların hiçbiri (0/7) bulunamıyor. B2 bu videoda gerçek topun çoğunu görmüyor.
- **Olası açıklama (sınanmadı):** B2 yalnız SoccerNet parçalarıyla (1080p yayın görüntüsü) ve zor negatiflerle eğitildi. 720p'de top piksel olarak daha küçük ve daha bulanık, ve eğitim verisinde bu ölçek yok. Bu bir hipotez; çözünürlüğe bağlı bir ölçüm yapılmadı.
- **Hız:** Dedektör süresi değişmiyor (aynı mimari). `hiz_b2.json`: best.pt 23,3 / 17,0 ms/kare, B2 22,2 / 17,1 ms/kare (Barcelona / İng–Jap).

### 4.3 Bütün adaylar, gözden geçirilmiş GT (v11) ile (bilgi amaçlı; karar v10 ile)

v11: 76/76 kare gözden geçirildi; dosya SHA-256'sı `76c35aa7…a3d3a5`. Ölçüm betiğinin kaydettiği değer `12849669…de5127e`; aradaki fark, betiğin satır sonlarını normalize ederek hash almasından geliyor (`etiket_ortak.sha256`). v11'de "görünür" kare sayısı arttığı için paydalar büyüyor (Barcelona 96 → 116, İng–Jap 128 → 130) ve görünmeyen kare sayısı azalıyor (53 → 33, 22 → 19).

| Maç | Aday | İsabet | Yanlış yer | Kaçırma | Görünmeyende yanlış top | Duran top isabet | Ham isabet | Ham yanlış yer |
|---|---|---|---|---|---|---|---|---|
| Barcelona | taban | 69/116 [50–68] | 22 | 25 | 20/33 [44–75] | 5/8 | 51/116 | 53 |
| Barcelona | A | 69/116 [50–68] | 22 | 25 | 16/33 [33–65] | 5/8 | 51/116 | 53 |
| Barcelona | C | 70/116 [51–69] | 22 | 24 | 16/33 [33–65] | 5/8 | 51/116 | 53 |
| Barcelona | A+C | 70/116 [51–69] | 22 | 24 | 16/33 [33–65] | 5/8 | 51/116 | 53 |
| Barcelona | B2 | 40/116 [26–44] | 7 | 69 | 3/33 [3–24] | 0/8 | 27/116 | 28 |
| Barcelona | A+B2 | 40/116 [26–44] | 6 | 70 | 3/33 [3–24] | 0/8 | 27/116 | 28 |
| İng–Jap | taban | 71/130 [46–63] | 58 | 1 | 19/19 [83–100] | 7/15 | 77/130 | 53 |
| İng–Jap | A | 77/130 [51–67] | 52 | 1 | 18/19 [75–99] | 6/15 | 77/130 | 53 |
| İng–Jap | C | 70/130 [45–62] | 59 | 1 | 13/19 [46–85] | 5/15 | 77/130 | 53 |
| İng–Jap | A+C | 71/130 [46–63] | 58 | 1 | 13/19 [46–85] | 5/15 | 77/130 | 53 |
| İng–Jap | B2 | 86/130 [58–74] | 15 | 29 | 10/19 [32–73] | 7/15 | 69/130 | 26 |
| İng–Jap | A+B2 | 86/130 [58–74] | 15 | 29 | 10/19 [32–73] | 7/15 | 69/130 | 26 |

- Kabul kuralı v11'e uygulansaydı da kararlar değişmezdi: A İng–Jap'ta +6 ve görünmeyende yanlış top iki maçta da azalıyor; C İng–Jap'ta −1; A+C'de +5 yok; B2 ve A+B2 Barcelona'da −29.
- Barcelona'da v10'da "görünmüyor" olan 20 kare v11'de görünür (§6.1). Tabanın bu 20 karedeki yanıtı: 5 isabet, 8 yanlış yer, 7 kaçırma. Yani v10'da "görünmeyende yanlış top" sayılan karelerin bir kısmı aslında gerçek topa doğru yanıttı; bir kısmı ise görünür topun yanlış yerde bulunmasıydı. İng–Jap'ta görünür'e dönen 2 karede taban 2'sinde de yanlış yerde.

## 5. Aday C — yedek top yasağı ve hareketsiz izde pencere dışı geçiş (eğitimsiz, CPU)

Kod: `olcum23_iz.py` (`C` sözlüğü). Parametreler `olcum23_top.py: C_PARAM` içinde, gerekçeleriyle, ölçümden önce `c45d4c1` ile commit'lendi. `top_gt`'de tarama yapılmadı, tek set ölçüldü. C kapalıyken iz tabanla aynı (`--esdeger`: 173 parça, 36 903 kare, 0 fark).

| Kural | Parametre | Gerekçe |
|---|---|---|
| **Yedek top:** aday taça 3,5 m'den yakın (saha dışı +1 m pay dahil; daha dışarısını mevcut iz zaten eliyor) ve aynı noktada (≤ 1,5 m) ≥ 2 sn boyunca aday veriyorsa, aralar ≤ 0,5 sn olmak üzere, yedek top sayılır. İz bu adayı ne bilinen durumda seçer ne yeniden yakalamada kullanır. | 3,5 m; 2,0 sn; 1,5 m; 0,5 sn | Taç yakını sahte nesnelerin homografiye göre taça uzaklığı ~3,0 m'de toplanıyor; 35 hatanın 31'i < 3,5 m, 2 m ile yalnız 11'i. Tanımdaki 2 m ile çelişki kullanıcıya soruldu ve 3,5 m seçildi. **Uyarı:** teşhis CSV'si (`hatalar.csv`) `top_gt` hatalarından üretildi; bu yüzden eşik, A'daki gibi örneklem içi (§2.2). Tarama yapılmadı, ama `top_gt` sonucu bağımsız bir kestirim değil. 2 sn kullanıcı tanımı. 1,5 m = kilit yayılımının %75'i. 0,5 sn = `TOP_KAYIP_SN`. |
| **Koruyucu koşul** (kullanıcı tanımında yoktu): zincirin herhangi bir karesinde bir oyuncu kutusu 100 px @1080p (Barcelona 66,7 px) içindeyse yedek sayılmaz. | 100 px | Taça yakın duran gerçek topun (korner, taç atışı) yanında oyuncu var (0–58 px). Sahte nesnelerde en yakın oyuncu medyan 250 px. |
| **Geçiş:** iz bu segmentte ≥ 2 sn'dir varsa ve son 2 sn'deki seçimleri 1,5 m içindeyse (hareketsiz) ve pencere dışında ≥ 3 isabetli, aralar ≤ 0,4 sn, fiziksel hızla tutarlı (2 m + 35 m/s·dt) bir aday zinciri varsa ize geçilir. Zincirin kareleri geri doldurulur. | 2,0 sn; 1,5 m; 3 kare; 0,4 sn | "Hareketsiz" tanımı A ile aynı. 3 kare ve 0,4 sn, yeniden yakalama doğrulamasıyla aynı. Teşhis: gerçek top 31/56 karede pencere dışı diye reddedilmişti. |

### 5.1 Sonuç (dondurulmuş `top_gt` = v10, sistem seviyesi, 10 px)

| Maç | Aday | İsabet | Yanlış yer | Kaçırma | Görünmeyende yanlış top | Duran top isabet | Duran top hariç isabet | İz ms/kare |
|---|---|---|---|---|---|---|---|---|
| Barcelona | taban | 64/96 [57–75] | 14 | 18 | 33/53 [49–74] | 4/7 | 60/89 | 0,30 |
| Barcelona | A | 64/96 [57–75] | 14 | 18 | 29/53 [41–67] | 4/7 | 60/89 | 0,33 |
| Barcelona | **C** | 65/96 [58–76] | 14 | 17 | 29/53 [41–67] | 4/7 | 61/89 | 1,00 |
| Barcelona | **A+C** | 65/96 [58–76] | 14 | 17 | 29/53 [41–67] | 4/7 | 61/89 | 0,41 |
| İng–Jap | taban | 71/128 [47–64] | 56 | 1 | 22/22 [85–100] | 7/15 | 64/113 | 0,39 |
| İng–Jap | A | 77/128 [51–68] | 50 | 1 | 21/22 [78–99] | 6/15 | 71/113 | 0,48 |
| İng–Jap | **C** | **70/128** [46–63] | 57 | 1 | **16/22** [52–87] | 5/15 | 65/113 | 0,95 |
| İng–Jap | **A+C** | 71/128 [47–64] | 56 | 1 | **16/22** [52–87] | 5/15 | 66/113 | 0,75 |

Ham dedektör seviyesi hepsinde aynı: Barcelona 45/96, İng–Jap 77/128. C dedektörü değiştirmiyor.

İz süreleri makine yüküne çok bağlı. Kod düzeltmesinden sonraki ikinci çalıştırmada (tahminler birebir aynı) süreler:

| Aday | Barcelona (ms/kare) | İng–Jap (ms/kare) |
|---|---|---|
| taban | 0,45 | 1,02 |
| A | 0,72 | 1,07 |
| C | 0,99 | 2,20 |
| A+C | 1,12 | 2,37 |

C'nin ek maliyeti çoğunlukla yedek top bayraklarının ön hesabından geliyor; kare başına 1–2 ms'nin altında, dilimli dedektörün yanında küçük. Kesin bir ek süre vermiyorum. §2.1'deki A süreleri ilk çalıştırmadandır.

**Kabul kuralına göre:**

- **C: RET.** (a) İng–Jap isabeti 71'den 70'e düştü. (b) sağlandı (29 ≤ 33, 16 ≤ 22).
- **A+C: RET.** (a) İng–Jap 71 ≥ 71 ve Barcelona 65 ≥ 64, ama hiçbir maçta ≥ +5 yok. (b) sağlandı.
- Varsayılan yapılmadı. A, bu ölçümde de tek kabul edilen aday.

### 5.2 Neden geçmedi (değişen kareler; teşhis amaçlı, aday değil)

Taban → C arasında İng–Jap'ta 10 kare düzeldi, 11 kare bozuldu.

- **Düzelenler:**
  - İng–Jap'ta 9 yanlış yer → isabet (8 taç yakını, 1 saha çizgisi: 44576) ve 1 yanlış yer → kaçırma (37506, boş çim).
  - Görünmeyende yanlış top → boş: 5 taç yakını, 1 top benzeri (69321; §1.2'deki GT şüphesi listesinde, köşe bayrağı yanında top).
  - Barcelona'da 4 logo karesi düzeldi, 1 kaçırma isabet oldu.
- **Bozulanlar (11 kare, hepsi isabet ya da kaçırma → yanlış yer):** 20295, 22833, 29064, 38898, 50529, 61107, 62614, 65710, 65761, 65856, 66020.
- **Kuralları tek tek kapatarak** tam ölçüm yaptım. Bu yalnız teşhis; `top_gt`'ye göre yeni bir aday seçmek için kullanılmadı ve kullanılamaz. Bağımsız denetçi aynı sayıları buldu.
  - **Yalnız geçiş kuralı** (yedek top kapalı): 11 bozulanın 10'u bu kuraldan. Gerçek top kısa süre durağan kalınca, örneğin duran top anında (65710, 65856, 66020: `duran_top_2620_2650`) ya da oyunda top ayakta beklerken, pencere dışındaki tutarlı bir zincire geçiliyor. Bu zincir başka bir nesne; hata 300–1200 px. Bu kural yalnız açıkken 19440 da bozuluyor.
  - **Yalnız yedek top kuralı** (geçiş kapalı):
    - İng–Jap 75/128 (+4), yanlış yer 49, kaçırma 4, görünmeyende 17/22. Barcelona 64/96, görünmeyende 29/53.
    - Düzelen 6 kare: 11021, 12214, 20717, 32561, 34070, 40701.
    - Bozulan 2 kare: 62614 ve 62644. Bunlar A'nın da bozduğu, gerçek topun uzun süre oyuncusuz durduğu duran top anı.
    - Yanlış yer → kaçırma olan 3 kare: 23802, 24458, 37506.
- **Sonuç:**
  - "Hareketsiz iz + pencere dışı ≥ 3 kare tutarlı aday" koşulu, sahte kilidi gerçek top beklemesinden ayırmaya yetmiyor. Oyuncu parçaları ve ikinci top da 0,4 sn içinde 3 tutarlı aday verebiliyor.
  - Yalnız yedek top kuralı bu veride kuralı geçemezdi (+4 < +5), ama net etkisi olumlu. Bu bilgi `top_gt` sonucuna bakılarak elde edildi; bu yüzden aday yapılamaz. Ancak yeni bir ön kayıtla ve bağımsız veride sınanabilir.
- **Kod notları (denetimden; etkileri ölçülmedi):**
  - Geçişte yalnız zincirin isabet kareleri geri dolduruluyor; aradaki kareler sahte izin konumunu koruyor.
  - A+C'de C'nin geçişi A'nın bırakmasından önce çalışıyor, bu yüzden terk edilen sahte nokta A'nın yasak bölgesine girmiyor.
  - Yedek top bayrağı 2 sn'lik geçmiş gerektirdiği için her ±3 sn parçasının ilk 2 sn'sinde çalışamıyor.

## 6. GT gözden geçirme aracı (v11)

Araç: `top_gt_gozden.py`. Ayrı bir Sonnet ajanı yazdı; kodu ben okudum, bağımsız denetçi de inceledi (`--kontrol` çalıştırıldı; GUI açılmadı). Dondurulmuş `top_gt.csv`'ye dokunmuyor; açılışta SHA-256'sı doğrulanıyor.

- **Gözden geçirilecek kareler:** `gorunmuyor` ya da `emin_degil` olan **76 kare**:

  | Maç | gorunmuyor | emin_degil |
  |---|---|---|
  | Barcelona | 53 | 1 |
  | İng–Jap | 22 | 0 |

- **Kontrol kareleri (30):** "görünür" etiketli karelerden sabit tohumla (2311) her maçtan 15 kare aynı karışık sıraya eklendi; ekranda hedef karelerden ayırt edilemiyor. Toplam 106 kare. Kontrol karelerinin yeni etiketi v11'e **yazılmaz**; görünür satırlar dondurulmuş etiketle kopyalanır. Yeni etiketler yalnız etiketleyicinin tutarlılığını ölçmek için `olcum_setleri/top_gt_v11_kontrol.csv`'ye yazılır. Mantık GUI açılmadan sahte bir ilerleme dosyasıyla sınandı: 106 benzersiz kare, her maçtan 15 kontrol, v11'e sızma 0.
- **Sıra:** karışık, sabit tohum 23. Sıra `olcum_setleri/top_gt_v11_ilerleme.json` dosyasına yazılır; araç kaldığı yerden devam eder.
- **Körlük:** ekranda yalnız `i/N | maç` ve tuş ipucu var. Eski etiket, kare numarası, katman (duran top) ve sistem çıktısı gösterilmez; araç `olcum22_top` ve `olcum23_top` dosyalarını okumaz. Araya görünür kontrol kareleri karıştırıldığı için bir karenin eski etiketi artık sıradan çıkarılamıyor (106 karenin 30'u görünür).
- **Tuşlar `top_etiket.py` ile aynı:** sol tık = top merkezi, N = görünmüyor, U = emin değilim, Z = geri al, +/− = büyüteç, S/Esc = kaydet ve çık. Kilitli kare kontrolü `KareOkuyucu` içinde.
- **Çıktı:** `olcum_setleri/top_gt_v11.csv`. 300 satırın tamamını içerir: 224 görünür satır aynen kopyalanır; yeniden etiketlenen satırlarda `gozden=1`. Dosya her işlemden sonra tam olarak yeniden yazılır.
- `--ozet`: eski → yeni durum matrisini ve kontrol karelerindeki tutarlılığı verir. `--kontrol`: GUI açmadan sayıları gösterir.

### 6.1 Gözden geçirme sonucu (v11) ve etiketleyici tutarlılığı

Gözden geçirme 76 hedef karenin tamamında bitti. Kaynak: kullanıcının `top_gt_gozden.py --ozet` çıktısı; aynı dosyalardan yeniden çalıştırınca birebir aynı çıktı.

**Hedef kareler** (eski → yeni):

| Maç | Hedef | → görünür | → görünmüyor | → emin değil |
|---|---|---|---|---|
| Barcelona: görünmüyor | 53 | **19** | 33 | 1 |
| Barcelona: emin değil | 1 | **1** | 0 | 0 |
| İng–Jap: görünmüyor | 22 | **2** | 19 | 1 |

- v11 toplamı: 300 satır; 246 görünür, 52 görünmüyor, 2 emin değil (v10'da 224 / 75 / 1).
- Dosyalar ve SHA-256:
  - `olcum_setleri/top_gt_v11.csv`: `76c35aa7e3e3a26fd45ee6ee6cc87e7cf50bc981ff4887126df03ed380a3d3a5`
  - `top_gt_v11_kontrol.csv`: `c0868ba90f482b8a770c29ed595f8419f9de5c8ca0c14d947e41ef26842a1ee3`
  - `top_gt_v11_ilerleme.json`: `6d1b25adde60f5cee91b82871afbe5488320b9cfc2e749fd88db7c7e5c7eeda4`
- **Teşhisteki GT şüphesiyle (§1.2) karşılaştırma:**
  - Barcelona'da şüpheli 11 karenin 6'sı görünür'e döndü. Dönmeyenler: 8105, 8309, 13004, 13400, 13423 (13400 ve 13423 baraj önündeki serbest vuruş topu).
  - İng–Jap'ta şüpheli 5 karenin hiçbiri dönmedi; görünür'e dönen 2 kare şüphe listesinde değildi.
  - Benim şüphem, sistemin gösterdiği konumun yakın plan kırpmasına bakılarak oluşmuştu. Kör gözden geçirme ise tam kareye ve kendi gözüne dayanıyor. Bu iki kaynak her durumda aynı sonucu vermiyor. Kabul kararı yine v10 ile.

**Kontrol kareleri** (30 görünür kare; dondurulmuş konuma göre):

| Maç | Etiketlenen | Yine görünür | Görünmüyor dendi | Uzaklık medyanı | ≤ 5 px | ≤ 10 px | En çok |
|---|---|---|---|---|---|---|---|
| Barcelona | 15/15 | 14 | 1 | 1,0 px | 14 | 14 | 2,2 px |
| İng–Jap | 15/15 | 13 | 2 | 3,3 px | 10 | 11 | 642,7 px |
| **Toplam** | **30/30** | **27** | **3** | **1,5 px** | **24** | **25** | 642,7 px |

- Tutarlılık 10 px ölçüm eşiğinde **25/30 (%83)**. Barcelona 14/15; İng–Jap 11/15.
- Sapan kareleri tek tek görüntüde inceledim; kırpmalar işaretsiz:
  - **İng–Jap 37506 (642,7 px): tıklanan nesne kalecinin beyaz kramponu; yedek top değil.**
    - Dondurulmuş GT topu orta noktaya koyuyor (saha 52,4; 33,3 m). Kare bir santra anı: iki takım kendi yarı sahasında, beyaz formalı oyuncu topun yanında bekliyor.
    - Komşu karelere bakıldı (−75 … +75 kare). Orta noktadaki nesne +75 karede santra vuruşuyla hareket ediyor, yani gerçek top o. Dondurulmuş GT doğru.
    - Yeni tık sarı formalı kalecinin ayaklarında (saha 30,4; 36,5 m; taça uzak). Komşu karelerde orada top yok; beyaz olan kalecinin kramponu.
    - Bu nesne yedek top ya da teşhisteki taç yakını sahte nesne değil.
    - Not: aynı kare C analizinde "yanlış yer → kaçırma" olan 37506.
  - **İng–Jap 22190 (156,4 px):** GT topu beyaz formalı oyuncunun ayağında gösteriyor; top yakın planda açıkça görünüyor. Yeni tık orta çizgi yanındaki başka bir beyaz formalı oyuncunun ayaklarında; orada top görünmüyor. Etiketleme hatası.
  - **İng–Jap 67832 (8,6 px):** aynı top; 10 px içinde.
  - **"Görünmüyor" denen 3 kontrol karesi:**
    - Barcelona 8569: top ceza sahası çizgisinin köşesinde, küçük ama görünüyor. Kaçırılmış.
    - İng–Jap 50640 ve 62709: top oyuncu gövdesinin ya da kolunun önünde. Yakın planda ayırt etmek güç; belirsiz.
- **Okuma:**
  - Konum tutarlılığı yüksek: 27 görünür kontrolün 25'i ≤ 10 px, medyan 1,5 px.
  - Hataların hepsi top ile oyuncu ayağı/kramponu karışmasından ya da küçük topun gözden kaçmasından geliyor.
  - 30 kontrolün 1'inde gerçek top görünür olduğu hâlde "görünmüyor" dendi. Bu, v11'de görünmüyor kalan karelerin bir kısmında da top olabileceğini gösteriyor; 30 karelik örnek oranı sağlam kestirmek için küçük.
  - v11, v10'un yerine geçmiyor; ek bilgi olarak ayrıca raporlanacak (§6).

## 7. Özet

| Aday | Barcelona sistem isabet | İng–Jap sistem isabet | Görünmeyende yanlış top (B / İJ) | Kabul |
|---|---|---|---|---|
| taban | 64/96 | 71/128 | 33/53 / 22/22 | – |
| **A** | 64/96 | **77/128** (+6) | **29/53 / 21/22** | **KABUL** (fark istatistiksel olarak anlamlı değil, p = 0,109) |
| B | – | – | – | **bırakıldı** (eğitim epoch 3/50'de bellek baskısıyla durdu; yerine B2) |
| A+B | – | – | – | **bırakıldı** |
| C | 65/96 | 70/128 (−1) | 29/53 / 16/22 | **RET** ((a) İng–Jap düştü) |
| A+C | 65/96 | 71/128 (0) | 29/53 / 16/22 | **RET** ((a) ≥ +5 yok) |
| B2 | **36/96** (−28) | **86/128** (+15) | 9/53 / 10/22 | **RET** ((a) Barcelona düştü) |
| A+B2 | **36/96** (−28) | **86/128** (+15) | 8/53 / 10/22 | **RET** ((a) Barcelona düştü) |

Ham dedektör seviyesi taban, A, C ve A+C'de aynı (Barcelona 45/96, İng–Jap 77/128): bu adaylar dedektörü değiştirmiyor. B2 dedektörü değiştiriyor (ham 25/96, 69/128). Tablodaki bütün sayılar dondurulmuş GT (v10) ile; v11 sonuçları §4.3'te, kararları değiştirmiyor.

**Yapılmayanlar ve karar bekleyenler:**

- A varsayılan hatta (`events_v2.py`) **alınmadı**. Kabul edildi, ama varsayılan yapılması ayrı karar (`TOP_KABUL_KURALI.md`). Ayrıca A'nın 60 sn yasak bölgesi ve "oyuncusuz" kuralı bu ölçümde denenmiş olmadı (§2.2).
- B2 / A+B2: ölçüldü ve reddedildi (§4.2). Sonradan (post hoc), kullanıcı kararıyla ayrı bir kural ön kayda alındı: `TOP_MODEL_SECIM_KURALI.md` (video yüksekliği ≥ 1000 px → B2, aksi halde best.pt; A her iki durumda açık). Bu kural `top_gt`'ye bakılarak kurulduğu için bu ölçümle doğrulanmış sayılmaz; doğrulaması yalnız kilitli olay testinde yapılır. B2'yi ≥ 1000 px'te kullanmak, kabul kuralındaki "reddedilen aday varsayılan yapılmaz" ilkesinden bilinçli bir sapmadır; B2'nin reddi geçerli kalır.
- GT gözden geçirmesi (v11): tamamlandı (§6.1). Dondurulmuş GT değiştirilmedi; ölçümler bundan sonra v10 ve v11 ile ayrı raporlanacak.
- Olay testine geçilmedi.

**Çıktılar:**

- `olcum23_top/teshis/`: hatalar.csv, hata_sinif.csv, iz_sabitlik.csv, montajlar.
- `olcum23_top/sonuc_{taban,A,C,AC,B2,AB2}{,_v11}.json`, `olcum23_top/tahminler_{taban,A,C,AC,B2,AB2}{,_v11}.csv`, `olcum23_top/hiz_b2.json`.
- `olcum23_top/b2_sicak_sinif.csv`, `olcum23_top/b2_veri_ozet.json`, `olcum23_top/b2_kontrol/`.
- `olcum23_top/egitim_bilgi.json`, `olcum23_top/egitim_log.txt`.
- `olcum23_top/zor_negatif/ozet.json`.
- Commit dışı (büyük ya da yeniden üretilebilir): oyuncu kutuları (`olcum23_top/oyuncu/`, 23 MB), zor negatif tarama önbelleği, `runs/top_b/`, `C:/Users/gorur/veri/`.

## 8. Kullanıcının sırayla çalıştıracağı komutlar (ön planda, proje kökünden, PowerShell)

Arka planda iş başlatılmadı. GPU adımlarını (2–4) ön planda bir terminalde çalıştır. Bellek için başka ağır uygulamaları kapatman iyi olur.

```
# 1) GT gözden geçirme (GPU yok; 76 + 30 kontrol = 106 kare, istediğin zaman bölerek)
.venv\Scripts\python.exe top_gt_gozden.py --kontrol
.venv\Scripts\python.exe top_gt_gozden.py
.venv\Scripts\python.exe top_gt_gozden.py --ozet

# 2) B2 eğitimi: Colab'da colab_egit_b2.ipynb ile (§4.1). Bitince Drive'dan
#    MyDrive/futbol_b2/runs/egitim/weights/best.pt dosyasını (Drive'da klasör adı "egitim" çıktı) indirip şuraya koy:
#    runs\top_b\egitim_b2\weights\best.pt   (YAPILDI; SHA-256 a314d4a6...812e doğrulandı, §4.1)
#    Yerel eğitim yedeği:
#    .venv\Scripts\python.exe olcum23_egit.py --data C:/Users/gorur/veri/top_parca_v1/data_b2.yaml --ad b2

# 3) B2 hız ölçümü ve iki maçın taranması (~2-3 sa)
.venv\Scripts\python.exe olcum23_aday_b_tara.py --model runs/top_b/egitim_b2/weights/best.pt --ad b2 --hiz
.venv\Scripts\python.exe olcum23_aday_b_tara.py --model runs/top_b/egitim_b2/weights/best.pt --ad b2

# 4) Ölçüm: iki GT ile ayrı ayrı (v11 yoksa yalnız --gt v10)
.venv\Scripts\python.exe olcum23_top.py --aday taban A C AC B2 AB2 --gt v10 v11
```

Eğitim yarıda kesilirse kaldığı yerden sürdürmek için:

```
.venv\Scripts\python.exe -c "from ultralytics import YOLO; YOLO('runs/top_b/egitim_b2/weights/last.pt').train(resume=True)"
```
