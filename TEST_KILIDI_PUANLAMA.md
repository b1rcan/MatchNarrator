# TEST KİLİDİ EK BELGESİ: Kilit açma koşulu ve puanlama kuralı (ÖN KAYIT)

Tarih: 2026-12-12 · Dal: `v3-temel` · Bağlı belgeler: `TEST_KILIDI.md` (değiştirilmedi; bu belge kural 3 gereği yeni belgedir), `TEST_KILIDI_ETIKET.md`, `ANALIZ_HATTI.md`, `TOP_MODEL_SECIM_KURALI.md`.

Bu belge, `nihai_test.py`, `puanla_test.py` ve `test_kilidi.py`'nin izin eki birlikte commit'lenir. Bu belgeyi **ilk ekleyen** commit **ön kayıt commit'idir (P)** ve sabittir. Bu belge dahil korunan dosyalar P'den sonra değişirse kilit açılmaz (K1). Düzeltme gerekirse yeni bir ön kayıt belgesi gerekir. Kilitli aralıkların insan etiketlemesi P'den **sonra** başlar. `olay_etiket_test.py` şu durumlarda açılmaz: P yoksa, korunan dosyalar P'den beri değiştiyse ya da etiketler dondurulduysa. Kural ne etiketler ne de sistem çıktısı görülerek kurulmuştur.

## 1. Karşılaştırılan sistemler

İki sistem de Ingiltere–Japonya videosunun (`videolar/england_japan_tactical_1080p.mp4`, SHA-256 `550e9b24…e779`) iki kilitli aralığında, parametre değiştirilmeden, **birer kez** çalıştırılır: T1 = [3600, 3780) sn, T2 = [4800, 4980) sn.

| | **v2.1** (eski hat) | **v3** |
|---|---|---|
| Oyuncu/kaleci/hakem | `best.pt` + BoT-SORT (`extract_v2.py`) | aynı dedektör ve izleyici (`analiz.py`) |
| Top | `best.pt` sınıf 3, dilimli (`extract_v2.py`) | Çözünürlük kuralı (`TOP_MODEL_SECIM_KURALI.md`): 1080 px → B2 (`a314d4a6…812e`) |
| Homografi | `saha_kalibrasyon.py` | `olcum22_top.Homografi` (aynı mantığın kopyası) |
| Takım | Lab K-means (events_v2 varsayılanı) + v2.1 hakem→oyuncu kuralı; kaleciler takımsız | M3 (`kurulum_eng_jpn.json`) + `--m3-roller` (kaleci kendi takımında, M3 hakemi sahiplik dışı, K-means ve hakem→oyuncu kuralı kapalı) |
| Top izi | events_v2 yerleşik izi | `olcum23_iz.top_izi_k` + Aday A |
| Olay motoru | `events_v2.py` v2.1 varsayılanları | aynı parametreler (`--teams --top-izi --m3-roller`) |
| Komut | `nihai_test.py` → `extract_v2.py` (VIDEO satırı bellekte bu videoyla değiştirilir; OLCUM_21a yöntemi) → `saha_kalibrasyon.py --out-dir` → `events_v2.py --in-dir --out-dir` | `nihai_test.py` → `analiz.py <video> --kurulum olcum_setleri/kurulum_eng_jpn.json --aralik a b` |

Ağırlıkların SHA-256'ları `nihai_test.py`'de sabittir: `best.pt` `e0593b8c…fa90`, B2 `a314d4a6…812e`, `football-pitch-detection.pt` `28f68f7c…8b36`.

## 2. Etiketler

- `gercek_olaylar_engjpn_test.csv`: tek insan etiketleyici, `olay_etiket_test.py`. PAS = alıcının topa ilk teması; TOP KAYBI = rakibin topa ilk teması. Zaman video saatinden.
- `oyun_disi_engjpn_test.csv`: aynı oturumda işaretlenen oyun dışı kesitleri `[bas, bit]` (gol sevinci, sakatlık, uzun duraklama vb.). Yalnız B analizinde kullanılır.
- Etiketler sistem çıktısı görülmeden girilir ve `nihai_test.py --dondur` ile dondurulur: iki CSV'nin SHA-256'sı (satır sonu LF'ye normalize, `etiket_ortak.sha256`) `TEST_ETIKET_HASH.txt`'ye yazılır ve `--dondur` üçünü kendisi **tek bir commit'te (F)** commit'ler (yalnız bu üç dosya). Bu üç dosya git geçmişinde yalnız F'de görünebilir. Sonradan değiştirilen ya da yeniden dondurulan etiketler kilidi kapatır (K2, K3). `--dondur` hash dosyası commit'lendikten sonra çalışmaz; etiket aracı hash dosyası varken açılmaz.

## 3. Puanlama kuralı

Tek ölçüm kaynağı `degerlendir.py`'dir (`run`, `match`, `bootstrap_f1`, `paired_bootstrap`). Eşleştirme kuralı OLCUM_01, OLCUM_09 ve v2.1 testindekiyle aynıdır. Zaman çapası v2.1'in donmuş değeridir (`receiver_start`); OLCUM_01'de `passer_end` idi.

- **Eşleştirme:** |tahmin − etiket| ≤ **1,0 sn**, **birebir**, **en yakın çift önce**, **tip aynı olmalı**. Tahmin zamanı = `olaylar.csv` `sec` (alıcı sahipliğinin ilk karesi, v2.1 `receiver_start`).
- **`DEGISIM (takim belirsiz)`** hiçbir etiketle eşleşmez: **her zaman FP** (GENEL grupta; PAS ve TOP KAYBI gruplarında görünmez). Sayısı ayrıca raporlanır.
- **Gruplar:** GENEL, PAS, TOP KAYBI. Her biri için TP, FP, FN, Precision, Recall, F1. F1'in %95 aralığı: TP/FP/FN birimleri yerine koyarak 1000 bootstrap, tohum 0 (`bootstrap_f1`).
- **Kapsamlar:** T1, T2, BİRLEŞİK (T1 + T2; etiketler ve tahminler birleştirilir).
- **Analizler:**
  - **A (birincil):** aralıktaki bütün tahminler.
  - **B (yardımcı):** zamanı bir oyun dışı kesitinin `[bas, bit]` aralığına düşen tahminler çıkarılır. Etiketler değişmez; kesit içindeki etiket sayısı raporlanır.
- **Karşılaştırma (v3 − v2.1):** `degerlendir.paired_bootstrap`, etiket düzeyinde **eşleştirilmiş bootstrap**, **1000 örnek, sabit tohum 0**. Birim = gerçek etiket. Her etiketin iki sistemdeki sonucu (TP/FN) ve o etikete zamanca en yakın atanan FP'ler birlikte örneklenir. Grup başına gözlenen F1 farkı, %95 yüzdelik aralığı ve P(fark > 0) raporlanır. Her kapsam ve analiz için ayrı ayrı hesaplanır.

## 4. Birincil sonuç ve yorum kuralı

**Birincil sonuç:** BİRLEŞİK kapsam, A analizi, GENEL grup F1 farkı (v3 − v2.1) ve %95 aralığı.

Sınırlar `paired_bootstrap`'in raporladığı, 3 basamağa yuvarlanmış değerlerdir. Yuvarlama yüzünden 0,000 çıkan bir sınır "fark gösterilemedi" sayılır; bu ihtiyatlı yönde bir sapmadır.

- Aralığın alt sınırı > 0 → "v3, v2.1'den iyi".
- Üst sınırı < 0 → "v3, v2.1'den kötü".
- Aralık 0'ı içeriyor → "fark gösterilemedi". "Eşdeğer" denmez.

Geri kalan her şey (T1/T2 ayrı ayrı, PAS ve TOP KAYBI grupları, B analizi, zaman farkları, tip karışıklığı, DEGISIM sayısı) **ikincil ve betimseldir**. Birincil sonucun yerine geçmez. Sonuç ne çıkarsa çıksın raporlanır.

## 5. Kilit açma koşulu

Kilit yalnız `nihai_test.py --calistir` ile ve şu koşulların hepsi tutarsa açılır. Koşullar **her koşudan önce yeniden** denetlenir; `--denetle` aynı denetimi hiçbir şey çalıştırmadan yapar.

| | Koşul |
|---|---|
| K1 | P'den HEAD'e korunan dosyalar değişmemiş: `*.py`, `*.json`, `*.yaml`, `*.yml`, `TEST_KILIDI*.md` (bu belge dahil), `TOP_MODEL_SECIM_KURALI*.md`, `ANALIZ_HATTI.md`, `TAKIM_YONTEM_KILIDI.md`; `kilitli_test/` altı hariç. İzli dosyalarda çalışma ağacı temiz (`kilitli_test/` hariç). Kök dizinde izleyici ayarını ezebilecek bir `botsort.yaml` yok. |
| K2 | `gercek_olaylar_engjpn_test.csv`, `oyun_disi_engjpn_test.csv` ve `TEST_ETIKET_HASH.txt` izli, değiştirilmemiş ve her biri git geçmişinde (bütün dallar) **tek commit'te**. Üçü aynı commit F'de ve F, P'nin torunu. Etiketler `olay_etiket_test` doğrulamasından geçiyor, açık oyun dışı kesiti yok, en az 1 olay var. |
| K3 | Hash dosyası iki CSV'nin SHA-256'sını tutuyor. Önceki koşuların `durum.json` dosyalarındaki etiket SHA'larıyla aynı: dört koşu da aynı etiketlerle yapılır. |
| K4 | Video ve üç ağırlığın SHA-256'sı ön kayıttaki değerlerle aynı; `test_kilidi` aralıkları T1/T2. (Python, torch ve ultralytics sürümleri `durum.json`'a yazılır; koşul değil.) |
| K5 | `kilitli_test/puanlama.json` yok ve git geçmişinde hiç olmamış. Puanlamadan sonra koşu yapılamaz. |
| K6 | (Sistem, aralık) başına tek koşu. Durum "bitti" ya da "gecersiz" ise (diskte ya da herhangi bir commit'te) yeniden çalıştırılmaz. |

**Koşu sonrası denetim:** Bir koşu yalnız şu durumda "bitti" sayılır: çıkış kodu 0, kareler beklenen aralıkta, kurgu doğru (v3: `--m3-roller`, B2; v2.1: events_v2 varsayılanları) ve koşu başındaki HEAD'den bu yana **korunan** dosyaların hiçbiri değişmemiş (commit'li ya da değil). **Koşu sırasında korunan bir dosyayı düzenlemek koşuyu kalıcı olarak "gecersiz" yapar.** Korunmayan izli dosyalardaki değişiklik ya da HEAD değişimi yalnız uyarı olarak `durum.json`'a yazılır; sonraki koşudan önce K1 yine denetlenir.

**Tek süreç:** `--calistir` ve `--dondur` `kilitli_test/.kilit` üzerinde işletim sistemi kilidi alır. İkinci bir eşzamanlı çağrı reddedilir; koşular sırayla yapılır. Kilit süreç ölünce kendiliğinden bırakılır.

**Koşu durumları:**

- **bitti:** geçerli; puanlanır.
- **yarim:** çıkış kodu ≠ 0 **ve** olay çıktısı (`events.csv`) oluşmamış. Teknik hatadır, hiçbir tahmin görülmemiştir. Kod değiştirilmeden yeniden denenebilir; K1 kod değişikliğini zaten engeller. Önceki deneme silinmez, `<sistem>_<aralık>_denemeK/` olarak saklanır. Deneme sayısı ve önceki denemeler `durum.json`'a yazılır ve raporlanır.
- **gecersiz:** olay çıktısı oluşmuş ama koşu geçerli değil (çıkış kodu ≠ 0 ya da koşu sonrası denetim başarısız). **Yeniden denenemez**, çünkü tahminler görülmüş olabilir. Bu sistem ve aralık bu ön kayıtla tamamlanamaz, puanlama yapılamaz; durum raporlanır.
- `nihai_test.py` sert biçimde kapanırsa, sonraki çağrı kalan "calisiyor" izinlerini kapatır ve koşuyu aynı kurala göre "yarim" ya da "gecersiz" yapar. Öksüz kalan bir alt süreç başlangıçta aldığı izinle çalışmayı bitirebilir; bu yordam kilidinin sınırıdır.

**Mekanizma (`test_kilidi.py` izin eki):** `nihai_test.py` her koşu için `kilitli_test/<sistem>_<aralık>/izin.json` yazar (durum "calisiyor", rastgele nonce, video kimliği ve boyutu, tek aralık). Ardından alt süreçleri `NIHAI_TEST_IZIN` ve `NIHAI_TEST_NONCE` ortam değişkenleriyle başlatır. `kilit_kontrol` ve `kare_kilitli` yalnız bu iznin aralığını açar; diğer kilitli aralık kapalı kalır. Koşu bitince izin "kapali" yapılır. Bu bir yordam kilididir: kazayı önler, kötü niyete karşı değildir. İzin mantığı `test_kilidi.py` öz-testinde geçici klasörde sınanır.

**Tek puanlama:** `puanla_test.py` şu koşulların hepsini ister:

- K1–K5 tutuyor.
- Dört koşu "bitti".
- Dört `durum.json` ve `olaylar.csv` commit'li ve değiştirilmemiş.
- `olaylar.csv` SHA'ları (LF normalize) `durum.json` ile tutuyor.

`puanlama.json` diskte ya da git geçmişinde varsa (K5) yeniden puanlamaz.

## 6. İş akışı

1. Bu belge ve kod commit'lenir (P).
2. `python olay_etiket_test.py --insan-etiketi` → `python olay_etiket_test.py --ozet` (açık kesit kalmamalı).
3. `python nihai_test.py --dondur` (doğrular, hash dosyasını yazar ve üç dosyayı tek commit'te commit'ler).
4. `python nihai_test.py --denetle` ("KOSULLAR TAMAM" olmalı).
5. `python nihai_test.py --calistir` (dört koşu; tahmini 2–2,5 saat, RTX 4050 Laptop: v2.1 ≈ 1,7 kare/sn, v3 ≈ 2,3–4,6 kare/sn). Uzun süreceği için kendi terminalinde, ön planda çalıştırılır. Koşu sürerken depoda kod veya belge düzenlenmez, commit yapılmaz. `--sistem` ve `--aralik` ile parça parça da çalıştırılabilir.
6. `git add kilitli_test/*/durum.json kilitli_test/*/olaylar.csv` → commit.
7. `python puanla_test.py` → `kilitli_test/puanlama.json` ve `puanlama.md` hemen commit'lenir. Rapor bu sayılarla yazılır.

## 7. Bilinen sınırlar

- Etiketler tek etiketleyiciden. Etiketleyiciler arası uyum ölçülmüyor.
- Etiket sayısı küçük olabilir (iki × 180 sn). Bu yüzden aralıklar geniş olabilir; birincil yorum kuralı bunu hesaba katar.
- v2.1 Barcelona'da geliştirilip dondurulmuştu (geliştirme 60–180, doğrulama 360–540, test 180–300 sn). İng–Jap'ta parametre değiştirilmeden çalışır (OLCUM_21a). v3'ün M3 kurulumu bu maçın kilitsiz karelerinden.
- v3'teki `--m3-roller` tutarlılık düzeltmesi ve top modeli seçim kuralı post hoc'tur (bkz. `TOP_MODEL_SECIM_KURALI.md`, `ANALIZ_HATTI.md`). İlk doğrulamaları bu testtir.
- Bu sonuçlar önceki ölçümlerle (Barcelona F1'leri) doğrudan karşılaştırılmaz: maç, kamera ve etiketleyici oturumu farklı.
- **Aralık başı etkisi:** Her aralığın ilk saniyelerindeki olaylar yapısal olarak kaçabilir, çünkü sistemde önceki sahiplik parçası yok. İki sistemi eşit etkiler ve raporda belirtilir.
- BİRLEŞİK kapsamda eşleştirilmiş bootstrap etiketleri T1/T2'ye göre katmanlamadan tek havuzdan örnekler. FP'ler zamanca en yakın etikete atanır (`degerlendir.paired_bootstrap` olduğu gibi).
- GPU çıkarımı bit düzeyinde belirlenimli olmayabilir. "yarim" koşunun yeniden denenmesine yalnız olay çıktısı oluşmamışsa izin verilmesinin nedeni budur.
- Kilit bir yordam kilididir. Ortam değişkenleri ve izin dosyası elle kurularak atlatılabilir; bu belge bunu yasaklar.
