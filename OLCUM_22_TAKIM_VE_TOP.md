# OLCUM_22 — Takım ataması (son kurulum) ve top ölçümü

Dal: `v3-temel`. Bu raporda yöntem, model ya da eşik değiştirilmedi; top iyileştirmesine geçilmedi.

## 0. Commit zinciri ve dondurma

| Commit | İçerik |
|---|---|
| `dc7b143` | `takim_kurulum.py` arama listesi düzeltmesi + pencere açmayan tuş testi (`takim_kurulum_tus_testi.py`) |
| `975e2a9` | Etiketler donduruldu: `takim_gt.csv`, `top_gt.csv`, `kurulum_eng_jpn.json`, `kurulum_barcelona.json`; SHA-256 → `olcum_setleri/etiket_hash.txt` |
| `0bca188` | Ön kayıt: nihai takım yöntemi **M3** (`TAKIM_YONTEM_KILIDI.md`); `takim_degerlendir.py` dondurulmuş hash kontrolü, kurulum notu ve M4 notu betikten |
| (bu commit) | Barcelona yeniden değerlendirme çıktısı, `olcum22_top.py`, top ölçüm çıktıları, bu rapor |

Dondurulmuş SHA-256 (satır sonu normalize, `etiket_ortak.sha256`):

```
43b31f915be5684e6faf39eaffa56e3944248c19bb43d9e9d22c3b7738d35988  kurulum_barcelona.json
c3a090b14dad5ba4e025e233397ba2651f52b637d82e83772b1547aefa45d5a2  kurulum_eng_jpn.json
5389c0a0ed5339bdd81ccae23ef0281b9a23af55c4a53b12d090a5eed8217f3c  takim_gt.csv
21b89d8a5d8a0a8735adf79fd3ecff7e53f9584dd0351ea8a57be6a1bd85a322  top_gt.csv
```

`takim_degerlendir.py` (`gt_yukle`, `kurulum_yukle`) ve `olcum22_top.py` (`gt_oku`) dosyayı okurken bu hash'i doğrular; uyuşmazsa durur. Ölçümler bitince dört dosyanın hash'i yeniden hesaplandı, değişmemişti.

## 1. Takım ataması

### 1.1 Ön kayıt (önce kilit, sonra değerlendirme)

- Nihai yöntem **M3**: taban, kurulum üzerinde birini-dışarıda-bırak (LOO) doğruluğu en yüksek M1/M2 varyantı (eşitlikte listedeki ilk; mevcut kural), üstüne iz oylaması. Kilit `0bca188` ile commit'lendi; Barcelona ancak ondan sonra **bir kez** yeniden değerlendirildi. Sonuçtan sonra yöntem ya da parametre değiştirilmedi.
- **M4 değerlendirme dışı.** M4 yalnız kaleci kararlarını ceza sahası tarafı ön bilgisiyle düzeltir. M3 ilk değerlendirmede GT kalecilerinin hepsini doğru buldu (Barcelona A kaleci 2/2, B kaleci 6/6; İng–Jap B kaleci 5/5), M4 de hiçbir örnekte M3'ten farklı karar vermedi. M4 tabloda bilgi için duruyor; seçime girmiyor. Değerlendirme akışı değiştirilmedi.
- **Kurulum notu (betikten yazılır, her çalıştırmada korunur):** "Barca kalecisi icin yalnizca 1, Espanyol oyuncusu icin 4 ornek bulundu." Barcelona `--eksik-kurulum` ile çalıştırıldı; raporda EKSIK KURULUM diye işaretli.

### 1.2 Sonuçlar (pencere ±2 sn, GT 150/maç, değerlendirilen n: Barcelona 139, İng–Jap 148)

Barcelona kurulumu (son hâl): A 5, B 4, A kaleci 1, B kaleci 5, hakem 5. İlk çalışmada (`e97d460`, 2026-11-30) B kaleci 2 örnekti; arada değişen yalnızca bu.

| Maç | Çalışma | Yöntem | Doğruluk | %95 GA | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|---|---|---|---|
| Barcelona | ilk (B kaleci 2) | M0 | 0.827 | 0.756–0.881 | 59/59 | 56/57 | 0/2 | 0/6 | 0/15 | – |
| Barcelona | ilk (B kaleci 2) | M3 (taban M1_lr) | 0.878 | 0.813–0.922 | 48/59 | 56/57 | 2/2 | 6/6 | 10/15 | – |
| Barcelona | **yeniden (son kurulum)** | M0 | 0.827 | 0.756–0.881 | 59/59 | 56/57 | 0/2 | 0/6 | 0/15 | – |
| Barcelona | **yeniden (son kurulum)** | **M3 (nihai, taban M1_lr)** | **0.878** | **0.813–0.922** | 48/59 | 56/57 | 2/2 | 6/6 | 10/15 | – |
| Barcelona | yeniden (son kurulum) | M4 (değerlendirme dışı) | 0.878 | 0.813–0.922 | 48/59 | 56/57 | 2/2 | 6/6 | 10/15 | – |
| İng–Jap | önceki (2026-11-30, korundu) | M0 | 0.777 | 0.703–0.837 | 56/59 | 59/61 | – | 0/5 | 0/14 | 0/9 |
| İng–Jap | önceki (2026-11-30, korundu) | **M3 (nihai, taban M1_knn)** | **0.932** | **0.880–0.963** | 58/59 | 60/61 | – | 5/5 | 14/14 | 1/9 |
| İng–Jap | önceki (2026-11-30, korundu) | M4 (değerlendirme dışı) | 0.932 | 0.880–0.963 | 58/59 | 60/61 | – | 5/5 | 14/14 | 1/9 |

İki Barcelona çalışmasındaki 150 örneğin kararları tek tek karşılaştırıldı:

- M0, M1_knn, M1_lr, M2_knn, M3 ve M4'te farklı karar **0**.
- M2_lr'de **1** karar değişti: A_takimi doğru sayısı 51→52, doğruluk 0.871→0.878.
- M3 tabanı yine M1_lr. LOO doğrulukları M1_lr/M2_lr 0.882→0.900 ve M1_knn/M2_knn 0.765→0.850 oldu; seçim değişmedi.

İng–Jap'ın kurulumu ve GT'si değişmedi. Bu yüzden yeniden çalıştırılmadı; sonuç `onceki_sonuc()` ile alındı. Bu fonksiyon pencere, GT etiketleri ve kurulum sayımı aynı değilse durur. Tam tablolar ve karışıklık matrisleri `olcum_setleri/takim_degerlendirme.md` dosyasında.

### 1.3 Barça A → hakem karışıklığı

**Değişmedi.** M3'te GT A_takimi örneklerinin **11/59**'u hakem tahmin edildi; ilk çalışmada da 11/59'du ve aynı 11 örnekti. Ters yönde GT hakem → A_takimi 5/15, o da aynı.

| Yöntem | A→hakem (ilk) | A→hakem (yeniden) | hakem→A (ilk) | hakem→A (yeniden) |
|---|---|---|---|---|
| M1_knn | 26/59 | 26/59 | 6/15 | 6/15 |
| M1_lr | 10/59 | 10/59 | 7/15 | 7/15 |
| M2_knn | 23/59 | 23/59 | 4/15 | 4/15 |
| M2_lr | 8/59 | 7/59 | 8/15 | 8/15 |
| **M3** | **11/59** | **11/59** | **5/15** | **5/15** |

Yorum: B kaleci kurulumunu 2'den 5'e çıkarmak A takımı ile hakem arasındaki sınırı etkilemedi. Barcelona'nın kalan M3 hatalarının 16/17'si A takımı ile hakem arasında; geriye 1 B→B kaleci hatası kalıyor. Kalecide M3 zaten tamdı (2/2, 6/6), öyle kaldı. Bu karışıklığın nedeni bu ölçümde araştırılmadı.

## 2. Top ölçümü (`top_gt.csv`, model ve eşik değiştirilmedi)

Betik: `olcum22_top.py`. Ayrıntılı tablolar (her eşik × kırılım × seviye) `olcum22_top/ozet.md` ve `olcum22_top/sonuc.json` dosyalarında; kare kare tahminler `olcum22_top/tahminler_<mac>_<seviye>.csv` dosyalarında.

### 2.1 Yöntem

- **(a) Ham dedektör:** `extract_v2.py`'deki dedektör aynen kullanıldı:
  - `best.pt`, sınıf 3;
  - supervision `InferenceSlicer` 640×640, örtüşme 128;
  - imgsz 640, conf 0.10.

  GT karesinde en yüksek güvenli aday tahmin sayıldı. Aday yoksa "top yok". Saha maskesi uygulanmadı. Ek satır "ham+saha maskesi", `extract_v2`'nin saha içi süzgecini uygular.
- **(b) Sistemin son top konumu:** sıra şöyle:
  1. `extract_v2` aday üretimi (saha maskesi);
  2. `saha_kalibrasyon.py` homografisi (kare başına);
  3. `events_v2.py` top izi: saha dışı eleme, fiziksel arama penceresi (`PENCERE_TABAN_M + MAX_BALL_SPEED_MS·dt`), `TOP_KAYIP_SN` sonrası `DOGRULAMA_KARE` ile yeniden yakalama, beyaz nokta kuralı, `MAX_INTERP_GAP` ara değerleme.

  Her GT karesinin ±3 sn'si sırayla işlendi. Çakışan pencereler birleştirildi: Barcelona 38 parça, 15 326 kare; İng–Jap 135 parça, 21 577 kare. Hiçbir pencere kilitli test aralığına değmedi, kırpılan pencere yok.
- Kaynak betikler modül seviyesinde çalıştığı için fonksiyon olarak çağrılamadı. İlgili kod aynen kopyalandı (satır aralıkları betiğin başında), sabitler kaynaktan `ast` ile okundu. Kopyanın kaynağı birebir yeniden ürettiği eşdeğerlik testiyle gösterildi (§2.6).
- **Ölçütler:**
  - isabet: tahmin GT'ye ≤ eşik;
  - yanlış yer: tahmin var ama > eşik;
  - kaçırma: tahmin yok.

  Üçünün toplamı GT'de görünen kare sayısına eşit. "Görünmeyende yanlış top" = GT görünmüyor iken tahmin verilen kare oranı. %95 aralıklar Wilson.

  Eşikler: 5 px ve 10 px (videonun kendi pikseli), ayrıca 1080p'ye ölçeklenmiş eşik `t·yükseklik/1080`. Barcelona 1280×720 olduğu için bu 3.33 / 6.67 px; İng–Jap 1920×1080 olduğu için değişmiyor.
- `emin_degil` (Barcelona 1 kare) iki paydadan da çıkarıldı.

### 2.2 Ana sonuçlar (tüm örnekler, 10 px)

| Maç | Seviye | GT görünür n | İsabet | Yanlış yer | Kaçırma | Görünmeyende yanlış top |
|---|---|---|---|---|---|---|
| Barcelona (720p) | (a) ham | 96 | 45 = %46.9 [37–57] | 43 = %44.8 [35–55] | 8 = %8.3 [4–16] | 45/53 = %84.9 [73–92] |
| Barcelona (720p) | (b) sistem | 96 | **64 = %66.7 [57–75]** | 14 = %14.6 [9–23] | 18 = %18.8 [12–28] | 33/53 = %62.3 [49–74] |
| Barcelona (720p) | ham+saha maskesi (ek) | 96 | 45 = %46.9 [37–57] | 41 = %42.7 [33–53] | 10 = %10.4 [6–18] | 45/53 = %84.9 [73–92] |
| İng–Jap (1080p) | (a) ham | 128 | 77 = %60.2 [51–68] | 51 = %39.8 [32–49] | 0 = %0.0 [0–3] | 22/22 = %100 [85–100] |
| İng–Jap (1080p) | (b) sistem | 128 | **71 = %55.5 [47–64]** | 56 = %43.8 [35–52] | 1 = %0.8 [0–4] | 22/22 = %100 [85–100] |
| İng–Jap (1080p) | ham+saha maskesi (ek) | 128 | 77 = %60.2 [51–68] | 50 = %39.1 [31–48] | 1 = %0.8 [0–4] | 22/22 = %100 [85–100] |

Eşiğe duyarlılık (isabet sayısı / GT görünür):

| Maç | Seviye | 10 px | 5 px | 10 px @1080p | 5 px @1080p |
|---|---|---|---|---|---|
| Barcelona | ham | 45/96 | 45/96 | 45/96 (6.67 px) | 45/96 (3.33 px) |
| Barcelona | sistem | 64/96 | 63/96 | 63/96 (6.67 px) | 62/96 (3.33 px) |
| İng–Jap | ham | 77/128 | 77/128 | = 10 px | = 5 px |
| İng–Jap | sistem | 71/128 | 70/128 | = 10 px | = 5 px |

Eşik sonucu neredeyse hiç değiştirmiyor. Bir tahmin ya topun üstünde ya da çok uzakta. İsabetsiz tahminlerde medyan hata Barcelona'da ham 407 px, sistem 148 px; İng–Jap'ta ham 578 px, sistem 546 px. İng–Jap'ta sistemin 56 yanlış yer tahmininin yalnızca 1'i 10–50 px arasında.

Okuma:

- **Barcelona:** iz ham dedektöre göre belirgin iyi:
  - isabet %47 → %67;
  - yanlış yer %45 → %15;
  - görünmeyende yanlış top %85 → %62.

  Bedeli kaçırmanın %8 → %19'a çıkması.
- **İng–Jap:** iz ham dedektörden iyi değil (isabet %60 → %56, aralıklar örtüşüyor). Ham dedektör her karede bir aday veriyor (kaçırma 0/128). İz de neredeyse hep bir konum veriyor; görünmeyen 22 karenin 22'sinde top konumu verildi.
- Sistemin yanlış yer tahminlerinin kaynağı:
  - Barcelona'da 14'ün 10'u, İng–Jap'ta 56'nın 16'sı o karede bir adayla çakışmıyor. Yani bunlar ara değerleme ya da iz devamı.
  - Kalanlar (Barcelona 4, İng–Jap 40) o karenin yanlış bir adayına kilitlenmiş iz.

### 2.3 Duran top / kale önü (15'er seçilmiş örnek) — ayrı ve hariç

| Maç | Kırılım | Seviye | GT görünür n | İsabet (10 px) | Yanlış yer | Kaçırma | Görünmeyende yanlış top |
|---|---|---|---|---|---|---|---|
| Barcelona | yalnız duran_top | ham | 7 | 2/7 [8–64] | 5/7 | 0/7 | 7/8 [53–98] |
| Barcelona | yalnız duran_top | sistem | 7 | 4/7 [25–84] | 2/7 | 1/7 | 7/8 [53–98] |
| Barcelona | duran_top hariç | ham | 89 | 43/89 = %48.3 [38–59] | 38/89 | 8/89 | 38/45 = %84.4 [71–92] |
| Barcelona | duran_top hariç | sistem | 89 | 60/89 = %67.4 [57–76] | 12/89 | 17/89 | 26/45 = %57.8 [43–71] |
| İng–Jap | yalnız duran_top | ham | 15 | 10/15 [42–85] | 5/15 | 0/15 | – (görünmeyen yok) |
| İng–Jap | yalnız duran_top | sistem | 15 | 7/15 [25–70] | 8/15 | 0/15 | – |
| İng–Jap | duran_top hariç | ham | 113 | 67/113 = %59.3 [50–68] | 46/113 | 0/113 | 22/22 [85–100] |
| İng–Jap | duran_top hariç | sistem | 113 | 64/113 = %56.6 [47–65] | 48/113 | 1/113 | 22/22 [85–100] |

Duran top örnekleri 15'er tane olduğu için aralıklar çok geniş. Hariç tutulunca ana sonuç değişmiyor: Barcelona'da iz ham dedektörden iyi, İng–Jap'ta değil.

### 2.4 İnsan üst sınırı: GT'de top görünür oranı

| Maç | Kırılım | Görünür | Görünmüyor | Emin değil | Görünür oranı |
|---|---|---|---|---|---|
| Barcelona | tüm | 96 | 53 | 1 | **96/150 = %64.0** [56–71] |
| Barcelona | duran_top | 7 | 8 | 0 | 7/15 = %46.7 [25–70] |
| Barcelona | duran_top hariç | 89 | 45 | 1 | 89/135 = %65.9 [58–73] |
| İng–Jap | tüm | 128 | 22 | 0 | **128/150 = %85.3** [79–90] |
| İng–Jap | duran_top | 15 | 0 | 0 | 15/15 = %100 [80–100] |
| İng–Jap | duran_top hariç | 113 | 22 | 0 | 113/135 = %83.7 [77–89] |

Tüm 150 kare üzerinden doğru top veren kare oranı, yani isabet / 150:

- Barcelona: ham 45/150 = %30, sistem 64/150 = %43. Üst sınır %64.
- İng–Jap: ham 77/150 = %51, sistem 71/150 = %47. Üst sınır %85.

Görünür oranının paydasında `emin_degil` de var (bilgi amaçlı). Asıl oranlarda `emin_degil` iki paydadan da çıkarıldı.

### 2.5 Isınma kontrolü (sistem seviyesi)

Çakışan pencereler birleştirildiği için bazı GT karelerinden önce 3 sn'den uzun ısınma var. Her GT karesi için iz, aynı aday ve homografiyle tam [k−3 sn, k+3 sn] penceresinde yeniden kuruldu ve karşılaştırıldı.

| Maç | GT karesi | Isınma > 3 sn | Medyan ısınma (kare) | Min–maks | Tam ±3 sn ile farklı konum |
|---|---|---|---|---|---|
| Barcelona | 150 | 112 | 227 | 75–1575 | **0** |
| İng–Jap | 150 | 15 | 75 | 75–342 | **2** |

İng–Jap'taki 2 fark:

- **Kare 18251** (ısınma 342 kare): birleşik parçada 389 px, tam pencereyle 481 px. İkisi de yanlış yer.
- **Kare 22210** (ısınma 95 kare): birleşik parçada 33 px, tam pencereyle 997 px. İkisi de yanlış yer.

Sonuç sınıfı hiçbir karede değişmiyor; tablolar iki yöntemde de aynı. Homografinin ısınmaya duyarlılığı bu kontrolün dışında kaldı: homografi parça boyunca sırayla hesaplandı, kare başına ayrı ±3 sn ile yeniden hesaplanmadı (GPU yeniden tarama gerekir).

### 2.6 Eşdeğerlik testleri (`olcum22_top/esdeger.json`)

- **Top izi.** Mevcut çalışmaların (`olcum21a/*`) `ball_candidates.csv` + `homography.csv` girdisiyle `top_izi()` çıktısı, `ball_track.csv` ile kare kare karşılaştırıldı. Dört setin hepsinde **0 fark**:
  - barca_60_180: 3000 kare;
  - yeni_300: 500 kare;
  - yeni_1000: 500 kare;
  - yeni_2000: 500 kare.
- **Tarama** (aday + homografi), 40'ar kare:
  - Barcelona 720p: 58/58 aday satırı aynı;
  - İng–Jap 1080p (yeni_300): 105/105 aynı.

  Yalnız-referans ve yalnız-benim 0, homografi durum farkı 0, matris en büyük mutlak fark 9.1e-13. Test, okunan her kareyi test kilidine karşı sınar.

### 2.7 Hata görselleri (`olcum22_top/gorsel/`, 10 px eşiğinde)

Her görselde yeşil çember GT, kırmızı X tahmin. Köşede GT'nin büyütmesi var; kutu GT ile tahmini örtmeyecek köşeye konuyor.

| Maç | Seviye | Yanlış yer | Kaçırma |
|---|---|---|---|
| Barcelona | ham | 10 | 8 (toplam 8 kaçırma var) |
| Barcelona | sistem | 10 | 10 |
| İng–Jap | ham | 10 | 0 (kaçırma yok) |
| İng–Jap | sistem | 10 | 1 (toplam 1 kaçırma var) |

Toplam 59 görsel. Kaçırma sayısı 10'dan az olan hücrelerde var olanın hepsi kaydedildi.

### 2.8 Bağımsız denetim

Betik yazıldıktan sonra temiz bağlamlı ayrı bir ajan denetledi. KRİTİK ya da ÖNEMLİ bulgu çıkmadı; Barcelona sayıları bağımsız yeniden hesapla tuttu. Küçük bulgular:

| Bulgu | Ne yapıldı |
|---|---|
| K1: eşdeğerlik testi kare kare kilit sınamıyordu | düzeltildi |
| K2: görselde büyütme kutusu tahmini örtüyordu | düzeltildi |
| K3: görünür oranı paydası `emin_degil` içeriyor | raporda not edildi |
| K4: kaynak satır aralıkları | düzeltildi |
| K5: ısınma her GT karesi için tam 3 sn değil | kontrol eklendi (§2.5) |
| K6: GT hash'i betik içinde kontrol edilmiyordu | eklendi |
| K7: eşdeğerlik kapsamı dardı | İng–Jap 1080p tarama eklendi |

İng–Jap taraması bu düzeltmelerden önce başlamıştı; yalnız önbellek yazdı. Tarama kodu (aday, homografi) bu düzeltmelerle değişmedi. Bütün tablolar düzeltilmiş betikle önbellekten yeniden üretildi (`--yalniz-rapor`).

### 2.9 Doğrulanmayanlar / sınırlar

- Homografinin ısınmaya duyarlılığı (§2.5).
- Duran top kırılımları 7 ve 15 görünür örnekle çok geniş aralıklı.
- Barcelona 720p'de 5 px eşiği, 1080p ölçeğinde 3.33 px'e denk geliyor. Eşik etkisi yine de 1–2 kare.
- Tarama önbelleği (`olcum22_top/onbellek/*.pkl`) commit'e alınmadı: yeniden üretilebilir ara çıktı. Raporu yeniden üretmek için `olcum22_top.py --yalniz-rapor` bu önbelleği ister. Önbellek yoksa betik taramayı yeniden yapar (GPU, Barcelona ~50 dk, İng–Jap ~2.4 sa).

## 3. Yapılmayanlar

- Top iyileştirmesine geçilmedi. Model, eşik ve iz parametreleri değişmedi.
- Takım yöntemi ve parametreleri Barcelona sonucundan sonra değişmedi.
- M4 seçime alınmadı (gerekçe §1.1).
- İng–Jap takım değerlendirmesi yeniden çalıştırılmadı (kurulum ve GT değişmedi).
