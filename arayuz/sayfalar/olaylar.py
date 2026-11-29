"""Olaylar sayfasi."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import streamlit as st

import ortak
from ortak import KOK

ortak.varsayilanlar()
st.title("Olaylar")

olaylar, hata = ortak.json_oku(KOK / "olaylar_zengin.json")
if hata:
    st.error(hata)
    st.stop()
if not isinstance(olaylar, list):
    st.error("olaylar_zengin.json beklenen bicimde (liste) degil.")
    st.stop()

takimlar = ortak.takim_adlari()


def bolge(b):
    if not isinstance(b, dict):
        return ""
    return "/".join(str(v) for v in b.values())


def kaynak_turu(k):
    k = str(k or "")
    if k.startswith("llm"):
        return "llm"
    if "geri_donus" in k:
        return "geri donus"
    if k.startswith("sablon"):
        return "sablon"
    return k


mp4 = ortak.demo_sec("olay_demo")
cizelge, log, uyari = (None, None, None)
if mp4 is not None:
    cizelge, log, uyari = ortak.demo_cizelge(mp4)
    if uyari:
        st.warning(uyari)

olay_cumle = {}
for c in cizelge or []:
    for oid in c.get("kaynak_olay_ids") or []:
        olay_cumle.setdefault(oid, c)

satirlar = []
for o in olaylar:
    try:
        kod = (o.get("kimden") or {}).get("takim")
        takim = takimlar.get(kod, (o.get("kimden") or {}).get("takim_adi") or kod or "?")
        c = olay_cumle.get(o.get("id"))
        satirlar.append({
            "id": o.get("id"), "zaman_sn": o.get("zaman_sn"), "zaman": o.get("zaman"), "tip": o.get("tip"),
            "takim": takim, "pas_mesafesi_m": o.get("mesafe_m"),
            "bolge": f"{bolge(o.get('bolge_baslangic'))} -> {bolge(o.get('bolge_bitis'))}",
            "anlatan_cumle": c["metin"] if c else "anlatilmadi",
            "kaynak": kaynak_turu(c.get("kaynak")) if c else "-",
        })
    except Exception as e:
        st.warning(f"Bir olay satiri atlandi ({o.get('id') if isinstance(o, dict) else '?'}): {e}")

df = pd.DataFrame(satirlar)
if df.empty:
    st.info("Olay bulunamadi.")
    st.stop()

c1, c2 = st.columns(2)
tum_tip = sorted(df["tip"].dropna().unique())
tum_tk = sorted(df["takim"].dropna().unique())
tipler = c1.multiselect("Tip", tum_tip, default=tum_tip, key="f_tip")
tk = c2.multiselect("Takim", tum_tk, default=tum_tk, key="f_takim")
fdf = df[df["tip"].isin(tipler) & df["takim"].isin(tk)].reset_index(drop=True)
st.caption(f"{len(fdf)} / {len(df)} olay. Videoya gitmek icin bir satir secin.")

secim = st.dataframe(fdf, width="stretch", hide_index=True, on_select="rerun",
                     selection_mode="single-row", key="olay_tablo")
secili = secim.selection.rows if secim is not None else []
secili = [r for r in secili if 0 <= r < len(fdf)]        # filtre degisince eski secim gecersiz kalabilir
if secili:
    o = fdf.iloc[secili[0]]
    zaman = float(o["zaman_sn"])
    st.subheader(f"{o['zaman']} | {o['tip']} | {o['takim']}")
    st.write(f"Anlatan cumle: {o['anlatan_cumle']}")
    if mp4 is not None and log and log.get("bas") is not None and log.get("bit") is not None \
            and float(log["bas"]) <= zaman <= float(log["bit"]):
        vtt, _ = ortak.vtt_yolu(mp4)
        st.video(str(mp4), subtitles=vtt, start_time=int(max(0, zaman - float(log["bas"]))))
        st.caption(f"Klip icinde {zaman - float(log['bas']):.1f}. sn (olay zamani {zaman} sn).")
    else:
        st.info(f"Secili demo klibi bu olayi kapsamiyor; olay zaman damgasi: {zaman} sn "
                f"({o['zaman']}). Kaynak video oynatilmaz.")
