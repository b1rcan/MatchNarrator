# TEST KİLİDİ EK BELGESİ — İnsan olay etiketlemesi

Tarih: 2026-12-11 · Dal: `v3-temel` · Bağlı belge: `TEST_KILIDI.md` (değiştirilmedi; bu belge kural 3 gereği yeni belgedir).

## Amaç
Kural 2, nihai testten önce etiketlerin dondurulmasını ister. Kilitli aralıklarda (T1 = 3600–3780 sn, T2 = 4800–4980 sn, yarı açık) gerçek olayları (PAS / TOP KAYBI) yalnızca bir insan etiketleyebilir. Araç: `olay_etiket_test.py`. Çıktılar: `gercek_olaylar_engjpn_test.csv` (`zaman,tip,aralik,sec`) ve `oyun_disi_engjpn_test.csv` (`bas_zaman,bit_zaman,aralik,bas_sec,bit_sec`; 2026-12-12'de eklendi).

## Neden kural 1'i ihlal etmez
- Otomatik işleme yoktur: tespit, homografi, takım kümeleme, ölçüm, model çağrısı yok. Araç yalnız `cv2`, `pandas` ve `test_kilidi` kullanır.
- Ekran dışında çıktı yoktur: kare, görüntü, küçük resim, log diske yazılmaz, konsola kare içeriği basılmaz. Yazılanlar yalnız iki etiket CSV'si (olaylar, oyun dışı) ve olay CSV'siyle aynı adlı `.ilerleme.json`'dır (son konum).
- Araç yalnızca insanın ekranda göreceği kareleri okur: oynatma ve a/d atlaması kare düzeyinde aralık içine sınırlıdır.
- Sistem çıktısı gösterilmez ve okunmaz: model, `events.csv`, `ball_track`, ölçüm çıktıları ve başka etiket dosyaları araca girmez. Etiket, sistemden bağımsız insan kararıdır.
- Etiketler nihai testten **önce** dondurulur (kural 2); etiketleme sırasında sistem bu aralıklarda çalıştırılmamıştır.

## Aracın sınırları (genel amaçlı kilit açıcı değildir)
- Video yolu (`videolar/england_japan_tactical_1080p.mp4`), çıktı yolu ve aralıklar sabittir; başka video/aralık parametresi yoktur.
- Aralıklar koda yazılmaz, `test_kilidi.kilitli_araliklar` ile alınır ve `[(3600,3780),(4800,4980)]` ile karşılaştırılır (farklıysa durur); video kimliği `test_kilidi._kimlik` ve dosya boyutuyla doğrulanır.
- `--insan-etiketi` bayrağı olmadan GUI açılmaz (SystemExit). `--ozet` video açmaz, yalnız CSV'yi okuyup sayıları yazar.
- Tanımlar `etiketleme.py` ile aynıdır: PAS = alıcının topa ilk temas anı, TOP KAYBI = rakibin topa ilk temas anı. Zaman video saatindendir.
- **Oyun dışı kesitleri** (2026-12-12): `o` tuşu ilk basışta kesiti başlatır, ikinci basışta o anda kapatır; `x` aralıktaki son kesiti (açıksa açık olanı) siler. Örnekler: gol sevinci, sakatlık, uzun duraklama. Kesit `[bas, bit]` kapalıdır, aralık içinde kalır; kayıtlı bir kesitin içinde yeni kesit başlatılamaz, bitiş başlangıçtan sonra olmalıdır. Kapatılmamış kesit CSV'ye boş `bit` ile yazılır (çıkışta ve `--ozet`'te uyarılır). **Nihai testten önce açık kesit kalmamalı** (`TEST_KILIDI_PUANLAMA.md` kilit açma koşulu). Hiç kesit yoksa da çıkışta yalnız başlıktan oluşan dosya yazılır: "oyun dışı yok" kararı da kayda geçer. Oyun dışı işareti olay etiketlerini değiştirmez; yalnız yardımcı puanlamada (B) tahminleri dışlamak için kullanılır.
- Zaman `m:ss.ss` mutlak video saatidir (dakika > 59 olabilir, ör. `60:01.04`); `sec` mutlak saniyedir (`3601.04`).

## İş akışı
0. **Ön koşul:** analiz hattı (`analiz.py`, `events_v2.py`, `TOP_MODEL_SECIM_KURALI.md`, `ANALIZ_HATTI.md`) ve ön kayıt (`TEST_KILIDI_PUANLAMA.md`, `nihai_test.py`, `puanla_test.py`, `test_kilidi.py`, `degerlendir.py`) commit'li ve değiştirilmemiş olmalı. Araç bunu `git status` ile denetler, değilse açılmaz. Böylece test kareleri görüldükten sonra yöntem değiştirilemez.
1. `python olay_etiket_test.py --insan-etiketi` (T1 sonra T2; `--aralik T1|T2` ile tek aralık). Tuşlar dosya başındaki docstring'de.
2. `python olay_etiket_test.py --ozet` ile aralık başına sayıları ve oyun dışı kesitlerini (açık kesit kalmadığını) kontrol et.
3. İki CSV'yi dondur: SHA-256 kaydı ve commit (komut `TEST_KILIDI_PUANLAMA.md`'de).
4. Ancak bundan sonra sistem bu aralıklarda nihai testte tek sefer çalıştırılır. Etiketleme bitip CSV commit'lenmeden sistem bu aralıklarda çalıştırılmaz.

**Kapandı (2026-12-12): `TEST_KILIDI_PUANLAMA.md`.** Eski not: `analiz.py` kilitli aralıkta her zaman durur ve depoda kilidi açan bir yol yok. Etiketleri puanlayan bir betik de yok. Nihai testten önce kilit açma koşulu (örneğin yalnız etiket CSV'si commit'li ve çalışma ağacı temizken) ve puanlama kuralı (tolerans, tip eşleşmesi, aralık başına rapor) yeni bir belgeyle yazılıp commit'lenmeli.
