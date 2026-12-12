"""Anlatimli Izleme sayfasi: parametreler, arka planda demo uretimi (ilerleme/iptal), altyazili oynatma."""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import streamlit as st

import ortak
import uretim

ortak.varsayilanlar()
st.title("Anlatimli Izleme")

ZAMANLAMA = {
    "olayonce": "Olay-önce (canlı uyumlu)",
    "hizali": "Hizalı (yalnız sonradan üretim)",
}

# ---------------- Yan panel: uretim parametreleri ----------------
with st.sidebar:
    st.subheader("Demo uret")
    bas = st.number_input("Bas (sn)", min_value=0.0, step=5.0, key="bas")
    bit = st.number_input("Bit (sn)", min_value=1.0, step=5.0, key="bit")
    backend = st.selectbox("TTS arka ucu", ["piper", "chatterbox"], key="backend")
    mod = st.selectbox("Anlatim modu", ["sablon", "korumali"], key="mod")
    model = st.selectbox("Model (korumali mod)", ["gemma3:4b", "qwen3.5:4b", "llama3.1:8b"],
                         disabled=(mod != "korumali"), key="model")
    zamanlama = st.radio("Zamanlama modu", list(ZAMANLAMA), format_func=ZAMANLAMA.get, key="zamanlama")
    if zamanlama == "hizali":
        pay = st.number_input("Pay (sn)", min_value=-2.0, max_value=3.0, step=0.1, key="pay")
        st.caption("Uyarı: hizalı modda cümle olaydan ÖNCE konuşur; canlı yayında kullanılamaz.")
    else:
        pay = None
        st.caption("Olay-önce şablonlar (v3): cümle olay kelimesiyle başlar, olaydan sonra konuşulur.")
    calisan = uretim.calisiyor_mu(uretim.aktif())
    uret = st.button("Uret", type="primary", key="uret", disabled=calisan)
    if calisan:
        st.caption("Bir üretim çalışıyor; bitince yeni üretim başlatılabilir.")
    if backend == "chatterbox":
        st.caption("Chatterbox GPU kullanir; model yukleme ~1-3 dk surebilir. Uretim arka planda calisir.")

if uret:
    if bit <= bas:
        st.error("Bit degeri Bas degerinden buyuk olmali.")
    else:
        etiket = f"ui_{zamanlama}_" + datetime.now().strftime("%Y%m%d_%H%M%S")
        cikti = f"demo_{backend}_{etiket}.mp4"
        istek = [("Backend", backend), ("Bas", bas), ("Bit", bit), ("Mod", mod)]
        if mod == "korumali":
            istek.append(("Model", model))
        istek += [("Etiket", etiket), ("Cikti", cikti)]
        if zamanlama == "olayonce":
            istek += [("Sablon", "v3"), ("Hizalama", "baslangic")]
        else:
            istek += [("Sablon", "v2"), ("Hizalama", "anahtar"), ("Pay", pay)]
        i, hata, atlanan = uretim.baslat(istek, etiket, cikti)
        if hata:
            st.error(hata)
        else:
            st.session_state["izleme_uretim_etiket"] = etiket
            if atlanan:
                st.warning("run_demo.ps1 su parametreleri desteklemiyor, gonderilmedi: " + ", ".join(atlanan)
                           + (" — olay-önce (v3) şablon KULLANILAMADI, betiğin varsayılanı (v2) kullanılır."
                              if "Sablon" in atlanan and zamanlama == "olayonce" else ""))
            st.rerun()


# ---------------- Uretim durumu (arka planda; fragment 2 sn'de bir yenilenir) ----------------
@st.fragment(run_every=2)
def uretim_paneli():
    i = uretim.aktif()
    if i is None:
        return
    calisiyor, kod, adim, toplam, son, gecen = uretim.durum(i)
    with st.container(border=True):
        st.markdown(f"**Uretim:** `{i['etiket']}` — {'calisiyor' if calisiyor else 'bitti'} ({gecen:.0f} sn)")
        if i["atlanan"]:
            st.caption("Gonderilmeyen parametreler: " + ", ".join(i["atlanan"]))
        oran = (adim / toplam) if toplam else 0.0
        if not calisiyor and kod == 0:
            oran = 1.0
        st.progress(min(max(oran, 0.0), 1.0), text=f"Adim {adim}/{toplam or '?'}")
        st.code("\n".join(son) or "(henuz cikti yok)", language="text")
        st.caption("Komut: run_demo.ps1 " + " ".join(i["komut"][6:]))
        if calisiyor:
            if st.button("Iptal", key="iptal"):
                ok, mesaj = uretim.iptal()
                (st.warning if ok else st.error)(mesaj + (" Yarim kalmis cikti dosyalari (tts_cikti_*, cizelge, mp4) "
                                                          "diskte kalabilir." if ok else ""))
                st.rerun(scope="app")
        else:
            if i["iptal"]:
                st.warning("Uretim iptal edildi. Yarim kalmis cikti dosyalari diskte kalabilir.")
            elif kod == 0:
                st.success(f"Uretim tamamlandi (cikis kodu 0): {i['cikti']}")
            else:
                st.error(f"run_demo.ps1 hata ile bitti (cikis kodu {kod}). Yukaridaki log'a bakin.")
            oturum = st.session_state.get("_oturum_kimligi")
            if oturum not in i["bildirilen_oturumlar"]:          # her oturumda bir kez tam yenileme
                i["bildirilen_oturumlar"].add(oturum)
                if kod == 0 and not i["iptal"]:
                    yeni = ortak.KOK / i["cikti"]
                    if yeni.exists():
                        st.session_state["izleme_demo_sec"] = yeni
                    else:
                        st.session_state["izleme_uyari"] = (f"Beklenen cikti ({i['cikti']}) bulunamadi; "
                                                            "betik farkli bir ad kullanmis olabilir.")
                st.rerun(scope="app")


uretim_paneli()

# ---------------- Ana alan: izleme ----------------
if st.session_state.get("izleme_uyari"):
    st.warning(st.session_state.pop("izleme_uyari"))
if "izleme_demo_sec" in st.session_state:                     # widget olusmadan once secimi uygula
    st.session_state["izleme_demo"] = st.session_state.pop("izleme_demo_sec")
st.subheader("Klip")
mp4 = ortak.demo_sec("izleme_demo")
if mp4 is not None:
    vtt, uyari = ortak.vtt_yolu(mp4)
    if uyari:
        st.warning(uyari)
    try:
        if vtt:                     # ifade olarak yazilirsa Streamlit "magic" donus degerini ekrana basar
            st.video(str(mp4), subtitles=vtt)
        else:
            st.video(str(mp4))
    except Exception as e:
        st.error(f"Video gosterilemedi: {e}")
    cizelge, log, uyari2 = ortak.demo_cizelge(mp4)
    if log:
        st.caption(f"Aralik: {log.get('bas')}-{log.get('bit')} sn | kabul: {log.get('kabul')} | "
                   f"atilan: {log.get('atilan')} | cizelge: {log.get('girdi')}")
    if cizelge is None:
        if uyari2 and uyari2 != uyari:
            st.warning(uyari2)
    else:
        st.subheader("Cumleler")
        kabul = set((log or {}).get("kabul_ids") or [])
        df = pd.DataFrame([{
            "t_sn": c.get("t_sn"), "metin": c.get("metin"), "kaynak": c.get("kaynak"),
            "sure_sn": c.get("sure_sn"),
            "videoda": ("evet" if c.get("id") in kabul else "hayir") if kabul else None,
        } for c in cizelge])
        st.dataframe(df, width="stretch", hide_index=True)
