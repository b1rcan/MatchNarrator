"""Futbol AI tez prototipi - Streamlit arayuzu.
Calistirma: .venv\\Scripts\\python.exe -m streamlit run arayuz/app.py
"""
import sys
from pathlib import Path

import streamlit as st

AD = Path(__file__).resolve().parent
sys.path.insert(0, str(AD))
st.set_page_config(page_title="Futbol AI - Anlatimli Analiz", layout="wide")

import ortak  # noqa: E402

ortak.varsayilanlar()        # dogrudan /olaylar ya da /olcumler ile acilista da oturum varsayilanlari hazir

sayfalar = [
    st.Page(str(AD / "sayfalar" / "izleme.py"), title="Anlatimli Izleme", url_path="izleme", default=True),
    st.Page(str(AD / "sayfalar" / "olaylar.py"), title="Olaylar", url_path="olaylar"),
    st.Page(str(AD / "sayfalar" / "olcumler.py"), title="Olcumler", url_path="olcumler"),
    st.Page(str(AD / "sayfalar" / "analiz.py"), title="Video yukle ve analiz et", url_path="analiz"),
    st.Page(str(AD / "sayfalar" / "sahiplik.py"), title="Analiz ciktisi ve sahiplik", url_path="sahiplik"),
]
st.navigation(sayfalar).run()
