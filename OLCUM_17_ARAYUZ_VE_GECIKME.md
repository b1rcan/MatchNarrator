# OLCUM_17 — Arayüz, korumalı mod, eşzamanlı gecikme, telaffuz ve zamanlama

Tarih: 2026-11-29. Dal: `olcum16-uctan-uca`.

**Kurallara uyum**
- `gercek_olaylar*.csv`, `events_v2.py` ve v2.1 parametreleri değişmedi.
- `gercek_olaylar.csv` ve `gercek_olaylar_val.csv` yalnızca okundu. Test seti (180–360 sn) hiç kullanılmadı.
- `puanlama_kor_anahtar.csv` açılmadı, `puanlama_kor_uret.py` çalıştırılmadı.
- Değiştirilen her dosyanın önce `.bak_20261129b` yedeği alındı.
- Push yapılmadı.
- **Hiçbir ses dinlenmedi.**

**İş bölümü**
- Ajan 1 (fork): küçük düzeltmeler (1a–1d) ve telaffuz katmanı (6).
- Ajan 2 (fork): zamanlama ölçümü ve kalibrasyon (7a–7e).
- Ajan 3 (Sonnet): arayüz (4b–4e).
- Ana ajan:
  - Paket boyut kontrolleri, korumalı mod ve eşzamanlı ölçüm (2), Chatterbox teşhisi (3).
  - Hizalı demo (7f).
  - Tarayıcıda doğrulama ve arayüzde bulunan bir hatanın düzeltilmesi.
  - Rapor ve commit.

## 1. Küçük düzeltmeler

| Madde | Sonuç |
|---|---|
| 1a `--tolerans` (varsayılan 0,3) ve `--kuyruk` (run_demo'da 3) | Bir cümlenin sesi sonrakinin başlangıcını en fazla tolerans kadar aşarsa cümle atılmıyor; loga `tolerans_ile_kabul` olarak yazılıyor. Klip `bit+kuyruk`'a kadar uzatılıyor, son cümle kesilmiyor. mp4'ün yanına aynı adlı `.vtt` yazılıyor (`altyazi.py`). |
| 1b Piper tekrarlanabilirliği | Gürültü ONNX grafiğinin içinde üretiliyor; numpy ya da onnxruntime seed'i buna ulaşmıyor. Süreyi `noise_w_scale` belirliyor. Varsayılan `noise_w=0` ile 18 cümlenin süresi iki çalıştırmada aynı çıktı. Dalga biçimi de birebir aynı olsun istenirse ayrıca `--piper-noise 0`. |
| 1c Göreli yollar | Yeni log ve çizelge JSON'larında mutlak yol yok. Eski loglar ezilmedi; her çalıştırma `-Etiket` ile ayrı adlara yazılıyor. Kalan tek mutlak yol `tts_uret.py`'deki `tts_venv` konum sabiti (yapılandırma). |
| 1d `demo_piper_1_00_3_00_v2.mp4` | 18 cümlenin 18'i kabul edildi, atılan 0. `noise_w=0` ile sesler kısaldı, çakışma kalmadı. v18 kuyruk sayesinde kesilmedi, klip 123 sn. Üretim ortalama 0,55 sn, en fazla 0,72 sn. |

## 2. Korumalı mod ve eşzamanlı gecikme

### 2a. `demo_piper_korumali_1_00_3_00.mp4` (`-Mod korumali -Model gemma3:4b`)

| Ölçüt | Değer |
|---|---|
| Cümle | 18: 17 LLM (`llm_gemma3:4b`), **1 şablona dönüş** (v17) → dönüş oranı %5,6 |
| Yeniden deneme | Toplam 2, hepsi v17'de (3 denemede de doğrulamayı geçemedi) |
| LLM yükleme | 8,97 sn |
| LLM cümle başına | Medyan 2,81 sn, en az 2,40, en fazla 7,89 sn (v17) |
| Piper cümle başına | Ortalama 0,32 sn, en fazla 0,49 sn, GPU 0 |
| LLM + Piper cümle başına | Medyan ≈3,2 sn, en fazla 8,27 sn (v17) |
| Birleştirme | 18 kabul, 0 atılan, 3 tolerans ile kabul |
| `run_demo.ps1` toplam | 89,2 sn. Bitince `ollama stop` çalıştı, `ollama ps` boş. |

LLM metinlerinin anlamı değerlendirilmedi ve dinlenmedi.

Göze çarpan bir örnek: v18'de "taşımış" yerine "ilerletmiş" kullanılmış. "İlerletmek" bir yön ima ediyor olabilir ve istemdeki 4. kural (yön söyleme) açısından kontrol edilmeli. Otomatik doğrulama bunu yakalamadı.

### 2b. Eşzamanlı ölçüm: LLM GPU'da, TTS CPU'da (`eszamanli_olcum.py`, `piper_isci.py`)

**Nasıl ölçüldü**
- 1:00–3:00 gerçek zamanlı yeniden oynatıldı.
- Her slot bilgisi hazır olduğu anda üretime giriyor: olaylarda son olayın zamanında, pencere özetlerinde pencere sonunda.
- 1. iş parçacığı: Ollama'da korumalı yeniden ifade.
- 2. iş parçacığı: kalıcı bir Piper alt süreci (piper_venv, CPU).
- Ses başlangıcı = en geç olan: ses hazır, planlanan zaman ya da önceki sesin bitişi.
- **Olay tespitinin kendi gecikmesi dahil değil;** olay kendi zamanında biliniyor varsayıldı.

| Ölçüt (n=18; olay→ses için n=15) | Isınmış (`--isinma`) | Soğuk başlangıç |
|---|---|---|
| LLM cümle başına (medyan / en fazla) | 2,82 / 8,07 sn | 2,80 / **40,55 sn** (ilk çağrı) |
| Piper cümle başına (medyan / en fazla) | 0,45 / 0,63 sn | 0,44 / 0,54 sn |
| TTS kuyruğunda bekleme | ≈0 | ≈0 |
| Bilgi hazır → ses hazır (medyan / en fazla) | 3,27 / 8,47 sn | 3,23 / 41,0 sn |
| **Olay → ses başlangıcı (medyan / ortalama / en fazla)** | **3,37 / 3,87 / 8,47 sn** | 23,85 / 23,67 / 42,66 sn |
| Plandan sapma (medyan) | 2,56 sn | 18,29 sn |
| VRAM (model yüklü / tepe) | 3697 / 3705 MiB (yalnız Ollama) | 3693 / 3705 MiB |
| Şablona dönüş / yeniden deneme | 1 / 2 | 1 / 2 |

**Sonuç**
- "LLM GPU'da, TTS CPU'da" mimarisi aynı anda çalışabiliyor. VRAM yalnızca Ollama'nın yaklaşık 3,7 GB'ı; Piper GPU kullanmıyor.
- Isınmış sistemde olay ile sesin başlaması arasında medyan 3,4 sn geçiyor. Bunun yaklaşık 2,8 sn'si LLM, 0,45 sn'si Piper.
- Darboğaz LLM.
- **Soğuk başlangıç riski:** ilk gerçek istemin işlenmesi 40 sn sürdü. Sesler sırayla çalındığı için bu gecikme yaklaşık 2:30'a kadar kapanmadı. Canlı kullanımda gerçek istemle ısınma yapılması şart.
- Soğuk koşulda paralel ajanlar da CPU ve diski kullanıyordu; LLM yüklemesi 100 sn sürdü.

## 3. Chatterbox yavaşlık teşhisi (yalnızca okundu, ayar değiştirilmedi)

**Ortam**
- Güç planı "Dengeli". Prizde: PowerOnline True, pil %100.
- RTX 4050 Laptop, sürücü 617.42, PCIe Gen4 x8.
- torch 2.6.0+cu124, cuDNN 9.1.
- CPU i5-13500H, CurrentClockSpeed 2600 MHz.

**Üretim sırasında nvidia-smi örnekleri (5 sn aralıkla)**

| Zaman | Aşama | SM saati | Güç | Sıcaklık | Kısıtlama nedeni | P-durumu | Kullanım |
|---|---|---|---|---|---|---|---|
| 37,5 sn | üretim | 2370 MHz | 23,5 W | 42 °C | 0x1 (Idle) | P0 | %13 |
| 42,6 | üretim | 765 | 14,4 W | 41 | 0x1 | **P4** | %20 |
| 47,7 | üretim | 1950 | 24,5 W | 43 | 0x1 | P0 | %20 |
| 52,7 | üretim | 915 | 14,1 W | 42 | 0x1 | **P4** | %36 |
| 57,8 | üretim | 1440 | 17,2 W | 43 | 0x1 | P0 | %13 |
| 62,9 | üretim | 690 | 11,7 W | 42 | 0x1 | **P4** | %22 |

- `power.limit` alanı [N/A]. Boştayken `power.draw` 590 W gösteriyor, bu sürücünün geçersiz bir değeri.
- `nvidia-smi -q -d PERFORMANCE` çıktısında yalnızca "Idle" aktif. SW Power Cap, HW Slowdown ve Thermal etkin değil; yalnızca küçük bir SW Power Capping sayacı var (61 ms).
- 3 cümlelik denemede üretim 11,4 / 7,5 / 10,3 sn sürdü; sesler 3,64 / 2,80 / 3,64 sn. OLCUM_14'te aynı cümleler yaklaşık 2,8 sn'de üretiliyordu.

**Olası neden:** GPU kısılmıyor ya da ısınmıyor. Üretim sırasında GPU büyük ölçüde boşta: kullanım %13–36, saat düşük güç durumu P4'e iniyor, kısıtlama nedeni "Idle".
- Chatterbox'un otoregresif örnekleme döngüsü her token için CPU'dan kernel çağırıyor; darboğaz büyük olasılıkla CPU tarafında.
- "Dengeli" güç planı, CPU'nun çekirdek ve frekans durumu ya da aynı anda çalışan süreçlerin CPU yükü bunu etkiliyor olabilir. Ölçüm sırasında paralel ajanlar da çalışıyordu.
- Kesin neden doğrulanmadı. Doğrulamak için güç planını değiştirmek gerekiyordu, kurallar gereği bu yapılmadı.

## 4. Arayüz (Streamlit 1.67.0, ana `.venv`)

- **İndirme boyutu:** streamlit ve 15 bağımlılığı ≈54,0 MB (pyarrow 29,1, pydeck 11,4, streamlit 11,2), 150 MB sınırının altında. num2words ≈0,2 MB.
  - İkisi de kuruldu; numpy, pandas ve protobuf sürümleri değişmedi.
  - `requirements_ana.txt` güncellendi.
- **Dosyalar:**
  - `arayuz/app.py` (st.navigation), `arayuz/ortak.py`
  - `arayuz/sayfalar/izleme.py`, `olaylar.py`, `olcumler.py`
  - `arayuz/UML_KAYNAK.md`, `olcum_ozet.json`
- **Çalıştırma:** `.venv\Scripts\python.exe -m streamlit run arayuz/app.py`
- **Doğrulama:**
  - AppTest ile 4 dosyada exception ve hata yok.
  - `/_stcore/health` 200 döndü.
  - **Tarayıcıda (Playwright) bir hata bulundu ve düzeltildi.** `izleme.py`'deki `st.video(...) if vtt else st.video(...)` ifadesi Streamlit "magic" yüzünden ekrana DeltaGenerator yardım tablosu basıyordu; if/else'e çevrildi. AppTest bunu yakalamamıştı.
  - Olaylar ekranında satır seçimi çalışıyor: TOP KAYBI 1:16 seçilince anlatan cümle, "klip içinde 16,3. sn" bilgisi ve altyazılı video görünüyor.
  - Alt sayfa adresi (`/olaylar`) doğrudan açılınca sayfa boş kalıyor: Streamlit `/olaylar/_stcore/...` için 404 alıyor. Yan menüden gidince sorun yok.
- **Ekran görüntüleri:** `arayuz_ekran_1.png`, `arayuz_ekran_2.png`, `arayuz_ekran_3.png` proje kökünde (`*.png` kuralı yüzünden git'te izlenmiyor).
- **F1 tablosu:** `olcum_ozet.json`'daki geliştirme, test, doğrulama ve birleşik sayılar OLCUM_09 §3 ve OLCUM_11 ile karşılaştırıldı, birebir aynı.
- **Test edilmeyenler:** "Üret" düğmesi arayüzden tetiklenmedi; aynı komut doğrudan `run_demo.ps1` ile çalıştırıldı. Chatterbox seçilince sayfa uzun süre bloklu kalıyor (senkron okuma).

### UML kaynağı (ekran → girdiler, çıktılar, betikler, veri)

**1. Anlatımlı İzleme** (`arayuz/sayfalar/izleme.py`)
- Girdiler (yan panel):
  - `Bas (sn)` number_input 60, `Bit (sn)` number_input 180
  - `TTS arka ucu` selectbox {piper, chatterbox}
  - `Anlatım modu` selectbox {sablon, korumali}
  - `Model` selectbox {gemma3:4b, qwen3.5:4b, llama3.1:8b} (yalnız korumalı modda etkin)
  - `Hizalama` selectbox {baslangic, anahtar}, `Pay (sn)` number_input 0,0 (yalnız anahtar modunda etkin)
  - `Üret` button
- Girdi (ana alan): `Demo klibi` selectbox (demo_*.mp4, en yeni üstte).
- Çıktılar ve bileşenler: canlı üretim logu (st.empty/st.code), hata olursa st.error, st.video (.vtt altyazılı), aralık/kabul/atılan bilgisi, cümle tablosu (t_sn, metin, kaynak, sure_sn).
- Tetiklediği betik: `powershell -NoProfile -ExecutionPolicy Bypass -File run_demo.ps1 -Backend <b> -Bas <s> -Bit <s> -Mod <m> [-Model <m>] -Etiket ui_YYYYMMDD_HHMM [-Hizalama anahtar -Pay <p>]`. Bu da sırayla `spiker_akis.py`, `tts_uret.py`, (anahtar hizalamada `hizala.py`) ve `video_birlestir.py` betiklerini çalıştırıyor.
- Okuduğu veri: `demo_*.mp4`, `demo_*.vtt`, `video_birlestir_*_log.json` (`girdi` alanından çizelgeyi bulur), `anlatim_zaman_cizelgesi_<backend>[_<etiket>].json`.
- Yazdığı veri: kendisi yalnız `%TEMP%` altına geçici vtt yazar. Betikler demo mp4'ü, vtt'yi, çizelgeleri, logları ve `tts_cikti_*`'ı yazar.

**2. Olaylar** (`arayuz/sayfalar/olaylar.py`)
- Girdiler: `Demo klibi` selectbox, `Tip` multiselect {PAS, TOP KAYBI}, `Takım` multiselect {Barcelona, Espanyol}, tablo satır seçimi (st.dataframe, single-row).
- Çıktılar ve bileşenler:
  - Olay tablosu: id, zaman_sn, zaman, tip, takım, pas_mesafesi_m, bölge, anlatan cümle (yoksa "anlatilmadi"), kaynak.
  - Seçilen olay için başlık ve anlatan cümle.
  - Klip olayı kapsıyorsa `st.video(start_time = zaman_sn − bas)`, kapsamıyorsa zaman damgası.
- Tetiklediği betik: yok.
- Okuduğu veri: `olaylar_zengin.json`, `config_takimlar.json`, seçilen demonun `video_birlestir_*_log.json` ve çizelgesi.

**3. Ölçümler** (`arayuz/sayfalar/olcumler.py`)
- Girdi: yok.
- Çıktılar ve bileşenler:
  - F1 tablosu: set, kapsam, sürüm/ayar, TP, FP, FN, P, R, F1, %95 güven aralığı, kaynak.
  - TTS gecikme tablosu: dosya, model, yükleme, ortalama/en fazla üretim, RTF, RAM, GPU.
  - Kapsama ve cümle sayıları tablosu.
  - Birleştirme kabul/atılan tablosu.
  - Dosya yoksa st.info.
- Tetiklediği betik: yok.
- Okuduğu veri: `olcum_ozet.json` (yalnız F1; kaynağı OLCUM_09/11), `piper_olcum.json`, `tts_olcum.json`, `tts_uret_*_log.json`, `anlatim_zaman_cizelgesi*_ozet.json`, `video_birlestir_*_log.json`.

## 6. Telaffuz katmanı

- `telaffuz_sozlugu.json` kullanıcı tarafından düzenlenebilir. Alanlar: `kelimeler` (Barcelona → Barselona, Espanyol → Espanyol), `birimler` (m → metre, sn → saniye, % → yüzde; yalnız sayıdan sonra uygulanır), `sayilar: "yaziya"`, `bilinen_ozel_adlar`.
- `telaffuz.py` saf Python. Sayıları kendisi yazıya çeviriyor ve bileşikleri boşluklu yazıyor ("yirmi dört"); num2words bunları bitişik yazıyordu. 0–100000 aralığında num2words ile (boşluklar yok sayılarak) karşılaştırıldı, uyuşmayan 0.
- `tts_uret.py`:
  - Seslendirilen metin `konusma_metni`. Çizelgedeki `metin` alanı ve `.vtt` orijinal yazımla kalıyor.
  - Seçenekler: `--sozluk`, `--sozluk-yok`.
  - 18 cümlenin 17'si değişti; örneğin "24 metre" → "yirmi dört metre", "Barcelona" → "Barselona".
- Bilinmeyen büyük harfli kelimeler `telaffuz_bilinmeyen_piper_<etiket>.json` dosyasına yazılıyor.
  - Cümle içinde bilinmeyen kelime yok.
  - Cümle başında görülenler `cumle_basi: true` ile işaretli: Kısa, Son, Bu, Pasla, Top.
- Sınır: "2,5 sn'lik" → "iki virgül beş saniye'lik" oluyor; ekte ünlü uyumu yapılmıyor.

## 7. Zamanlama ölçümü ve kalibrasyonu (`hizala.py`, `zamanlama_olc.py`, `zamanlama_sonuc.json`, `zamanlama/`)

### 7a. Teknik kontrol

- **Karıştırmada sistematik kayma yok.** Gerçek ses başlangıcı ile plan arasındaki fark ortalama +0,055 sn, medyan +0,032, en fazla +0,473 sn (17 cümle).
  - Wav başındaki sessizlik çıkarılınca fark ortalama 0,005 sn, en fazla 0,015 sn.
  - Wav başı sessizlik ortalama/en fazla: Piper 0,039 / 0,459 sn, Chatterbox 0,113 / 0,33 sn.
- **Kesim kareye duyarlı.** `-ss` girdiden önce ve video yeniden kodlanıyor; anahtar kareye (54,52 sn) yapışma yok. PSNR karşılaştırmasıyla doğrulandı.
  - Ancak kaynak videonun `start_time` değeri 0,040 sn. Bu yüzden görüntü, kare numarasından hesaplanan olay zamanlarına göre sabit 1 kare (40 ms) erken. Önemsiz ama sistematik.

### 7b–7c. Hizalama

- Piper (tr_TR-dfki-medium) kelime ya da fonem zaman bilgisi vermiyor: `include_alignments=True` boş liste döndürüyor. Bu yüzden **karakter oranı** kullanıldı: ofset = konuşma süresi × (anahtar kelimenin karakter konumu / toplam karakter). Hesap baş ve son sessizlik çıkarılarak yapılıyor.
- Birleşik pas cümleleri ilk olaya hizalanıyor ve çizelgede `hizalama_referansi: ilk_olay` olarak işaretli.
- Pencere özetleri hizalanmıyor (`yok`).
- 4 sn kuralını korumak için gerekli cümleler ileri itiliyor.

### 7d–7e. Nesnel hata

Hata = anahtar kelimenin duyulduğu an − etiket zamanı. Eşleştirme aynı tip ve ±1 sn ile yapıldı; birleşik paslarda her pas ayrı sayıldı.

| Set / koşul | n | Medyan | Ortalama | Std | Min / maks | ≤0,5 sn | ≤1 sn |
|---|---|---|---|---|---|---|---|
| Geliştirme 60–180, başlangıç (gecikme 0,8) | 18 | +2,96 | +3,12 | 1,26 | +1,16 / +5,45 | 0 | 0 |
| Geliştirme, anahtar (pay 0,1) | 18 | −0,36 | −0,88 | 1,35 | −3,38 / +0,90 | 0,556 | 0,667 |
| Doğrulama 360–420, başlangıç | 3 | +2,81 | +3,34 | 0,91 | +2,58 / +4,62 | 0 | 0 |
| Doğrulama, anahtar (pay 0,1) | 3 | −0,10 | −0,73 | 0,94 | −2,06 / −0,02 | 0,667 | 0,667 |

- **Pay seçimi:** −0,5 ile +1,5 arası 0,1 adımla yalnız geliştirme setinde tarandı. Ölçüt önce |hata| ≤ 0,5 oranının en yüksek olması, eşitlikte medyan |hata| değerinin en küçük olması. Seçilen pay **0,1**; doğrulamada bu sabit değerle sınandı.
- **Doğrulama n=3, sonuç zayıf.**
- Başlangıç koşulundaki büyük pozitif hata, Türkçede fiilin cümle sonunda gelmesinden kaynaklanıyor.
- **Anahtar hizalama yalnız çevrimdışı demo için geçerli.** Cümleler olaydan önce başladığı için canlı yayında kullanılamaz.

### 7f. `demo_piper_hizali_1_00_3_00.mp4`

- Komut: `run_demo.ps1 -Backend piper -Hizalama anahtar -Pay 0.1 -Etiket hizali`
- 18 cümleden 17'si kabul edildi. 1 cümle atıldı: v13, v12'nin sesi 0,37 sn taşıyor (tolerans 0,3).
- Toplam süre 25,9 sn.

## Sorunlar ve sınırlar

- Ses kalitesi, telaffuz ve görüntüyle eşleşme dinlenmedi ya da izlenmedi.
- Chatterbox yavaşlığının kesin nedeni doğrulanmadı (bkz. 3).
- Eşzamanlı ölçümde olay tespitinin kendi gecikmesi dahil değil (tespit hattı gerçek zamandan yaklaşık 7 kat yavaş).
- Örneklemler küçük: zamanlama hatası için geliştirmede n=18, doğrulamada n=3.
- `-Etiket` verilmezse `run_demo.ps1` OLCUM_16 çıktılarının üstüne yazar.
- Hizalamada ara dosya adı iki kez sonek alıyor (`..._piper_hizali_hizali.json`); işleyişi etkilemiyor.
- `zamanlama/` klasörü 53 MB; wav ve mp4 dosyaları ignore'da, yalnız JSON ve txt commit'leniyor.
