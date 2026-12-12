"""Analiz ciktisi ve topa sahip olma: herhangi bir analiz.py cikti klasorunu secip olaylar, video ve sahiplik.
Salt okunur: secilen klasore hicbir sey yazilmaz (ham aralik kesiti arayuz_calisma/kesitler/ altina gider)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import streamlit as st  # noqa: E402

import ortak  # noqa: E402
import sonuc_ui  # noqa: E402
import yollar  # noqa: E402

ortak.varsayilanlar()
st.title("Analiz ciktisi ve topa sahip olma")

klasorler = sonuc_ui.cikti_klasorleri()


def _ad(p):
    p = Path(p)
    for kok in yollar.kokler_salt_okunur():
        try:
            return f"{p.relative_to(kok)}  ({kok.name})"
        except ValueError:
            continue
    return str(p)


secenek = ["(yol gir)"] + klasorler
if st.session_state.get("sh_klasor") not in secenek:
    st.session_state.pop("sh_klasor", None)
secim = st.selectbox("Cikti klasoru (possession.csv + meta.json iceren)", secenek,
                     index=1 if klasorler else 0, format_func=lambda p: p if isinstance(p, str) else _ad(p),
                     key="sh_klasor")
if isinstance(secim, str):
    yol = st.text_input("Klasor yolu", key="sh_yol").strip().strip('"')
    klasor = Path(yol) if yol else None
else:
    klasor = secim
st.caption("Aranan yerler: " + ", ".join(f"`{k}`" for k in yollar.kokler_salt_okunur())
           + " (1-2 seviye) ve arayuz analiz isleri. Ek kok icin FUTBOL_ANA_REPO / FUTBOL_HAT_KOKU.")

if klasor is None:
    st.info("Bir cikti klasoru secin ya da yolunu girin.")
    st.stop()
if not klasor.is_dir():
    st.error(f"Klasor bulunamadi: {klasor}")
    st.stop()

bolum = st.radio("Gosterilecek", ["Topa sahip olma", "Olaylar + video + sahiplik"], horizontal=True, key="sh_bolum")
if bolum == "Topa sahip olma":
    sonuc_ui.sahiplik_bolumu(klasor, "sh")
else:
    sonuc_ui.sonuc_goster(klasor, "sh")
