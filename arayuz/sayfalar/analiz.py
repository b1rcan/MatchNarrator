"""Video yukle ve analiz et: analiz.py'yi arka planda calistirir (ilerleme/iptal), bitince oynatici + olaylar + sahiplik."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import streamlit as st  # noqa: E402

import analiz_is  # noqa: E402
import ortak  # noqa: E402
import sonuc_ui  # noqa: E402
import yollar  # noqa: E402

ortak.varsayilanlar()
st.session_state.setdefault("an_bas", 1200.0)
st.session_state.setdefault("an_bit", 1210.0)
st.title("Video yukle ve analiz et")
st.caption(f"analiz.py: `{analiz_is.analiz_py()}` (kok `FUTBOL_HAT_KOKU` ile degisir) | Python: `{yollar.PYTHON}` | "
           f"calisma klasoru: `{yollar.ANALIZ_DIZINI}`")
eksik_agirlik = analiz_is.eksik_agirliklar()
if not analiz_is.analiz_py().exists():
    st.error(f"analiz.py bulunamadi: {analiz_is.analiz_py()}. FUTBOL_HAT_KOKU ortam degiskeniyle analiz hattinin "
             "bulundugu klasoru verin.")
elif eksik_agirlik:
    st.warning("Analiz hatti kokunde su agirlik dosyalari yok; analiz.py buyuk olasilikla SHA denetiminde durur: "
               + ", ".join(eksik_agirlik) + ". Agirliklarin oldugu koku FUTBOL_HAT_KOKU ile verin.")

# ---------------- Girdiler ----------------
calisan = analiz_is.calisan()
with st.container(border=True):
    st.subheader("Girdiler")
    kaynak = st.radio("Video kaynagi", ["Klasorden sec", "Dosya yukle"], horizontal=True, key="an_kaynak")
    video = None
    if kaynak == "Dosya yukle":
        yuk = st.file_uploader("Video dosyasi", type=[u.lstrip(".") for u in yollar.VIDEO_UZANTI],
                               max_upload_size=2048, key="an_yukle")
        st.caption(f"Yuklenen dosya `{yollar.YUKLENEN}` altina kaydedilir (gitignore'lu). Yukleme tarayicidan bellege "
                   "alinir; tam mac videolari (GB) icin dosyayi `videolar/` klasorune koyup 'Klasorden sec' kullanin. "
                   "Not: analiz.py kurulum dosyasindaki video adiyla secilen videonun adini karsilastirir.")
        if yuk is not None:
            ad = Path(yuk.name).name
            hedef = yollar.YUKLENEN / ad
            if not (hedef.exists() and hedef.stat().st_size == yuk.size):
                yollar.YUKLENEN.mkdir(parents=True, exist_ok=True)
                gecici = hedef.with_name(hedef.name + ".yukleniyor")
                with open(gecici, "wb") as f:
                    yuk.seek(0)
                    while True:
                        parca = yuk.read(16 << 20)
                        if not parca:
                            break
                        f.write(parca)
                gecici.replace(hedef)
            video = hedef
            st.caption(f"Kaydedildi: `{hedef}` ({hedef.stat().st_size / 1e6:.1f} MB)")
    else:
        liste = analiz_is.videolar()
        if not liste:
            st.info("Video bulunamadi. Aranan klasorler: "
                    + ", ".join(f"`{d}`" for d in yollar.video_dizinleri() + [yollar.YUKLENEN])
                    + " (FUTBOL_VIDEO_DIZINI ile degistirilebilir).")
        else:
            if st.session_state.get("an_video") not in liste:
                st.session_state.pop("an_video", None)
            video = st.selectbox("Video", liste, format_func=lambda p: f"{p.name}  ({p.parent})", key="an_video")

    kurs = analiz_is.kurulumlar()
    kurulum = None
    if not kurs:
        st.error(f"Kurulum dosyasi yok: {yollar.HAT_KOKU / 'olcum_setleri'} / kurulum_*.json")
    else:
        if st.session_state.get("an_kurulum") not in kurs:
            st.session_state.pop("an_kurulum", None)
            uyan = [k for k in kurs if video is not None
                    and (analiz_is.kurulum_bilgi(k)[0] or "").lower() == Path(video).name.lower()]
            if uyan:                                   # ilk aciliste secilen videoya ait kurulum
                st.session_state["an_kurulum"] = uyan[0]
        kurulum = st.selectbox("Kurulum (takim/rol ornekleri)", kurs, format_func=lambda p: p.name, key="an_kurulum")
    kur_video, kur_eksik = analiz_is.kurulum_bilgi(kurulum) if kurulum else (None, [])
    if video is not None and kur_video and kur_video.lower() != Path(video).name.lower():
        st.warning(f"Bu kurulum `{kur_video}` videosu icin; secilen video `{Path(video).name}`. "
                   "analiz.py bu durumda durur.")

    c1, c2 = st.columns(2)
    bas = c1.number_input("Bas (sn)", min_value=0.0, step=10.0, key="an_bas")
    bit = c2.number_input("Bit (sn)", min_value=1.0, step=10.0, key="an_bit")
    st.caption("Kilitli test araliklari analiz.py tarafindan reddedilir (hicbir kare okunmadan durur). "
               "Yaklasik hiz: 2-5 kare/sn (GPU); 25 fps videoda 60 sn ~ 5-12 dk.")

    eksik_kurulum = st.checkbox("Eksik kurulumla calis (--eksik-kurulum)", key="an_eksik",
                                help="Kurulumda 5'ten az ornekli sinif varsa analiz.py ancak bu bayrakla calisir.")
    if kur_eksik and not eksik_kurulum:
        st.caption(f"Bu kurulumda 5'ten az ornekli siniflar var: {', '.join(kur_eksik)} -> bu kutu gerekli.")
    destek, neden = analiz_is.anlatim_destegi()
    anlatim = st.checkbox("Anlatim uret (--anlatim)", key="an_anlatim", disabled=not destek, help=neden)
    if not destek:
        st.caption("Anlatim kutusu devre disi: " + neden)
        anlatim = False

    baslat = st.button("Baslat", type="primary", key="an_baslat", disabled=calisan is not None or kurulum is None
                       or video is None)
    if calisan is not None:
        st.caption(f"Bir analiz calisiyor ({calisan['etiket']}); bitince ya da iptal edilince yenisi baslatilabilir.")

if baslat:
    if bit <= bas:
        st.error("Bit degeri Bas degerinden buyuk olmali.")
    else:
        analiz_is.calisma_dizini_hazir()
        d, hata = analiz_is.baslat(video, kurulum, bas, bit, eksik_kurulum=eksik_kurulum, anlatim=anlatim)
        if hata:
            st.error(hata)
        else:
            st.session_state["an_secili_is"] = d["etiket"]
            st.rerun()


# ---------------- Durum paneli (arka plan; 2 sn'de bir yenilenir) ----------------
def _son_is():
    tum = analiz_is.isler()
    return tum[0] if tum else None


@st.fragment(run_every=2)
def durum_paneli():
    d = analiz_is.calisan() or _son_is()
    if d is None:
        return
    d = analiz_is.guncelle(d["etiket"]) or d
    import time as _t
    gecen = (d.get("bitis") or _t.time()) - d["baslangic"]
    oran, metin = analiz_is.ilerleme(d)
    with st.container(border=True):
        st.markdown(f"**Analiz:** `{d['etiket']}` — **{d['durum']}** ({gecen / 60:.1f} dk) | "
                    f"{Path(d['video']).name} {d['bas']:g}-{d['bit']:g} sn | {Path(d['kurulum']).name}"
                    + (" | --eksik-kurulum" if d.get("eksik_kurulum") else "")
                    + (" | --anlatim" if d.get("anlatim") else ""))
        st.progress(oran, text=metin)
        if d["durum"] == "calisiyor":
            st.code("\n".join(analiz_is.log_satirlari(d, 12)) or "(henuz cikti yok)", language="text")
            if st.button("Iptal", key="an_iptal"):
                ok, mesaj = analiz_is.iptal(d["etiket"])
                (st.warning if ok else st.error)(mesaj)
                st.rerun(scope="app")
        elif d["durum"] == "bitti":
            st.success(f"Analiz tamamlandi. Cikti: `{d['cikti']}`")
        elif d["durum"] == "iptal":
            st.warning(f"Analiz iptal edildi. Yarim cikti klasoru diskte kalir: `{d['cikti']}`")
        else:
            kod = d.get("cikis_kodu")
            st.error(f"analiz.py hata ile bitti (cikis kodu {kod if kod is not None else 'bilinmiyor'}). "
                     "Log'un son satirlari:")
            st.code("\n".join(analiz_is.log_satirlari(d, 25)) or "(log bos)", language="text")
        with st.expander("Komut ve log"):
            st.code(" ".join(f'"{x}"' if " " in x else x for x in d["komut"]), language="text")
            st.caption(f"Log: `{d['log']}` | pid {d['pid']} | cwd `{d['cwd']}`")
            if d["durum"] != "calisiyor":
                st.code("\n".join(analiz_is.log_satirlari(d, 40)) or "(log bos)", language="text")
        # durum degisince (bitti/hata/iptal) her oturumda bir kez tam yenileme: sonuc bolumu guncellensin
        anahtar = f"{d['etiket']}:{d['durum']}"
        onceki = st.session_state.get("an_gorulen_durum")
        st.session_state["an_gorulen_durum"] = anahtar
        if onceki is not None and onceki != anahtar and onceki.startswith(d["etiket"] + ":"):
            if d["durum"] == "bitti":
                st.session_state["an_secili_is"] = d["etiket"]
            st.rerun(scope="app")


durum_paneli()

# ---------------- Sonuclar ----------------
st.header("Sonuc")
biten = [d for d in analiz_is.isler() if (Path(d["cikti"]) / "olaylar.csv").exists()]
if not biten:
    st.info("Henuz tamamlanmis bir analiz yok. Baska bir cikti klasorunu 'Analiz ciktisi ve sahiplik' "
            "sayfasindan acabilirsiniz.")
else:
    etiketler = [d["etiket"] for d in biten]
    if st.session_state.get("an_secili_is") not in etiketler:
        st.session_state["an_secili_is"] = etiketler[0]
    secili = st.selectbox("Analiz", etiketler, key="an_secili_is")
    d = next(x for x in biten if x["etiket"] == secili)
    sonuc_ui.sonuc_goster(d["cikti"], f"an_{secili}")
