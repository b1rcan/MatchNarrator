"""Analiz cikti klasoru icin Streamlit bilesenleri: oynatici, olay tablosu, topa sahip olma bolumu.

Oynatici secimi:
  - <cikti>/anlatim/anlatimli.mp4 varsa o (yaninda anlatimli.vtt varsa altyazi olarak da verilir).
  - Yoksa ham aralik: kaynak videodan ffmpeg ile kesit (arayuz_calisma/kesitler/ altina, 720p H.264, bir kez).
    st.video(kaynak, start_time, end_time) KULLANILMADI: Streamlit yerel dosyayi bellege okuyup sunar; kaynak mac
    videosu ~1,8 GB oldugu icin her goruntulemede tum dosya bellege alinirdi.
Bu modul cikti klasorune HICBIR SEY yazmaz (ornek klasorler salt okunur kullanilabilir).
"""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import sahiplik
import yollar

RENK = {"A": "#257de0", "B": "#f47230", "sahipsiz": "#b4b4b4", "takimsiz": "#6b6b6b"}


def meta_oku(cikti):
    try:
        return json.loads((Path(cikti) / "meta.json").read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def aralik(meta):
    fps = float(meta.get("fps") or 25.0)
    return int(meta["start_frame"]) / fps, int(meta["end_frame"]) / fps


def sn_metin(s):
    s = float(s)
    return f"{int(s // 60)}:{s % 60:04.1f}"


# ------------------------------------------------------------------ oynatici
def kesit_yolu(video, bas, bit):
    v = Path(video)
    try:
        imza = f"{v.resolve()}|{v.stat().st_size}|{v.stat().st_mtime}|{bas:.3f}|{bit:.3f}"
    except OSError:
        imza = f"{v}|{bas:.3f}|{bit:.3f}"
    h = hashlib.sha1(imza.encode("utf-8")).hexdigest()[:10]
    return yollar.KESITLER / f"{v.stem}_{int(bas)}_{int(bit)}_{h}.mp4"


def kesit_uret(video, bas, bit):
    """(yol|None, hata|None). ffmpeg: dogru kesim icin yeniden kodlama (-ss girdiden once, hizli arama)."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None, "ffmpeg PATH'te bulunamadi; ham aralik kesiti uretilemiyor."
    hedef = kesit_yolu(video, bas, bit)
    if hedef.exists():
        return hedef, None
    hedef.parent.mkdir(parents=True, exist_ok=True)
    gecici = hedef.with_suffix(".tmp.mp4")
    komut = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{bas:.3f}", "-to", f"{bit:.3f}",
             "-i", str(video), "-vf", "scale=-2:720", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(gecici)]
    try:
        r = subprocess.run(komut, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as e:
        return None, f"ffmpeg calistirilamadi: {e}"
    if r.returncode != 0 or not gecici.exists():
        gecici.unlink(missing_ok=True)
        return None, f"ffmpeg hata verdi: {(r.stderr or '').strip()[-500:]}"
    gecici.replace(hedef)
    return hedef, None


def oynatici(cikti, meta, anahtar, baslangic_sn=None):
    """Anlatimli video varsa onu, yoksa ham aralik kesitini oynatir. baslangic_sn: video saniyesi (olay)."""
    cikti = Path(cikti)
    bas, bit = aralik(meta)
    anl = cikti / "anlatim" / "anlatimli.mp4"
    ofset = 0
    if baslangic_sn is not None:
        ofset = int(max(0.0, float(baslangic_sn) - bas))
    if anl.exists():
        bilgi = ""
        try:
            b = json.loads((anl.parent / "anlatim_bilgi.json").read_text(encoding="utf-8-sig"))
            bilgi = (f" | mod {b.get('mod')} {b.get('model') or ''} | cumle {b.get('cumle')}, videoya giren "
                     f"{b.get('videoya_giren_cumle')}, atilan {b.get('atilan_cumle')}")
        except Exception:
            pass
        st.caption(f"Anlatimli video: {anl}{bilgi}")
        vtt = anl.with_suffix(".vtt")             # altyazi videoya gomulu degil de yan dosyaysa
        try:
            if vtt.exists():
                st.video(str(anl), subtitles=str(vtt), start_time=ofset)
            else:
                st.video(str(anl), start_time=ofset)
        except Exception as e:
            st.error(f"Video gosterilemedi: {e}")
        return
    video = Path(str(meta.get("video") or ""))
    st.caption("Anlatimli video yok (`anlatim/anlatimli.mp4`); ham aralik gosteriliyor "
               f"({sn_metin(bas)}-{sn_metin(bit)}, kaynak: {video.name or '?'}).")
    if not video.is_file():
        st.info(f"Kaynak video bulunamadi: {video}")
        return
    hedef = kesit_yolu(video, bas, bit)
    if not hedef.exists():
        if not st.button("Ham aralik kesitini hazirla (ffmpeg, 720p)", key=f"{anahtar}_kesit"):
            st.caption(f"Kesit {yollar.KESITLER} altina bir kez yazilir; {bit - bas:.0f} sn icin birkac on saniye surebilir.")
            return
        with st.spinner("ffmpeg kesit uretiyor..."):
            hedef, hata = kesit_uret(video, bas, bit)
        if hata:
            st.error(hata)
            return
    try:
        st.video(str(hedef), start_time=ofset)
    except Exception as e:
        st.error(f"Video gosterilemedi: {e}")


# ------------------------------------------------------------------ olay tablosu
@st.cache_data(show_spinner=False)
def _csv(yol, mtime):
    return pd.read_csv(yol)


def olaylar_oku(cikti):
    p = Path(cikti) / "olaylar.csv"
    if not p.exists():
        return None, "olaylar.csv yok."
    try:
        return _csv(str(p), p.stat().st_mtime), None
    except Exception as e:
        return None, f"olaylar.csv okunamadi: {e}"


def olay_tablosu(cikti, anahtar, adlar=None):
    """Olay tablosunu gosterir; secili satirin video saniyesini (ya da None) dondurur."""
    df, hata = olaylar_oku(cikti)
    if hata:
        st.warning(hata)
        return None
    if df.empty:
        st.info("Bu aralikta olay bulunmadi (olaylar.csv bos).")
        return None
    goster = df.copy()
    if adlar:
        for s in ("kimden_takim", "kime_takim"):
            if s in goster.columns:
                goster[s] = goster[s].map(lambda t: f"{t} ({adlar.get(t, t)})" if isinstance(t, str) else t)
    sayim = df["tip"].value_counts().to_dict() if "tip" in df.columns else {}
    st.caption(f"{len(df)} olay: " + ", ".join(f"{k} {v}" for k, v in sayim.items())
               + ". Videoda o ana gitmek icin bir satir secin.")
    secim = st.dataframe(goster, width="stretch", hide_index=True, on_select="rerun",
                         selection_mode="single-row", key=f"{anahtar}_olaylar")
    satir = [r for r in (secim.selection.rows if secim is not None else []) if 0 <= r < len(df)]
    if satir and "sec" in df.columns:
        return float(df.iloc[satir[0]]["sec"])
    return None


# ------------------------------------------------------------------ topa sahip olma
@st.cache_data(show_spinner=False)
def _sahiplik_veri(klasor, imza):
    veri, hata = sahiplik.klasor_oku(klasor)
    if hata:
        return None, hata
    m = veri["meta"]
    oz = sahiplik.sahiplik_ozeti(veri["possession"], veri["teams"], m["start_frame"], m["end_frame"])
    return {"meta": m, "ozet": oz, "teams_kaynak": veri["teams_kaynak"],
            "possession": veri["possession"], "teams": veri["teams"]}, None


def _imza(klasor):
    k = Path(klasor)
    return tuple((p.name, p.stat().st_mtime) for p in (k / "possession.csv", k / "teams.csv", k / "meta.json")
                 if p.exists())


def sahiplik_bolumu(cikti, anahtar):
    st.subheader("Topa sahip olma")
    veri, hata = _sahiplik_veri(str(cikti), _imza(cikti))
    if hata:
        st.warning(f"Sahiplik hesaplanamadi: {hata}")
        return
    m, oz = veri["meta"], veri["ozet"]
    adlar = sahiplik.takim_adlari(cikti, yollar.kokler_salt_okunur())
    fps = float(m["fps"])
    ad = {"A": f"A ({adlar['A']})", "B": f"B ({adlar['B']})", "sahipsiz": "sahipsiz", "takimsiz": "takimsiz"}

    st.markdown(
        f"**Tanim.** Aralik {oz['toplam_kare']} kare (meta.json: `end_frame - start_frame`, {fps:g} fps). "
        "Bir kare, `possession.csv`'de o karede topa sahip iz varsa ve izin takimi "
        f"(`{veri['teams_kaynak']}`: 0 = A, 1 = B) biliniyorsa o takimin karesidir. "
        "`possession.csv`'de satiri olmayan kare **sahipsiz** sayilir (top kimsede degil, havada ya da gorulmedi). "
        "**Sahiplik yuzdesi yalniz sahipli karelerden** hesaplanir: A / (A + B); sahipsiz kareler pay disidir ve "
        "asagida ayrica gosterilir.")
    if oz["sahipli_kare"] == 0:
        st.info("Bu aralikta hicbir karede top bir oyuncuda degil; sahiplik yuzdesi tanimsiz.")
        return
    c = st.columns(4)
    c[0].metric(ad["A"], f"%{oz['yuzde_sahipli']['A']:.1f}", help=f"{oz['A_kare']} kare")
    c[1].metric(ad["B"], f"%{oz['yuzde_sahipli']['B']:.1f}", help=f"{oz['B_kare']} kare")
    c[2].metric("Sahipli kare", f"%{100 * oz['sahipli_kare'] / oz['toplam_kare']:.1f}",
                help=f"{oz['sahipli_kare']} / {oz['toplam_kare']} kare")
    c[3].metric("Sahipsiz kare", f"%{oz['yuzde_tum']['sahipsiz']:.1f}", help=f"{oz['sahipsiz_kare']} kare")

    # 1) cubuk: ust satir sahipli karelerde A/B (toplam 100), alt satir tum kareler (A/B/sahipsiz[/takimsiz])
    satirlar = [{"olcek": "Sahipli karelerde", "grup": g, "ad": ad[g], "yuzde": oz["yuzde_sahipli"][g],
                 "kare": oz[f"{g}_kare"]} for g in ("A", "B")]
    gruplar = ["A", "B", "sahipsiz"] + (["takimsiz"] if oz["takimsiz_kare"] else [])
    satirlar += [{"olcek": "Tum karelerde", "grup": g, "ad": ad[g], "yuzde": oz["yuzde_tum"][g],
                  "kare": oz[f"{g}_kare"]} for g in gruplar]
    df = pd.DataFrame(satirlar)
    df["sira"] = df["grup"].map({"A": 0, "B": 1, "sahipsiz": 2, "takimsiz": 3})
    renk = alt.Scale(domain=[ad[g] for g in gruplar], range=[RENK[g] for g in gruplar])
    cubuk = alt.Chart(df).mark_bar(stroke="white", strokeWidth=2, size=26).encode(
        x=alt.X("yuzde:Q", stack="zero", title="%", scale=alt.Scale(domain=[0, 100])),
        y=alt.Y("olcek:N", title=None, sort=["Sahipli karelerde", "Tum karelerde"]),
        color=alt.Color("ad:N", scale=renk, title=None, legend=alt.Legend(orient="top")),
        order=alt.Order("sira:Q"),
        tooltip=[alt.Tooltip("olcek:N", title="olcek"), alt.Tooltip("ad:N", title="grup"),
                 alt.Tooltip("yuzde:Q", title="%", format=".1f"), alt.Tooltip("kare:Q", title="kare")],
    ).properties(height=110, title="Topa sahip olma payi (%)")
    st.altair_chart(cubuk, width="stretch")

    # 2) zaman grafigi: kayan pencerede A payi (sahipli karelerde); B = 100 - A
    bas_sn, bit_sn = aralik(m)
    sure = bit_sn - bas_sn
    vars_pencere = min(30, max(2, int(sure // 6) or 2))
    pencere = st.slider("Kayan pencere (sn)", min_value=2, max_value=int(max(4, min(120, sure))),
                        value=int(min(vars_pencere, max(4, min(120, sure)))), key=f"{anahtar}_pencere")
    zs = sahiplik.zaman_serisi(veri["possession"], veri["teams"], m["start_frame"], m["end_frame"], fps,
                               pencere_sn=float(pencere), adim_sn=1.0)
    uzun = zs.melt(id_vars=["t_sn", "sahipli_oran"], value_vars=["A_pay", "B_pay"], var_name="grup",
                   value_name="pay")
    uzun["grup"] = uzun["grup"].str[0]
    uzun["sira"] = uzun["grup"].map({"A": 0, "B": 1})
    uzun["ad"] = uzun["grup"].map(ad)
    uzun["zaman"] = uzun["t_sn"].map(sn_metin)
    renk2 = alt.Scale(domain=[ad["A"], ad["B"]], range=[RENK["A"], RENK["B"]])
    alan = alt.Chart(uzun.dropna(subset=["pay"])).mark_area(opacity=0.85, interpolate="step-after").encode(
        x=alt.X("t_sn:Q", title="video saniyesi", scale=alt.Scale(domain=[bas_sn, bit_sn])),
        y=alt.Y("pay:Q", stack="zero", title="sahipli karelerde pay (%)", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("ad:N", scale=renk2, title=None, legend=alt.Legend(orient="top")),
        order=alt.Order("sira:Q"),
        tooltip=[alt.Tooltip("zaman:N", title="zaman"), alt.Tooltip("ad:N", title="takim"),
                 alt.Tooltip("pay:Q", title="pay %", format=".1f"),
                 alt.Tooltip("sahipli_oran:Q", title="penceredeki sahipli kare %", format=".0f")],
    ).properties(height=220, title=f"Topa sahip olma payi, {pencere} sn kayan pencere")
    sahipli = alt.Chart(zs).mark_line(color="#666666", strokeWidth=1.5, strokeDash=[4, 3]).encode(
        x=alt.X("t_sn:Q", title="video saniyesi", scale=alt.Scale(domain=[bas_sn, bit_sn])),
        y=alt.Y("sahipli_oran:Q", title="penceredeki sahipli kare (%)", scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip("t_sn:Q", title="sn", format=".0f"),
                 alt.Tooltip("sahipli_oran:Q", title="sahipli kare %", format=".0f")],
    ).properties(height=110, title="Penceredeki sahipli kare orani (%)")
    st.altair_chart(alan, width="stretch")
    st.altair_chart(sahipli, width="stretch")
    st.caption("Ust grafik: her saniye, merkezli pencere icindeki sahipli karelerde A ve B payi (toplam 100). "
               "Pencerede hic sahipli kare yoksa o saniye ust grafikte atlanir (alan komsu noktalari birlestirir; alt grafikte %0 gorunur). Alt grafik: ayni penceredeki karelerin yuzde "
               "kacinda top bir oyuncuda; dusukse ustteki pay az kareye dayanir.")
    with st.expander("Kare sayilari (tablo)"):
        st.dataframe(pd.DataFrame([
            {"grup": ad[g], "kare": oz[f"{g}_kare"], "tum karelerde %": round(oz["yuzde_tum"][g], 2),
             "sahipli karelerde %": (round(oz["yuzde_sahipli"][g], 2) if g in ("A", "B") else None)}
            for g in ("A", "B", "sahipsiz", "takimsiz")] + [
            {"grup": "toplam", "kare": oz["toplam_kare"], "tum karelerde %": 100.0, "sahipli karelerde %": 100.0}]),
            hide_index=True, width="stretch")
        if oz["aralik_disi_satir"] or oz["yinelenen_kare"]:
            st.warning(f"possession.csv: aralik disi {oz['aralik_disi_satir']} satir, yinelenen kare "
                       f"{oz['yinelenen_kare']} (hesaba katilmadi / ilki alindi).")


# ------------------------------------------------------------------ hepsi
def sonuc_goster(cikti, anahtar):
    cikti = Path(cikti)
    meta = meta_oku(cikti)
    if meta is None or "start_frame" not in meta:
        st.warning(f"{cikti} icinde gecerli meta.json yok; sonuc gosterilemiyor.")
        return
    bas, bit = aralik(meta)
    adlar = sahiplik.takim_adlari(cikti, yollar.kokler_salt_okunur())
    st.caption(f"Cikti: `{cikti}` | aralik {bas:g}-{bit:g} sn ({sn_metin(bas)}-{sn_metin(bit)}) | "
               f"A = {adlar['A']}, B = {adlar['B']}")
    st.subheader("Olaylar")
    secili = olay_tablosu(cikti, anahtar, adlar)
    st.subheader("Video")
    if secili is not None:
        st.caption(f"Secili olay: {sn_metin(secili)} (video {secili:g} sn)")
    oynatici(cikti, meta, anahtar, baslangic_sn=secili)
    sahiplik_bolumu(cikti, anahtar)


def cikti_klasorleri():
    """possession.csv + meta.json iceren klasorler: once arayuz isleri, sonra kokler altinda 1-2 seviye."""
    sonuc = []
    if yollar.ANALIZ_DIZINI.is_dir():
        sonuc += sorted((p.parent for p in yollar.ANALIZ_DIZINI.glob("*/cikti/possession.csv")), reverse=True)
    for kok in yollar.kokler_salt_okunur():
        for desen in ("*/possession.csv", "*/*/possession.csv"):
            for p in sorted(kok.glob(desen)):
                if (p.parent / "meta.json").exists() and ".venv" not in p.parts and "arayuz_calisma" not in p.parts:
                    sonuc.append(p.parent)
    return yollar.tekrarsiz(sonuc)
