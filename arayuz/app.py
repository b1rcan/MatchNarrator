"""Futbol AI tez prototipi - Streamlit arayuzu.
Calistirma: .venv\\Scripts\\python.exe -m streamlit run arayuz/app.py
"""
from pathlib import Path

import streamlit as st

AD = Path(__file__).resolve().parent
st.set_page_config(page_title="Futbol AI - Anlatimli Analiz", layout="wide")

sayfalar = [
    st.Page(str(AD / "sayfalar" / "izleme.py"), title="Anlatimli Izleme", url_path="izleme", default=True),
    st.Page(str(AD / "sayfalar" / "olaylar.py"), title="Olaylar", url_path="olaylar"),
    st.Page(str(AD / "sayfalar" / "olcumler.py"), title="Olcumler", url_path="olcumler"),
]
st.navigation(sayfalar).run()
