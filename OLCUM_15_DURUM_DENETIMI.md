# OLCUM_15 — Proje durum denetimi (salt okuma)

Tarih: 2026-11-29. Bu denetimde hiçbir proje dosyası değiştirilmedi; tek yeni dosya bu rapor. Hiçbir hat çalıştırılmadı. Yalnızca `--help` denendi, o da sadece argümanları işten önce okuyan betiklerde. Diğer betikler kod çalıştırılmadan incelendi: sözdizimi ayrıştırıldı ve import'ların bulunup bulunmadığına bakıldı. `puanlama_kor_anahtar.csv` açılmadı.

## 1. Git

| Konu | Durum |
|---|---|
| Dal | `main`, `origin/main` ile aynı (ileride/geride 0/0), `git fetch --dry-run` boş |
| Çalışma ağacı | **Kirli değil, ama bir izlenmeyen dosya var:** `model_bilgi.py` (403 B, 2026-11-02; `best.pt`'nin eğitim argümanlarını ve metriklerini yazdırıyor) |
| Uzak | `origin` → `https://github.com/b1rcan/MatchNarrator.git` |
| Dallar | `main`, `yedek_oncesi` (yalnız yerelde, uzağa gönderilmemiş), `origin/main` |
| Etiket | `v2.1` → `57fb1e2` (yeni geçmişte; uzakta da aynı) |
| Son commit'ler | ef7f4a5 OLCUM_11 atıf satırı · fa8c0c9 README · 8597025 Merge · 6e7ea77 Spiker v2 · 2506268 Spiker prototipi · d5d61ae Güven kapılama · 57fb1e2 v2.1 · 248ec63 Docs · 6594762 İskelet (toplam 9 commit) |
| `yedek_oncesi` | Yeniden yazılmadan önceki geçmiş (main ile ortak geçmişi yok). main'den tek farkı `OLCUM_11_SURUM_V2_1.md` içindeki 2 satır; bunlardan biri `Co-Authored-By` atıf satırı. |

İzlenen dosya sayısı 76: kod, raporlar, etiket CSV'leri ve küçük JSON/CSV çıktıları.

## 2. Dosya envanteri (rol bazlı)

### Olay hattı
| Dosya | Boyut | Son değişim | Görev |
|---|---|---|---|
| extract_v2.py | 7,1 KB | 10-12 13:18 | YOLO + takip (meta: botsort), top adayları → players.csv, ball_candidates.csv, meta.json |
| saha_kalibrasyon.py (+ saha_cizgi.py, saha_geometri.py) | 7,2 / 7,2 / 1,9 KB | 10-12 / 10-01 | Kare başına homografi → homography.csv |
| events_v2.py | 28,3 KB | 10-12 13:18 | Sahipliğe dayalı PAS / TOP KAYBI tespiti → events.csv, ball_track.csv, possession.csv, teams.csv |
| takim_siglip.py | 8,2 KB | 10-12 13:59 | SigLIP ile takım ataması → teams_siglip*.csv |
| olay_zenginlestir.py | 8,7 KB | 10-12 14:31 | Olaylara konum/mesafe/bölge/güven ekler → olaylar_zengin.json |
| event_engine.py, extract_tracking_data.py, test.py | 2,8 / 1,0 / 1,0 KB | 09-28 / 10-01 | **v1 (eski)** hat |
| dogrulama_videosu.py | 3,6 KB | 10-12 | Doğrulama videosu (dogrulama.mp4) |

### Ölçüm / değerlendirme
| Dosya | Boyut | Görev |
|---|---|---|
| degerlendir.py | 11,0 KB | F1, bootstrap, karşılaştırma |
| degerlendirme_tablosu_uret.py → degerlendirme_tablosu.csv | 2,2 / 6,1 KB | Tablo |
| guven_kapilama.py, red_analizi.py, karsilastir_takim.py, tk_fp_analiz.py | 4,5 / 1,4 / 1,5 / 4,7 KB | Analizler |
| tarama_07/08/10/filtre/val.py | 2–5 KB | Parametre taramaları (çıktı: `tarama/`) |
| teshis_takip.py, teshis_top_kaybi.py, teshis_tk_fp.py | 1,8 / 9,5 / 6,2 KB | Teşhis + teshis_*.png (19 adet) |
| etiketleme.py | 4,9 KB | Etiketleme aracı |
| olgu_kontrol.py → olgu_kontrol_detay.csv, ihlal_tablosu.csv | 6,9 / 5,9 / 0,4 KB | LLM cümlelerinin olgularla tutarlılığı |

### Spiker
| Dosya | Boyut | Son değişim | Görev |
|---|---|---|---|
| spiker_ortak.py / spiker_ortak_v2.py | 4,3 / 6,5 KB | 14:38 / 16:09 | Takvim v1 / v2 (4 sn kuralı, birleştirme) |
| spiker_ozet.py → pencere_ozet.json | 3,4 / 27,5 KB | 14:38 | Pencere özetleri |
| spiker_sablon.py → spiker_sablon.json (14 cümle) | 3,2 / 2,8 KB | 14:38 | **v1** şablon |
| spiker_sablon_v2.py → spiker_sablon_v2.json (24 cümle), spiker_girdi_v2.json | 1,6 / 4,5 / 10,4 KB | 16:09 | v2 şablon |
| spiker_llm.py → spiker_llm.json, spiker_llm_meta.json | 4,4 / 11,3 / 1,2 KB | 14:39–15:29 | **v1** LLM |
| spiker_llm_v2.py → spiker_llm_naif_v2.json, spiker_llm_korumali_v2.json, spiker_llm_v2_meta.json | 7,8 / 38,0 / 38,7 / 1,3 KB | 16:11–16:20 | v2 LLM (naif / korumalı) |
| ablasyon_v2.py → ablasyon_v2.csv, ablasyon_v2_md.md | 4,5 / 1,0 / 0,9 KB | 16:20 | Ablasyon |
| puanlama_kor_uret.py → puanlama_kor.csv | 3,2 / 10,8 KB | 16:20 | Kör puanlama tablosu |
| puanlama_kor_anahtar.csv | **1423 B, var** (açılmadı) | 16:20 | Kör anahtar (.gitignore'da) |

### TTS
| Dosya | Boyut | Görev |
|---|---|---|
| tts_chatterbox_test.py | 2,7 KB | Chatterbox Multilingual denemesi (tts_venv'de çalışır) |
| tts_olcum.json | 2,7 KB | Yükleme 151,7 sn, VRAM tepe 3587 MiB, ortalama üretim 2,94 sn/cümle |
| tts_ornekler/ | 3,5 MB, 10 wav | Aşağıda (§5) |

### Config, etiket, ara veri
| Dosya | Boyut | Not |
|---|---|---|
| config_takimlar.json | 36 B | `{"A":"Barcelona","B":"Espanyol"}` |
| meta.json | 165 B | barca_tactical.mp4, kare 1500–9000 (60–360 sn), 25 fps, 1280×720, tracker botsort |
| gercek_olaylar.csv / _test / _val | 574 / 347 / 580 B | Elle etiketler (izleniyor) |
| tracking_data.csv | 142 MB | v1 çıktı (09-28) |
| players.csv / players_fixed.csv | 9,4 MB / 9,4 MB | Aynı boyut ama içerikleri farklı (md5 farklı) |
| ball_candidates.csv, ball_track.csv, homography.csv, possession.csv | 0,6 / 0,4 / 1,4 / 0,02 MB | Ana aralık (60–360 sn) |
| events.csv, events_adaylar.csv, events_passer_end.csv, events_receiver_start.csv | 2,6 / 10,8 / 2,6 / 2,6 KB | Olaylar ve deneme varyantları |
| teams.csv, teams_siglip.csv, teams_siglip_k3.csv | 20 / 77 / 77 KB | Takım atamaları |
| olaylar_zengin.json | 134 KB | 95 olay (§5) |

### Raporlar
GERI_KURULUM_RAPORU.md, OLCUM_01 … OLCUM_14 (14 rapor; OLCUM_11 en son 10-31'de güncellendi), README.md (10,7 KB), **README.md.bak** (3,0 KB, izlenmiyor).

### Modeller ve videolar
| Dosya | Boyut | Not |
|---|---|---|
| football-pitch-detection.pt | 140 MB | Saha anahtar noktaları |
| last.pt / best.pt | 24,5 / 6,3 MB | Eğitilmiş tespit modeli (last ile best arasındaki boyut farkı dikkat çekici: last'ta optimizer durumu da olabilir) |
| yolov8n.pt | 6,5 MB | Hazır model |
| barca_tactical.mp4 | 515 MB | 1280×720, 25 fps, 2900 sn (~48 dk), ana video |
| mac2.mp4 / kisa_klip.mp4 / mac_klip.mp4 | 354 / 47 / 3 MB | Diğer klipler |
| dogrulama.mp4 | 316 MB | Doğrulama videosu çıktısı |

### Büyük klasörler
| Klasör | Boyut | Dosya | İçerik |
|---|---|---|---|
| runs/ | 277 MB | 6 | YOLO predict ×5 + track (10-06) |
| tarama/ | 272 MB | 183 | Parametre taraması çıktıları + özet CSV'ler |
| veri_360_540/ | 56 MB | 65 | İkinci aralık (360–540 sn) hat çıktıları, hat.sh, loglar, alt taramalar |
| sonuc_bytetrack/ | 9 MB | 4 | Eski ByteTrack çıktısı (09-28) |
| tts_ornekler/ | 3,5 MB | 10 | wav |
| __pycache__/ | 280 KB | 24 | |
| .venv/ | ölçülmedi (du zaman aşımı) | | Ana ortam |
| C:\Users\gorur\tts_venv | ≈5,4 GB (OLCUM_14 beyanı; bu denetimde ölçülemedi) | | Proje klasörü **dışında** |

Yedek kod dosyaları (izlenmiyor): `events_v2.py.bak`…`bak5` (6 adet), `degerlendir/etiketleme/extract_v2/saha_kalibrasyon/takim_siglip.py.bak_20261012`.

### Beklenen ama OLMAYAN
- **`tts_cikti/`** klasörü yok (takvimdeki 24 cümlenin TTS çıktısı üretilmemiş).
- **Ses ile videoyu birleştiren bir betik yok.** `*.py` dosyalarında ffmpeg, adelay, amix, moviepy ya da pydub kullanımı yok.
- **Arayüz betiği yok.** streamlit, gradio, PyQt, tkinter, flask, fastapi geçen bir dosya yok.
- **Tek komutla uçtan uca çalıştıran bir betik yok.** Yalnız `veri_360_540/hat.sh` var, o da yalnızca olay hattını kapsıyor.
- **Bağımlılık dosyası yok:** `requirements.txt` ya da `environment.yml` bulunmuyor.
- `tts_venv` proje içinde değil, `C:\Users\gorur\tts_venv` altında. README bunu belirtiyor.
- 24 cümlenin hepsi için TTS yok: yalnızca 10 benzersiz şablon cümlesi seslendirilmiş.

## 3. Ortam

| Bileşen | Durum |
|---|---|
| .venv Python | 3.12.10 (95 paket) |
| .venv önemli paketler | torch 2.11.0+cu128, torchvision 0.26.0+cu128, ultralytics 8.4.175, supervision 0.30.9, opencv-python 5.0.0.93, langdetect 1.0.9, requests 2.34.2, numpy 2.5.2, pandas 3.0.6, transformers 5.19.0, scikit-learn 1.9.1, lapx 0.10.0 |
| .venv arayüz | **streamlit / gradio / PyQt yok** |
| tts_venv Python | 3.12.10 |
| tts_venv | **chatterbox-tts 0.1.7**, torch 2.6.0+cu124, torchaudio 2.6.0+cu124, transformers 5.2.0, numpy 1.26.4, librosa 0.11.0, soundfile 0.14.0, resemble-perth 1.0.1, **gradio 6.8.0** (chatterbox'la birlikte gelmiş) |
| ffmpeg | 9.0.2 full_build (gyan.dev, WinGet), PATH'te; ffprobe da var |
| ollama list | llama3.1:8b (4,9 GB), qwen3.5:4b (3,3 GB), gemma3:4b (3,4 GB) |
| ollama ps | Boş (yüklü model yok) |
| GPU | RTX 4050 Laptop, 0 / 6141 MiB kullanımda, %0 |
| Disk | C: 144,8 GB boş (331 GB dolu); B: 268,7 GB boş |
| `yedek_oncesi` dalı | Var (yerelde) |
| %TEMP% yedek zip | **Bulunamadı.** %TEMP% altında 4 seviye derinliğe kadar futbol, matchnarrator ya da yedek adlı bir zip yok. 30.10–02.11 arası tarihli zip de yok. İkinci Beyin notu "zip duruyor (beyan)" diyor ama doğrulanamadı; silinmiş ya da başka bir yerde olabilir. |

## 4. Çalışabilirlik

| Betik | Yöntem | Sonuç |
|---|---|---|
| extract_v2 | `--help` | OK (çıkış 0) |
| saha_kalibrasyon | `--help` | OK |
| events_v2 | `--help` | OK |
| degerlendir | `--help` | OK |
| olay_zenginlestir | `--help` | OK |
| spiker_llm_v2 | `--help` | OK |
| spiker_ozet | statik (argparse yok; `--help` betiği çalıştırırdı) | Sözdizimi OK, import'lar bulundu |
| spiker_sablon_v2 | statik (argparse yok) | OK (spiker_ortak_v2, spiker_sablon bulundu) |
| ablasyon_v2 | statik (argparse ve `__main__` yok; import edilince çalışır) | OK |
| puanlama_kor_uret | statik (argparse ve `__main__` yok) | OK. **Dikkat:** çalıştırılırsa kör tablo ve anahtar yeniden üretilebilir. |
| tts_chatterbox_test | statik | .venv'de **chatterbox ve torchaudio EKSİK** (beklenen bir durum). tts_venv'de OK. |

Hata veren betik yok. Tek koşul: `tts_chatterbox_test.py` yalnızca tts_venv ile çalışır.

## 5. Spiker durumu

- **olaylar_zengin.json:** 95 olay (70 PAS, 25 TOP KAYBI).
  - `ana_60_360`: 56 olay, 64,64–352,08 sn
  - `veri_360_540`: 39 olay, 376,16–532,84 sn
- **spiker_sablon_v2.json:** 24 cümle, 1:07.18 – 6:53.30. Takvim 1:00–3:00 ile doğrulama setinin ilk dakikasını (6:00–7:00) kapsıyor; test seti (180+ sn) bilerek dışarıda. v1 `spiker_sablon.json`: 14 cümle (1:05–2:30).
- **puanlama_kor.csv:** 60 satır. Sütunlar: id, slot_bilgisi, cumle, `dogruluk (e/h)`, `akicilik (1-5)`. **Doluluk 0/60 ve 0/60, yani kullanıcı henüz puanlamamış.**
- **tts_ornekler/:** 10 wav, toplam 3,5 MB, 24 kHz, mono, pcm_f32le, toplam ≈37,2 sn.
  - Süreler 2,80–5,44 sn: 3,64 · 3,04 · 2,80 · 4,08 · 4,92 · 3,64 · 5,44 · 3,96 · 2,80 · 2,88
  - Dosyalar: `cumle_01_v01` … `cumle_10_v11` (v10 yok, numaralandırma atlıyor)

## 6. Voicebox

- Program Files, Program Files (x86), LocalAppData, AppData ve LocalAppData\Programs altında `*voicebox*` adlı klasör yok. Kaldırma kayıtlarında da Voicebox yok. Downloads ve %TEMP%'te kurulum dosyası yok. **Sonuç: kurulu değil.**
- `GET http://127.0.0.1:17493/docs` → **yanıt yok** ("Uzak sunucuya bağlanılamıyor"). Endpoint listesi alınamadı. OLCUM_14'teki şema (POST /generate, GET /generations/{id}/audio) hâlâ doğrulanmadı.

## 7. Piper

- `pip index versions piper-tts` → en son **1.8.0** (1.1.0–1.8.0 arası sürümler mevcut). Hiçbir şey kurulmadı.
- Türkçe ses: HuggingFace `rhasspy/piper-voices` deposunda `tr/tr_TR/dfki/medium` var. Yani **tr_TR için en az bir ses (dfki, medium) mevcut.** Dosya boyutları ve lisans kontrol edilmedi.

## 8. Uçtan uca demo için eksikler

| Hat parçası | Durum | Neden |
|---|---|---|
| Video → olay (tespit, kalibrasyon, olay, zenginleştirme) | **Hazır** | Betikler `--help` veriyor. 60–360 ve 360–540 sn aralıklarının çıktıları ve olaylar_zengin.json (95 olay) var. Ama hat elle, adım adım çalışıyor ve yaklaşık 7 kat gerçek zamandan yavaş (OLCUM_11). |
| Olay → cümle takvimi | **Kısmen** | Takvim v2 ve şablon ile LLM çıktıları var, ama yalnızca 24 slot için (1:00–3:00 ve 6:00–7:00). 95 olayın tümünü kapsamıyor. Kör puanlama yapılmadı, bu yüzden şablon mu korumalı LLM mi kullanılacağı belirsiz. |
| Cümle → TTS wav | **Kısmen** | Chatterbox çalışıyor (10 örnek var). Ama takvimdeki 24 cümleyi zaman damgasıyla seslendiren bir betik ya da `tts_cikti/` yok. Ses kalitesi dinlenmedi. Voicebox kurulu değil. Piper sorgulandı ama denenmedi. |
| Ses + video birleştirme | **Yok** | ffmpeg 9.0.2 hazır, ama wav'ları zaman damgasına göre yerleştirip (adelay/amix) videoyla birleştiren bir betik yok. Cümlelerin üst üste binme ya da sürenin 4 sn'yi aşma durumu ele alınmamış (5,44 sn'lik örnek var). |
| Arayüz | **Yok** | Arayüz kodu yok. .venv'de UI kütüphanesi yok; gradio yalnızca tts_venv'de var. |

## 9. Riskler

1. **v1 ve v2 çıktılar yan yana duruyor:** `spiker_sablon.json` / `_v2`, `spiker_girdi.json` / `_v2`, `spiker_llm.json` / `spiker_llm_*_v2.json`, `spiker_ortak.py` / `_v2`, ayrıca `event_engine.py` ve `tracking_data.csv` (v1, 142 MB). Demoda yanlış dosyayı okumak kolay.
2. **Ad ile içerik uyuşmuyor:** `sonuc_bytetrack/` klasör adı ByteTrack diyor, ama güncel `meta.json` tracker olarak `botsort.yaml` gösteriyor. `players.csv` ile `players_fixed.csv` aynı boyutta ama içerikleri farklı.
3. **.gitignore, hattın ara anahtar girdisini de gizliyor:** spiker hattının girdisi olan `olaylar_zengin.json` ile `events*.csv`, `teams*.csv`, `homography.csv` ve `veri_360_540/` repoda yok. Repoyu klonlayan biri spiker adımlarını çalıştıramaz; tüm hattı videodan yeniden üretmesi gerekir, video ve `*.pt` de repoda değil. `*.png` kuralı tüm teşhis görsellerini de dışarıda bırakıyor. (`puanlama_kor_anahtar.csv` ve `tts_ornekler/*.wav` bilerek dışarıda bırakılmış.)
4. **Bağımlılıklar kayıtlı değil:** iki ortamın paket listesi yalnızca README'de kısmen yazıyor. torch sürümleri ortamlar arasında farklı (2.11+cu128 ve 2.6+cu124), numpy da (2.5 ve 1.26). İki ortam birleştirilemez.
5. **VRAM:** Chatterbox tepesi ≈3,6 GB, Ollama modelleri ≈3,7–4,9 GB, toplam 6 GB. Bu ikisi aynı anda çalışamaz; demo hattı LLM ve TTS'i sırayla, model boşaltarak çalıştırmalı. Chatterbox'un ilk yüklenmesi 151,7 sn sürüyor.
6. **Kör puanlamayı bozma riski:** `puanlama_kor_uret.py`'de `__main__` koruması yok. Yanlışlıkla çalıştırılır ya da import edilirse tablo ve anahtar yeniden karıştırılabilir. Puanlama 0/60.
7. **Yedekler:** `yedek_oncesi` dalında hâlâ atıf satırı var (yerelde; uzağa push edilirse yeniden yayınlanır). İkinci Beyin'de kaydı olan zip bulunamadı.
8. **Dağınıklık:** 11 adet `.bak*`, `README.md.bak`, izlenmeyen `model_bilgi.py`.
9. **Disk:** sorun yok (C: 144,8 GB boş). Proje klasörü yaklaşık 1,5 GB, buna .venv ve tts_venv dahil değil.
