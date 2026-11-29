# Arayuz ekranlari - UML kaynak listesi

Calistirma: `.venv\Scripts\python.exe -m streamlit run arayuz/app.py --server.headless true --server.port 8501`
Giris: `arayuz/app.py` (st.navigation, 3 sayfa) -> `arayuz/sayfalar/{izleme,olaylar,olcumler}.py`; ortak yardimcilar `arayuz/ortak.py` (JSON okuma, demo-cizelge eslestirme, VTT). Proje koku `Path(__file__).resolve().parents[1]`.

## 1. Anlatimli Izleme (`sayfalar/izleme.py`)
Girdiler (yan panel):
- Bas (sn): number_input, varsayilan 60
- Bit (sn): number_input, varsayilan 180
- TTS arka ucu: selectbox {piper, chatterbox}, varsayilan piper
- Anlatim modu: selectbox {sablon, korumali}, varsayilan sablon
- Model: selectbox {gemma3:4b, qwen3.5:4b, llama3.1:8b}, varsayilan gemma3:4b (yalniz korumali modda aktif)
- Hizalama: selectbox {baslangic, anahtar}, varsayilan baslangic
- Pay (sn): number_input, varsayilan 0.0 (yalniz hizalama=anahtar iken aktif)
- Uret: button
- Demo klibi: selectbox (ana alan; demo_*.mp4, en yeni ustte)

Cikti/bilesenler: canli log (st.empty + st.code, son 40 satir), basari/hata mesaji (cikis kodu != 0 -> st.error), st.video(mp4, subtitles=vtt), aralik/kabul/atilan ozet satiri, cumle tablosu (t_sn, metin, kaynak, sure_sn, videoda).

Tetikledigi betik (Uret): `powershell -NoProfile -ExecutionPolicy Bypass -File run_demo.ps1 -Backend <b> -Bas <n> -Bit <n> -Mod <m> [-Model <x>] -Etiket ui_YYYYMMDD_HHMM -Hizalama <h> [-Pay <p>]` (subprocess.Popen, stdout canli). Model yalniz korumali modda, Pay yalniz anahtar hizalamada gonderilir; run_demo.ps1'in param() blogunda olmayan parametreler otomatik atlanir ve uyari verilir. run_demo.ps1 icinde spiker_akis.py, tts_uret.py, video_birlestir.py calisir (arayuz dogrudan cagirmaz).

Okur: `demo_*.mp4`, `demo_*.vtt` (varsa), `video_birlestir_*_log.json` (cikti -> girdi, bas, bit, kabul_ids), `anlatim_zaman_cizelgesi_<backend>[_etiket].json`, `run_demo.ps1` (param blogu).
Yazar: `%TEMP%\ui_<demo>.vtt` (vtt yoksa gecici; `altyazi.cizelge_to_vtt` varsa o, yoksa ortak.kendi_vtt). Proje dosyalarina dogrudan yazmaz (yazimi run_demo.ps1 yapar).

## 2. Olaylar (`sayfalar/olaylar.py`)
Girdiler: Demo klibi selectbox (varsayilan en yeni); Tip multiselect (varsayilan hepsi); Takim multiselect (varsayilan hepsi); tablo satir secimi (st.dataframe on_select="rerun", single-row).
Cikti: olay tablosu (id, zaman_sn, zaman, tip, takim, pas_mesafesi_m, bolge baslangic -> bitis, anlatan_cumle, kaynak [sablon/llm/geri donus/-]); secili olay basligi + cumle; st.video(klip, subtitles, start_time = zaman_sn - bas) klip olayi kapsiyorsa, kapsamiyorsa st.info ile zaman damgasi (kaynak video oynatilmaz).
Betik tetiklemez.
Okur: `olaylar_zengin.json`, `config_takimlar.json`, secili demonun `video_birlestir_*_log.json` + cizelge (kaynak_olay_ids eslemesi), `demo_*.mp4`/`.vtt`. Yazmaz.

## 3. Olcumler (`sayfalar/olcumler.py`)
Girdi yok (salt okunur). Bilesenler: F1 tablosu, TTS gecikme tablosu, kapsama tablosu, kabul/atilan tablosu; dosya yoksa st.info "Olcum bulunamadi".
Betik tetiklemez.
Okur: `olcum_ozet.json` (F1; OLCUM_09 / OLCUM_11 kaynakli), `tts_uret_*_log.json`, `piper_olcum.json`, `tts_olcum.json`, `anlatim_zaman_cizelgesi*_ozet.json`, `video_birlestir_*_log.json`. Yazmaz.
