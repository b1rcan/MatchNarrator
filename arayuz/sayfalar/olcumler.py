"""Olcumler sayfasi."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import streamlit as st

import ortak
from ortak import KOK

ortak.varsayilanlar()
st.title("Olcumler")

# ---- F1 ----
st.header("Olay tespiti F1")
d, hata = ortak.json_oku(KOK / "olcum_ozet.json")
if hata:
    if "bulunamadi" in hata:
        st.info("Olcum bulunamadi: " + hata)
    else:
        st.error(hata)
else:
    try:
        df = pd.DataFrame(d["kayitlar"])
        df["F1 (%95 GA)"] = df.apply(lambda r: f"{r['F1']:.3f} ({r['ga_alt']:.2f}-{r['ga_ust']:.2f})"
                                     if pd.notna(r["F1"]) and pd.notna(r["ga_alt"]) else None, axis=1)
        st.dataframe(df[["set", "kapsam", "surum_ayar", "TP", "FP", "FN", "precision", "recall",
                         "F1 (%95 GA)", "kaynak"]], width="stretch", hide_index=True)
        for n in d.get("notlar", []):
            st.caption(n)
    except Exception as e:
        st.error(f"olcum_ozet.json islenemedi: {e}")

# ---- TTS ----
st.header("TTS gecikme")
satirlar = []
for ad in sorted([p.name for p in KOK.glob("tts_uret_*_log.json")] + ["piper_olcum.json", "tts_olcum.json"]):
    if not (KOK / ad).exists():
        continue
    v, h = ortak.json_oku(KOK / ad)
    if h:
        st.error(h)
        continue
    if not isinstance(v, dict):
        st.error(f"{ad} beklenen bicimde degil.")
        continue
    satirlar.append({
        "dosya": ad,
        "model/arka uc": v.get("model") or v.get("backend"),
        "yukleme_sn": v.get("yukleme_sn"),
        "uretim_ort_sn": v.get("uretim_ort_sn", v.get("ort_uretim_sn_ilk_haric", v.get("ort_uretim_sn"))),
        "uretim_maks_sn": v.get("uretim_maks_sn"),
        "ilk_cumle_sn": v.get("ilk_cumle_sn"),
        "rtf_ort": v.get("rtf_ort", v.get("ort_rtf")),
        "tepe_ram_mib": v.get("tepe_ram_mib", v.get("ram_tepe_mib")),
        "gpu_tepe_mib": v.get("gpu_tepe_mib", v.get("vram_tepe_nvsmi_mib")),
    })
if satirlar:
    st.dataframe(pd.DataFrame(satirlar), width="stretch", hide_index=True)
    st.caption("Olcum dosyalarinda alan adlari farkli olabilir (ornek: ilk cumle haric ortalama); bos hucre = alan yok.")
else:
    st.info("Olcum bulunamadi: TTS log/olcum dosyasi yok.")

# ---- Kapsama ----
st.header("Kapsama ve cumle sayilari")
oz = []
for p in sorted(KOK.glob("anlatim_zaman_cizelgesi*_ozet.json")):
    v, h = ortak.json_oku(p)
    if h:
        st.error(h)
        continue
    if isinstance(v, dict):
        oz.append({"dosya": p.name, "mod": v.get("mod"), "bas": v.get("bas"), "bit": v.get("bit"),
                   "cumle_sayisi": v.get("cumle_sayisi"), "olay_sayisi": v.get("olay_sayisi"),
                   "temsil_edilen_olay": v.get("temsil_edilen_olay"), "kapsama": v.get("kapsama"),
                   "min_ara_ihlali": v.get("min_ara_ihlali"), "kaynak_dagilimi": str(v.get("kaynak_dagilimi"))})
if oz:
    st.dataframe(pd.DataFrame(oz), width="stretch", hide_index=True)
else:
    st.info("Olcum bulunamadi: anlatim_zaman_cizelgesi*_ozet.json yok.")

st.subheader("Videoya birlestirme: kabul / atilan")
vb = []
for p in sorted(KOK.glob("video_birlestir_*_log.json")):
    v, h = ortak.json_oku(p)
    if h:
        st.error(h)
        continue
    if isinstance(v, dict):
        vb.append({"dosya": p.name, "cikti": v.get("cikti"), "bas": v.get("bas"), "bit": v.get("bit"),
                   "toplam_cumle": v.get("toplam_cumle"), "kabul": v.get("kabul"), "atilan": v.get("atilan"),
                   "aralik_disi": v.get("aralik_disi"), "cikti_sure_sn": v.get("cikti_sure_sn")})
if vb:
    st.dataframe(pd.DataFrame(vb), width="stretch", hide_index=True)
else:
    st.info("Olcum bulunamadi: video_birlestir_*_log.json yok.")
