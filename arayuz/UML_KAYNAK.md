# Arayuz ekranlari - UML kaynak listesi

Calistirma: `.venv\Scripts\python.exe -m streamlit run arayuz/app.py --server.headless true --server.port 8501`
Giris: `arayuz/app.py` (st.navigation, 5 sayfa) -> `arayuz/sayfalar/{izleme,olaylar,olcumler,analiz,sahiplik}.py`; ortak yardimcilar `arayuz/ortak.py` (JSON okuma, demo-cizelge eslestirme, VTT). Proje koku `Path(__file__).resolve().parents[1]`.

## 1. Anlatimli Izleme (`sayfalar/izleme.py`, arka plan sureci `uretim.py`)
Girdiler (yan panel; varsayilanlar `ortak.VARSAYILAN`, her sayfada `ortak.varsayilanlar()` ile session_state'e yazilir):
- Bas (sn): number_input, varsayilan 60
- Bit (sn): number_input, varsayilan 180
- TTS arka ucu: selectbox {piper, chatterbox}, varsayilan piper
- Anlatim modu: selectbox {sablon, korumali}, varsayilan sablon
- Model: selectbox {gemma3:4b, qwen3.5:4b, llama3.1:8b}, varsayilan gemma3:4b (yalniz korumali modda aktif)
- Zamanlama modu: radio {"Olay-önce (canlı uyumlu)" = olayonce, "Hizalı (yalnız sonradan üretim)" = hizali}, varsayilan olayonce
- Pay (sn): number_input, varsayilan 0.1, aralik -2..3 (YALNIZ hizali modda gorunur; altinda "canli yayinda kullanilamaz" uyarisi)
- Uret: button (calisan uretim varken devre disi)
- Iptal: button (uretim panelinde, yalniz uretim calisirken)
- Demo klibi: selectbox (ana alan; demo_*.mp4, en yeni ustte; uretim basariyla bitince yeni klip otomatik secilir)

Cikti/bilesenler: uretim paneli (`st.fragment(run_every=2)`: etiket, durum, gecen sure, "[k/N]" log satirlarindan `st.progress`, log'un son 40 satiri, komut; bitince cikis kodu / basari / hata / iptal uyarisi), st.video(mp4, subtitles=vtt), aralik/kabul/atilan ozet satiri, cumle tablosu (t_sn, metin, kaynak, sure_sn, videoda).

Tetikledigi betik (Uret, ARKA PLANDA, sayfa bloklanmaz): `powershell -NoProfile -ExecutionPolicy Bypass -File run_demo.ps1 -Backend <b> -Bas <n> -Bit <n> -Mod <m> [-Model <x>] -Etiket ui_<olayonce|hizali>_YYYYMMDD_HHMMSS -Cikti demo_<b>_<etiket>.mp4` ve zamanlama moduna gore:
- olayonce: `-Sablon v3 -Hizalama baslangic`
- hizali: `-Sablon v2 -Hizalama anahtar -Pay <p>`

`uretim.baslat` -> subprocess.Popen, stdout+stderr -> `arayuz_calisma/<etiket>.log`. run_demo.ps1'in param() blogunda olmayan parametreler gonderilmez ve uyari verilir (-Sablon yoksa "olay-once sablon kullanilamadi" uyarisi). run_demo.ps1 icinde spiker_akis.py, tts_uret.py, (hizali modda) hizala.py, video_birlestir.py calisir.
Iptal: `uretim.iptal` -> `taskkill /PID <pid> /T /F` (powershell ve alt surecleri); "yarim cikti dosyalari kalabilir" uyarisi.
Eszamanlilik: surec kaydi `@st.cache_resource` (sunucu genelinde tek); ayni anda ikinci uretim baslatilamaz (tum sekmeler/oturumlar icin).

Okur: `demo_*.mp4`, `demo_*.vtt` (varsa), `video_birlestir_*_log.json` (cikti -> girdi, bas, bit, kabul_ids), `anlatim_zaman_cizelgesi_<backend>[_etiket].json`, `run_demo.ps1` (param blogu), `arayuz_calisma/<etiket>.log`.
Yazar: `arayuz_calisma/<etiket>.log` (uretim logu), `%TEMP%\ui_<demo>.vtt` (vtt yoksa gecici). Uretim ciktilarini run_demo.ps1 yazar.
Oturum durumu (session_state): bas, bit, backend, mod, model, zamanlama, pay, izleme_demo, izleme_demo_sec (bitince secilecek klip), izleme_uyari, izleme_uretim_etiket, _oturum_kimligi.

## 2. Olaylar (`sayfalar/olaylar.py`)
Girdiler: Demo klibi selectbox (varsayilan en yeni); Tip multiselect (varsayilan hepsi); Takim multiselect (varsayilan hepsi); tablo satir secimi (st.dataframe on_select="rerun", single-row).
Cikti: olay tablosu (id, zaman_sn, zaman, tip, takim, pas_mesafesi_m, bolge baslangic -> bitis, anlatan_cumle, kaynak [sablon/llm/geri donus/-]); secili olay basligi + cumle; st.video(klip, subtitles, start_time = zaman_sn - bas) klip olayi kapsiyorsa, kapsamiyorsa st.info ile zaman damgasi (kaynak video oynatilmaz).
Betik tetiklemez.
Okur: `olaylar_zengin.json`, `config_takimlar.json`, secili demonun `video_birlestir_*_log.json` + cizelge (kaynak_olay_ids eslemesi), `demo_*.mp4`/`.vtt`. Yazmaz.

## 3. Olcumler (`sayfalar/olcumler.py`)
Girdi yok (salt okunur). Bilesenler: F1 tablosu, TTS gecikme tablosu, kapsama tablosu, kabul/atilan tablosu; dosya yoksa st.info "Olcum bulunamadi".
Betik tetiklemez.
Okur: `olcum_ozet.json` (F1; OLCUM_09 / OLCUM_11 kaynakli), `tts_uret_*_log.json`, `piper_olcum.json`, `tts_olcum.json`, `anlatim_zaman_cizelgesi*_ozet.json`, `video_birlestir_*_log.json`. Yazmaz.

## 4. Video yukle ve analiz et (`sayfalar/analiz.py`, arka plan isi `analiz_is.py`)
Girdiler: video kaynagi radio {Klasorden sec, Dosya yukle}; Video selectbox / file_uploader; Kurulum selectbox (`olcum_setleri/kurulum_*.json`); Bas, Bit (sn; varsayilan 1200, 1210); `--eksik-kurulum` checkbox; `--anlatim` checkbox (`analiz.py --help`'te yoksa devre disi); Baslat; Iptal (durum panelinde, calisirken); sonuc icin Analiz selectbox; olay tablosu satir secimi.
Tetikledigi betik: `analiz.py` (arka planda, `arayuz_calisma/analiz/<etiket>/`). Ayrinti ve sahiplik tanimi: `ANALIZ_VE_SAHIPLIK_EKRANLARI.md`.
Okur: `analiz.py --help`, kurulum json, `<cikti>/{olaylar.csv, meta.json, possession.csv, teams.csv, analiz_bilgi.json, anlatim/anlatimli.mp4}`. Yazar: yalniz `arayuz_calisma/` altina.

## 5. Analiz ciktisi ve sahiplik (`sayfalar/sahiplik.py`)
Girdiler: cikti klasoru selectbox (possession.csv + meta.json iceren) ya da yol; Gosterilecek radio {Topa sahip olma, Olaylar + video + sahiplik}; kayan pencere kaydirgaci.
Betik tetiklemez (ham aralik kesiti icin istege bagli ffmpeg, `arayuz_calisma/kesitler/`). Secilen klasore yazmaz.
