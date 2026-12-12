# Arayuz: "Video yukle ve analiz et" ve "Analiz ciktisi ve sahiplik" ekranlari

Dal `arayuz-ekranlar` (d5ea1c4'ten). Mevcut uc sayfa (Anlatimli Izleme, Olaylar, Olcumler) degismedi; `app.py`'ye iki sayfa eklendi.
Algilama koduna (analiz.py, events_v2.py, ...) dokunulmadi.

## Dosyalar

| Dosya | Gorev |
|---|---|
| `arayuz/yollar.py` | Yol ayarlari (ortam degiskenleri, asagida). Streamlit'siz. |
| `arayuz/analiz_is.py` | analiz.py arka plan isi: baslat, durum dosyasi, ilerleme, iptal, `--help` ile `--anlatim` denetimi. |
| `arayuz/sahiplik.py` | Topa sahip olma hesabi (saf fonksiyonlar, Streamlit'siz). |
| `arayuz/sonuc_ui.py` | Cikti klasoru bilesenleri: oynatici, olay tablosu, sahiplik bolumu (grafikler). Cikti klasorune yazmaz. |
| `arayuz/sayfalar/analiz.py` | Sayfa "Video yukle ve analiz et" (`/analiz`). |
| `arayuz/sayfalar/sahiplik.py` | Sayfa "Analiz ciktisi ve sahiplik" (`/sahiplik`): herhangi bir cikti klasoru. |
| `arayuz/test_sahiplik.py` | Sahiplik sinamasi (sentetik + `kilitli_test/v3_T1`). `python arayuz/test_sahiplik.py` |

## Yollar (ortam degiskenleri)

| Degisken | Varsayilan | Not |
|---|---|---|
| `FUTBOL_HAT_KOKU` | arayuzun kendi depo koku | analiz.py buradan calisir, agirliklari (`best.pt`, `runs/top_b/egitim_b2/weights/best.pt`, `football-pitch-detection.pt`) buradan okur. Ana depo bilerek varsayilan degil: analiz.py'nin ice aktardigi moduller kendi klasorlerine `chdir` yapip oraya yazabilir. |
| `FUTBOL_ANA_REPO` | `git rev-parse --git-common-dir` ile ana calisma agaci | Salt okunur: `videolar/`, ornek cikti klasorleri. Worktree disinda KOK'un kendisi. |
| `FUTBOL_VIDEO_DIZINI` | `HAT_KOKU/videolar`, `KOK/videolar`, `ANA_REPO/videolar` | `os.pathsep` ile birden cok. |
| `FUTBOL_PYTHON` | arayuzu calistiran yorumlayici | |

Arayuzun yazdigi her sey `arayuz_calisma/` altindadir (zaten `.gitignore`'da):
`analiz/<etiket>/{durum.json, log.txt, cikti/}`, `yuklenen/` (yuklenen videolar), `kesitler/` (ham aralik kesitleri).

## Analiz sayfasi

- Girdiler: video (klasorden ya da yukleme; yukleme `arayuz_calisma/yuklenen/`e, widget siniri 2048 MB, dosya bellege alinir),
  kurulum (`HAT_KOKU/olcum_setleri/kurulum_*.json`; ilk aciliste videoya ait olan secilir), Bas/Bit (sn),
  `--eksik-kurulum` ve `--anlatim` kutulari. Kurulumun videosu secilen videodan farkliysa ve kurulumda 5'ten az ornekli
  sinif varsa uyari verilir (analiz.py iki durumda da durur).
- `--anlatim` kutusu: `analiz.py --help` ciktisinda `--anlatim` yoksa devre disi ve nedeni yazilir (sonuc analiz.py'nin
  mtime'ina gore onbellekte; dosya degisince yeniden bakilir).
- Baslat: `<python> -u analiz.py <video> --kurulum <json> --aralik <bas> <bit> --cikti arayuz_calisma/analiz/<etiket>/cikti [--eksik-kurulum] [--anlatim]`,
  `cwd` = is klasoru, stdout+stderr -> `log.txt`, `CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP`. Ayni anda tek analiz.
- Durum: `durum.json` (pid, surecin create_time'i, komut, girdiler, durum = calisiyor/bitti/hata/iptal, cikis kodu).
  Popen nesnesi `@st.cache_resource` kaydinda; sunucu yeniden baslarsa surec pid + create_time eslesmesiyle (psutil)
  bulunur, cikis kodu bilinmezse log'daki `BITTI:` satirindan cikarilir.
- Ilerleme: log'daki son `"  n/N kare | h kare/sn | kalan ~d dk"` satiri (n/N). Kare dongusu bitince "olay motoru calisiyor".
  Panel `st.fragment(run_every=2)`; durum degisince sayfa bir kez tamamen yenilenir.
- Iptal: yalniz bu isin pid'i (create_time eslesirse) icin `taskkill /PID <pid> /T /F` (venv python baslaticisi, analiz.py,
  events_v2 alt sureci dahil tum agac); onceden alinan alt surec listesinden kalanlar psutil ile kapatilir.
- Hata (ornek: kilitli aralik `TEST KILIDI: ...`, SHA, kurulum-video uyusmazligi): log'un son 25 satiri gosterilir.
- Sonuc: biten isler arasindan secim; olay tablosu (`olaylar.csv`, satir secince video o ana gider), oynatici, sahiplik.

### Oynatici secimi

- `<cikti>/anlatim/anlatimli.mp4` varsa o oynatilir (yaninda ayni adli `.vtt` varsa altyazi olarak verilir).
- Yoksa ham aralik: **ffmpeg kesiti** (`-ss bas -to bit`, 720p H.264 + AAC, `arayuz_calisma/kesitler/` altina, bir kez,
  dugmeyle). `st.video(kaynak, start_time, end_time)` secilmedi: Streamlit yerel dosyayi bellege okuyup sunar, kaynak mac
  videosu ~1,8 GB.

## Topa sahip olma (`sahiplik.py`)

- Toplam kare = `meta.json` `end_frame - start_frame` (bitis haric; `ball_track.csv` satir sayisiyla ayni).
- Bir kare `possession.csv`'de o karenin izi `teams.csv`'de (yoksa `teams_m3.csv`) 0 ise **A**, 1 ise **B** karesidir.
- `possession.csv`'de satiri olmayan kare **sahipsiz** (top kimsede degil / havada / gorulmedi). Satiri olup izi
  `teams.csv`'de olmayan kare **takimsiz** (ayri sayilir; ornek ciktilarda 0).
- **Sahiplik yuzdesi = A / (A + B)**, yalniz sahipli karelerden; sahipsiz kareler pay disi ve ekranda ayrica
  ("Tum karelerde" cubugu: A, B, sahipsiz[, takimsiz] / toplam) gosterilir.
- Zaman grafigi: her saniye, merkezli kayan pencerede (varsayilan min(30, sure/6) sn, kaydirgacla) sahipli karelerde A/B payi;
  altta ayni penceredeki sahipli kare orani. Pencerede sahipli kare yoksa o saniye ustte atlanir (altta %0).
- Takim adlari: `analiz_bilgi.json` -> `m3.kurulum` -> kurulum json `takim_A`/`takim_B`.

Sinama (`kilitli_test/v3_T1`): 4500 kare; A 588, B 338, sahipsiz 3574, takimsiz 0; sahipli karelerde A %63,5 / B %36,5;
tum karelerde A %13,1 / B %7,5 / sahipsiz %79,4. Yuzde toplamlari 100, kare sayilari meta.json ve ball_track.csv ile tutarli.
