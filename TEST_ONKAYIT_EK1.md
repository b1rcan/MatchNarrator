# ÖN KAYIT EKİ 1: T2'nin etiketsiz dondurulması ve iptal edilen koşu

Tarih: 2026-12-12 · Dal: `v3-temel` · Bağlı belge: `TEST_KILIDI_PUANLAMA.md` (ön kayıt P0 = `7b11ec8`; değiştirilmedi). Bu ek P0'ın yerine geçen yeni ön kayıt noktasıdır: bu belgeyi **ilk ekleyen commit P1'dir**. Kilit açma koşulları artık P1'e göre denetlenir. Puanlama kuralı **değişmedi**.

## 1. Ne oldu (olduğu gibi)

1. P0'dan sonra kilitli aralıklar etiketlendi. T1 etiketlendi; **T2'nin etiketlenmesi unutuldu.**
2. `nihai_test.py --dondur` çalıştırıldı (13:57:03). Dondurma commit'i **F0 = `daf8d79`**: T1 40 olay (32 PAS, 8 TOP KAYBI) ve 2 oyun dışı kesit (50,0 sn), **T2 0 olay** ve 0 kesit. Etiket ilerleme dosyasında yalnız T1 konumu var; T2 hiç açılmamış.
3. `nihai_test.py --calistir` başlatıldı (13:57:22). Koşullar geçti, çünkü P0'ın K2'si "toplamda en az 1 olay" istiyordu, aralık başına değil. İlk koşu **v2.1 T1** başladı. Kullanıcı eksikliği fark edip **Ctrl+C** ile durdurdu (13:59:36). O sırada ilk adım (`extract_v2.py`) çalışıyordu.
4. `nihai_test.py` kapanışı düzgün işledi: `durum.json` "yarim", çıkış kodu 1; `izin.json` "kapali". Arkada kalan alt süreç yok.
5. Üretilen dosyalar `kilitli_test_iptal/ek1_v21_T1/` klasörüne taşındı: `players.csv` 1 208 381 bayt, `ball_candidates.csv` 225 114 bayt, `log.txt` 644 bayt, `durum.json`, `izin.json`. Sistem çıktıları ve `log.txt` **açılmadı, okunmadı, hash'i alınmadı**; yalnız ad, boyut ve zaman `iptal_kaydi.json`'a yazıldı. `events.csv`/`olaylar.csv` oluşmamıştı: v2.1 hattı olay adımına ulaşmadı.
6. **Hiçbir sistem çıktısı görülmedi.** Kullanıcı hiçbir çıktıya bakmadığını bildirdi. Bu ekin yazarı da yalnız `nihai_test.py`'nin kendi meta dosyalarını (`durum.json`, `izin.json`) okudu.

## 2. Karar

- **T2 şimdi etiketlenecek.** Etiketleme aracı yalnız `--aralik T2` ile açılır. T1 kareleri okunmaz; T1 olayları ve T1 oyun dışı kesitleri F0'dakiyle birebir aynı kalmalıdır, araç bunu açılışta ve kaydetmeden önce denetler.
- **Etiketler yeni bir commit'le (F1) yeniden dondurulacak.** `--dondur` bunu bir kez yapar: üç dosya (`gercek_olaylar_engjpn_test.csv`, `oyun_disi_engjpn_test.csv`, `TEST_ETIKET_HASH.txt`) tek commit'te. Sonrası için kural değişmez: etiketler F1'den sonra değişemez.
- **İki aralık için koşular baştan ve tek sefer yapılacak:** v2.1 ve v3, T1 ve T2. İptal edilen v2.1 T1 denemesi bir koşu sayılmaz, çünkü olay çıktısı oluşmadı ve hiçbir şey görülmedi. Ama raporda belirtilir. Çıktıları puanlamada kullanılmaz.
- **Puanlama kuralı değişmedi:** `TEST_KILIDI_PUANLAMA.md` §3–§4 ve `puanla_test.py`/`degerlendir.py` aynen geçerli.

## 3. Kilit ve hash mekanizmasındaki değişiklikler

`TEST_KILIDI_PUANLAMA.md` §5'e göre farklar şunlar; geri kalanı aynen geçerli.

| | P0 kuralı | EK1 kuralı |
|---|---|---|
| Ön kayıt commit'i | P0 = `TEST_KILIDI_PUANLAMA.md`'yi ilk ekleyen commit | **P1 = `TEST_ONKAYIT_EK1.md`'yi ilk ekleyen commit**. K1 korunan kalıplara `TEST_ONKAYIT*.md` eklendi. |
| K2: dondurulmuş dosyalar | Her biri git geçmişinde tek commit'te | Her birinin geçmişi **tam olarak [F1, F0]**: F0 = `daf8d79` (sabit), F1 P1'in torunu ve üç dosyada aynı. |
| K2: içerik | Toplamda en az 1 olay | **Her aralıkta en az 1 olay.** T1 olayları ve T1 oyun dışı kesitleri F0'dakiyle aynı. |
| K2: eski koşular | — | `kilitli_test/` altında P1'den başka bir ön kayıtla yapılmış `durum.json` varsa kilit açılmaz. |
| `--dondur` | Hash dosyası commit'liyse reddeder | Yalnız üç dosyanın geçmişi [F0] iken bir kez çalışır (F1); T1 F0'dan farklıysa ya da bir aralıkta olay yoksa reddeder. |
| Etiketleme aracı | Hash dosyası varsa açılmaz | Yalnız P1 varsa, P1'den beri korunan dosyalar değişmemişse, üç dosyanın geçmişi [F0] ise ve `--aralik T2` verilmişse açılır. F1'den sonra açılmaz. |

Kod: `olay_etiket_test.py` (`EK1_BELGE`, `F0`, `on_kayit_dogrula`, `t1_degismedi`), `nihai_test.py` (`ON_KAYIT_BELGE`, K2, `dondur`). `test_kilidi.py`, `puanla_test.py`, `degerlendir.py`, `analiz.py` ve `events_v2.py` değişmedi.

## 4. İş akışı (P1'den sonra)

1. `python olay_etiket_test.py --insan-etiketi --aralik T2` → `python olay_etiket_test.py --ozet`. T2'de olay olmalı ve açık kesit kalmamalı.
2. `python nihai_test.py --dondur` (F1).
3. `python nihai_test.py --denetle`: "KOSULLAR TAMAM" olmalı.
4. `python nihai_test.py --calistir`: dört koşu, ön planda; koşu sırasında depoya dokunulmaz.
5. `kilitli_test/*/durum.json` ve `olaylar.csv` commit → `python puanla_test.py` → commit.

## 5. Sınırlar ve açıklık

- T1 ve T2 aynı oturumda etiketlenmedi. T2, T1'den sonra ve bir kesinti ardından etiketlendi. Etiketleyici iki aralıkta aynı tanımları (`olay_etiket_test.py`) kullanır.
- İptal edilen denemede, kilitli T1'in ilk ~2 dakikalık karelerinde oyuncu ve top tespiti yapıldı ve diske yazıldı. Hiçbir çıktı görülmedi ve olay üretilmedi. Bu dosyalar `kilitli_test_iptal/` altında okunmadan saklanır; tespit çıktıları (`players.csv`, `ball_candidates.csv`) ve `log.txt` gitignore'dadır.
- Bu ek ile birlikte yapılan kod değişiklikleri yalnız etiket dondurma ve etiketleme erişimiyle ilgili. Sistemler, parametreler ve puanlama aynı.
