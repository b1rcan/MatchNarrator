# OLCUM_16 — Uçtan uca hat (1:00–3:00), Piper testi, küçük düzeltmeler

Tarih: 2026-11-29. Kurallar: test seti ve `gercek_olaylar*.csv` dosyalarına dokunulmadı (git diff boş). v2.1 parametreleri (`events_v2.py`) değişmedi. `puanlama_kor_anahtar.csv` açılmadı. `puanlama_kor_uret.py` çalıştırılmadı; iki kör dosyanın tarihi hâlâ 2026-10-12 16:20. Push yapılmadı. **Sesler dinlenmedi.**

İş bölümü: A kısmı bir alt ajan (Sonnet), C kısmının kodu bir fork ajanı tarafından yazıldı. B kısmını, hattın uçtan uca çalıştırılmasını, doğrulamayı ve bu raporu ana ajan yaptı.

## A. Küçük düzeltmeler

1. **puanlama_kor_uret.py** (yedek: `.bak_20261129`)
   - Üst düzeydeki tüm kod `main()` içine taşındı ve `if __name__ == "__main__":` koruması eklendi.
   - `puanlama_kor.csv` ya da `puanlama_kor_anahtar.csv` zaten varsa betik hiçbir dosyayı açmadan `sys.exit` ile duruyor. Üzerine yazmak için `--zorla` gerekiyor.
   - Seed değerleri (7/11), sıralama ve sütunlar aynen kaldı.
   - `py_compile` sonucu: OK.
2. **.gitignore** (yedek: `.bak_20261129`)
   - `olaylar_zengin.json` satırı kaldırıldı.
   - Eklenenler: `piper_venv/`, `piper_modelleri/`, `piper_ornekler/`, `tts_cikti_*/`, `*.wav`, `*.log`. İzlenen hiçbir `.log` ya da `.wav` dosyası yoktu, mevcut dosyalar etkilenmedi.
   - `git check-ignore` kontrolü:
     - İzlenebilir: `olaylar_zengin.json`, `pencere_ozet.json`, `spiker_sablon_v2.json`, `config_takimlar.json`, `anlatim_zaman_cizelgesi*.json`, `tts_olcum.json`, `piper_olcum.json`.
     - Ignore'da kalanlar: `puanlama_kor_anahtar.csv`, `tracking_data.csv`, `*.mp4`, `*.pt`, `*.onnx`, wav dosyaları, `.venv`, `tts_venv`, `piper_venv`, `players*.csv`.
3. **requirements_ana.txt:** projedeki `*.py` dosyalarının doğrudan import ettiği paketler.
   - Paketler: opencv-python 5.0.0.93, numpy 2.5.2, pandas 3.0.6, supervision 0.30.9, ultralytics 8.4.175, torch 2.11.0 (cu128 notu var), transformers 5.19.0, scikit-learn 1.9.1, umap-learn 0.5.12 (takim_siglip.py için), langdetect 1.0.9.
   - torchvision, requests ve Pillow hiçbir dosyada doğrudan import edilmediği için listede yok.

   **requirements_tts.txt:** chatterbox-tts 0.1.7, torch/torchaudio 2.6.0 (cu124), soundfile 0.14.0, numpy 1.26.4.

   Piper ortamı: `piper-tts==1.8.0`. Bağımlılıkları onnxruntime 1.32.0, numpy 2.5.5, protobuf 7.36.2, flatbuffers, packaging ve pathvalidate.

## B. Piper testi (`piper_venv`, CPU)

- **İndirme boyutu (kurulumdan önce hesaplandı):**

  | Öğe | Boyut |
  |---|---|
  | piper_tts | 34,1 MB |
  | onnxruntime | 16,7 MB |
  | numpy | 12,6 MB |
  | Diğerleri | 0,6 MB |
  | **Paketler toplamı** | **64,0 MB** |
  | `tr_TR-dfki-medium.onnx` + `.json` | 63,2 MB |
  | **Toplam** | **≈127 MB** (250 MB sınırının altında) |

  Modelin SHA-256 değeri HuggingFace LFS kaydıyla eşleşiyor. Başka tr_TR sesi yok; `rhasspy/piper-voices` deposunda `tr/tr_TR` altında yalnızca `dfki/medium` var.
- **Betik:** `piper_test.py`, tts_chatterbox_test.py ile aynı 10 cümleyi seslendiriyor → `piper_ornekler/01..10.wav` (22,05 kHz) ve `piper_olcum.json`.

| Ölçüt | Piper (CPU) | Chatterbox (OLCUM_14, GPU) |
|---|---|---|
| Model yükleme | **0,44 sn** | 151,7 sn (ilk yükleme) |
| Cümle başına üretim (ort.) | **0,55 sn** (0,08–1,07) | 2,94 sn (ilki hariç) |
| RTF (ort.) | **0,145** (0,03–0,26) | ≈0,8 |
| Tepe RAM | 263 MiB | ölçülmedi |
| GPU | **0 MiB** (her ölçümde) | 3587 MiB tepe |
| Ortalama ses süresi | 3,77 sn | 3,72 sn |

- Piper çıktısı her çalıştırmada aynı olmuyor. Aynı cümlenin süresi iki çalıştırma arasında 3,37 ile 3,52 sn arasında değişti, çünkü gürültü örneklemesi her seferinde farklı.
- Ölçüm sırasında fork ajanı da CPU kullanıyordu; üretim sürelerindeki dalgalanmanın bir kısmı bundan olabilir.
- **Ses kalitesi dinlenmedi.**

## C. Uçtan uca hat

**Dosyalar**
- `spiker_akis.py`: takvim ve metin.
  - Seçenekler: `--bas/--bit/--mod sablon|korumali/--model/--gecikme/--cikti`.
  - Takvimi `takvim_v2` kuruyor. Gecikme (0,8) yalnızca çalışma anında atanıyor, dosyadaki sabit değişmedi.
  - Korumalı modda iş bitince `ollama stop` çalışıyor.
- `tts_uret.py`: `--backend chatterbox|piper`. Doğru venv'de kendini yeniden başlatıyor. Hazır varsayılan ses kullanıyor, ses klonlama yok.
  - Çıktılar: `tts_cikti_<backend>/NNN.wav`, `anlatim_zaman_cizelgesi_<backend>.json` (`sure_sn` alanıyla) ve `tts_uret_<backend>_log.json`.
- `video_birlestir.py`: barca_tactical.mp4'ün `bas..bit` aralığını kesiyor, sesleri `adelay` ile yerleştirip `amix normalize=0` ile karıştırıyor.
  - Orijinal ses %25'e indiriliyor; bu videoda ses akışı var.
  - Bir cümlenin sesi sonraki cümlenin başlangıcını geçiyorsa sonraki cümle atılıyor. Karşılaştırma son kabul edilen cümleye göre yapılıyor. Bitiş sınırını aşan ses kesiliyor.
  - Video libx264 ile kodlanıyor. Log: `video_birlestir_<backend>_log.json`.
  - ffmpeg 9'da `-filter_complex_script` kaldırıldığı için `-/filter_complex <dosya>` kullanılıyor.
- `run_demo.ps1`: tek komut, örneğin `powershell -ExecutionPolicy Bypass -File .\run_demo.ps1 -Backend piper -Bas 60 -Bit 180` (ek seçenekler: `-Mod`, `-Model`, `-Gecikme`, `-Nvenc`).

**Sonuçlar (şablon modu, 60–180 sn, gecikme 0,8)**

| Ölçüt | Değer |
|---|---|
| Cümle | **18** (8 tekil olay, 7 birleşik pas, 3 on saniye özeti) |
| Olay / temsil edilen olay | 26 / 23 → **kapsama 0,885**; olay başına cümle 0,577 |
| ≥4 sn kuralı | En küçük aralık 4,0 sn, ihlal 0 |
| Metin kaynağı | 15 cümle `spiker_sablon_v2.json` ile aynı, 3 cümle yeniden üretildi (gecikme 0,8 özet yerlerini kaydırıyor) |
| Ses başlangıcı − olay zamanı | Ortalama 0,93 sn, en fazla 2,32 sn (4 sn kuralı yüzünden ertelenen cümleler) |

| Ölçüt | Piper | Chatterbox |
|---|---|---|
| Model yükleme | 0,84 sn | 46,97 sn |
| Üretim ort. / maks. / toplam | **0,39 / 0,49 / 7,0 sn** | **10,90 / 16,08 / 196,2 sn** |
| RTF ort. | 0,10 | 2,67 |
| Tepe RAM / GPU | 271 MiB / 0 MiB | 4929 MiB / 3635 MiB |
| Ses ort. / maks. (4 sn'yi aşan cümle) | 3,81 / 4,68 sn (6) | 4,09 / 5,88 sn (9) |
| **Atılan cümle** | **1** (v14; v13'ün sesi yalnızca 0,01 sn taşıyor) | **2** (v08, v14) |
| Bitişte kesilen | v18 (2,59 sn) | v18 (3,12 sn) |
| Uçtan uca süre (`run_demo.ps1`) | **29,9 sn** | **256,6 sn** |
| Çıktı | `demo_piper_1_00_3_00.mp4` (17 MB, 120,0 sn, h264+aac) | `demo_chatterbox_1_00_3_00.mp4` (17 MB, 120,0 sn) |
| Ses seviyesi (volumedetect) | ortalama −24,4 dB, tepe −2,8 dB | ortalama −24,6 dB, tepe −3,1 dB |

**Ses kalitesi, telaffuz ve sesin olaya göre zamanlaması dinlenmedi ya da izlenmedi.**

## Sorunlar ve notlar

1. **Chatterbox bu oturumda yaklaşık 3,7 kat yavaştı:** cümle başına 10,9 sn, OLCUM_14'te 2,94 sn'ydi.
   - Kod OLCUM_14 ile aynı, ses süreleri de aynı (örneğin v01 3,64 sn).
   - Ayrı bir 3 cümlelik denemede de 7–13 sn sürdü, yani yavaşlık kalıcı.
   - GPU P0 durumundaydı, cihaz prize bağlıydı, güç planı "Dengeli". Asıl neden **doğrulanmadı**; GPU saat/güç sınırı ya da sürücü durumu olabilir.
   - Bu hızla Chatterbox canlı kullanım için uygun değil; Piper ise gerçek zamanın yaklaşık 10 katı hızlı.
2. **Çakışma kuralı katı:** Piper'da v14 yalnızca 0,01 sn'lik çakışma yüzünden atıldı. Küçük bir tolerans (örneğin 0,1 sn) ya da hızlandırma (`atempo`) düşünülebilir. Değiştirilmedi.
3. **Belirlenimci değil:** `tts_uret.py` sabit adlara yazıyor, yeniden çalıştırınca önceki çıktılarının üstüne yazar. Piper çıktısı da her seferinde biraz farklı.
4. **Mutlak yollar:** log JSON'larında mutlak Windows yolları var (python yorumlayıcısı, çıktı yolu).
5. **Çalıştırılmayanlar:** korumalı mod (LLM) uçtan uca denenmedi.
6. **İzin dışı ara çalıştırma:** fork ajanı kuru test sırasında Piper yolunu tam 18 cümleyle proje klasöründe çalıştırdı; talimatta bu yoktu. Çıktılar daha sonra `run_demo.ps1` ile yeniden üretildi.
