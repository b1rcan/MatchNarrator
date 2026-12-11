# TEST KİLİDİ EK BELGESİ — İnsan olay etiketlemesi

Tarih: 2026-12-11 · Dal: `v3-temel` · Bağlı belge: `TEST_KILIDI.md` (değiştirilmedi; bu belge kural 3 gereği yeni belgedir).

## Amaç
Kural 2, nihai testten önce etiketlerin dondurulmasını ister. Kilitli aralıklarda (T1 = 3600–3780 sn, T2 = 4800–4980 sn, yarı açık) gerçek olayları (PAS / TOP KAYBI) yalnızca bir insan etiketleyebilir. Araç: `olay_etiket_test.py`. Çıktı: `gercek_olaylar_engjpn_test.csv` (`zaman,tip,aralik,sec`).

## Neden kural 1'i ihlal etmez
- Otomatik işleme yoktur: tespit, homografi, takım kümeleme, ölçüm, model çağrısı yok. Araç yalnız `cv2`, `pandas` ve `test_kilidi` kullanır.
- Ekran dışında çıktı yoktur: kare, görüntü, küçük resim, log diske yazılmaz, konsola kare içeriği basılmaz. Yazılan tek şey etiket CSV'si ve aynı adlı `.ilerleme.json`'dır (son konum).
- Araç yalnızca insanın ekranda göreceği kareleri okur: oynatma ve a/d atlaması kare düzeyinde aralık içine sınırlıdır.
- Sistem çıktısı gösterilmez ve okunmaz: model, `events.csv`, `ball_track`, ölçüm çıktıları ve başka etiket dosyaları araca girmez. Etiket, sistemden bağımsız insan kararıdır.
- Etiketler nihai testten **önce** dondurulur (kural 2); etiketleme sırasında sistem bu aralıklarda çalıştırılmamıştır.

## Aracın sınırları (genel amaçlı kilit açıcı değildir)
- Video yolu (`videolar/england_japan_tactical_1080p.mp4`), çıktı yolu ve aralıklar sabittir; başka video/aralık parametresi yoktur.
- Aralıklar koda yazılmaz, `test_kilidi.kilitli_araliklar` ile alınır ve `[(3600,3780),(4800,4980)]` ile karşılaştırılır (farklıysa durur); video kimliği `test_kilidi._kimlik` ve dosya boyutuyla doğrulanır.
- `--insan-etiketi` bayrağı olmadan GUI açılmaz (SystemExit). `--ozet` video açmaz, yalnız CSV'yi okuyup sayıları yazar.
- Tanımlar `etiketleme.py` ile aynıdır: PAS = alıcının topa ilk temas anı, TOP KAYBI = rakibin topa ilk temas anı. Zaman video saatindendir.
- Zaman `m:ss.ss` mutlak video saatidir (dakika > 59 olabilir, ör. `60:01.04`); `sec` mutlak saniyedir (`3601.04`).

## İş akışı
0. **Ön koşul:** analiz hattı (`analiz.py`, `events_v2.py`, `TOP_MODEL_SECIM_KURALI.md`, `ANALIZ_HATTI.md`) commit'li ve değiştirilmemiş olmalı. Araç bunu `git status` ile denetler, değilse açılmaz. Böylece test kareleri görüldükten sonra yöntem değiştirilemez.
1. `python olay_etiket_test.py --insan-etiketi` (T1 sonra T2; `--aralik T1|T2` ile tek aralık). Tuşlar dosya başındaki docstring'de.
2. `python olay_etiket_test.py --ozet` ile aralık başına sayıları kontrol et.
3. `gercek_olaylar_engjpn_test.csv` dosyasının SHA-256'sını al, CSV'yi commit'le/dondur (hash kaydı dahil).
4. Ancak bundan sonra sistem bu aralıklarda nihai testte tek sefer çalıştırılır. Etiketleme bitip CSV commit'lenmeden sistem bu aralıklarda çalıştırılmaz.

**Açık (testten önce ayrıca ön kayıt gerekir):** `analiz.py` kilitli aralıkta her zaman durur ve depoda kilidi açan bir yol yok. Etiketleri puanlayan bir betik de yok. Nihai testten önce kilit açma koşulu (örneğin yalnız etiket CSV'si commit'li ve çalışma ağacı temizken) ve puanlama kuralı (tolerans, tip eşleşmesi, aralık başına rapor) yeni bir belgeyle yazılıp commit'lenmeli.
