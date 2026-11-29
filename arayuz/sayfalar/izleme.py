"""Anlatimli Izleme sayfasi."""
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import streamlit as st

import ortak
from ortak import KOK

st.title("Anlatimli Izleme")

# ---------------- Yan panel: uretim parametreleri ----------------
with st.sidebar:
    st.subheader("Demo uret")
    bas = st.number_input("Bas (sn)", min_value=0.0, value=60.0, step=5.0, key="bas")
    bit = st.number_input("Bit (sn)", min_value=1.0, value=180.0, step=5.0, key="bit")
    backend = st.selectbox("TTS arka ucu", ["piper", "chatterbox"], key="backend")
    mod = st.selectbox("Anlatim modu", ["sablon", "korumali"], key="mod")
    model = st.selectbox("Model (korumali mod)", ["gemma3:4b", "qwen3.5:4b", "llama3.1:8b"],
                         disabled=(mod != "korumali"), key="model")
    hizalama = st.selectbox("Hizalama", ["baslangic", "anahtar"], key="hizalama")
    pay = st.number_input("Pay (sn)", min_value=0.0, value=0.0, step=0.1,
                          disabled=(hizalama != "anahtar"), key="pay")
    uret = st.button("Uret", type="primary", key="uret")
    if backend == "chatterbox":
        st.caption("Chatterbox GPU kullanir; model yukleme ~150 sn surebilir.")


def desteklenen_parametreler():
    p = KOK / "run_demo.ps1"
    if not p.exists():
        return None
    metin = p.read_text(encoding="utf-8-sig", errors="replace")
    m = re.search(r"param\s*\((.*?)^\)", metin, re.S | re.I | re.M)
    blok = m.group(1) if m else ""
    return set(x.lower() for x in re.findall(r"\$([A-Za-z]+)", blok))


if uret:
    if bit <= bas:
        st.error("Bit degeri Bas degerinden buyuk olmali.")
    elif not (KOK / "run_demo.ps1").exists():
        st.error("run_demo.ps1 bulunamadi; demo uretilemez.")
    else:
        etiket = "ui_" + datetime.now().strftime("%Y%m%d_%H%M")
        desteklenen = desteklenen_parametreler() or set()
        istek = [("Backend", backend), ("Bas", bas), ("Bit", bit), ("Mod", mod)]
        if mod == "korumali":
            istek.append(("Model", model))
        istek += [("Etiket", etiket), ("Hizalama", hizalama)]
        if hizalama == "anahtar":
            istek.append(("Pay", pay))
        komut = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(KOK / "run_demo.ps1")]
        atlanan = []
        for ad, deger in istek:
            if ad.lower() in desteklenen:
                komut += [f"-{ad}", str(deger)]
            else:
                atlanan.append(ad)
        if atlanan:
            st.warning("run_demo.ps1 su parametreleri henuz desteklemiyor, gonderilmedi: " + ", ".join(atlanan))
        st.caption("Komut: " + " ".join(komut[5:]))
        alan = st.empty()
        satirlar = []
        try:
            with st.spinner("run_demo.ps1 calisiyor..."):
                proc = subprocess.Popen(komut, cwd=str(KOK), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        text=True, encoding="utf-8", errors="replace")
                for satir in proc.stdout:
                    satirlar.append(satir.rstrip())
                    alan.code("\n".join(satirlar[-40:]), language="text")
                kod = proc.wait()
            if kod != 0:
                st.error(f"run_demo.ps1 hata ile bitti (cikis kodu {kod}). Yukaridaki log'a bakin.")
            else:
                st.success("Uretim tamamlandi.")
                yeni = [p for p in ortak.demo_listesi() if etiket in p.name]
                if yeni:
                    st.session_state["izleme_demo"] = yeni[0]
                else:
                    st.warning(f"Beklenen cikti ('{etiket}' iceren demo_*.mp4) bulunamadi; "
                               "betik farkli bir ad kullanmis olabilir. Listeyi kontrol edin.")
        except Exception as e:
            st.error(f"Betik baslatilamadi: {e}")

# ---------------- Ana alan: izleme ----------------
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
