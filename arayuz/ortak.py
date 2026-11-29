"""Ortak yardimcilar: yollar, guvenli JSON okuma, demo/cizelge eslestirme, VTT uretimi."""
import json
import sys
import tempfile
from pathlib import Path

import streamlit as st

KOK = Path(__file__).resolve().parents[1]
if str(KOK) not in sys.path:
    sys.path.append(str(KOK))


VARSAYILAN = {
    "bas": 60.0, "bit": 180.0, "backend": "piper", "mod": "sablon", "model": "gemma3:4b",
    "zamanlama": "olayonce", "pay": 0.1,
    "f_tip": None, "f_takim": None,          # Olaylar filtreleri: None = tumu (sayfa kendisi doldurur)
}


def varsayilanlar():
    """Her sayfanin basinda cagrilir: sayfa dogrudan URL ile acilsa da (baska sayfa hic calismamis olsa da)
    gerekli oturum anahtarlari varsayilan degerleriyle hazir olur."""
    import uuid
    for k, v in VARSAYILAN.items():
        if v is not None:
            st.session_state.setdefault(k, v)
    st.session_state.setdefault("_oturum_kimligi", uuid.uuid4().hex)


def json_oku(yol):
    """(veri, hata) dondurur; coker degil."""
    yol = Path(yol)
    if not yol.exists():
        return None, f"Dosya bulunamadi: {yol.name}"
    try:
        return json.loads(yol.read_text(encoding="utf-8-sig")), None
    except Exception as e:  # bozuk JSON, kodlama vb.
        return None, f"{yol.name} okunamadi (bozuk JSON?): {e}"


def takim_adlari():
    d, _ = json_oku(KOK / "config_takimlar.json")
    return d if isinstance(d, dict) else {"A": "A", "B": "B"}


def demo_listesi():
    """demo_*.mp4 dosyalari, en yeni ustte."""
    return sorted(KOK.glob("demo_*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)


def demo_log(mp4):
    """mp4'e karsilik gelen video_birlestir_*_log.json (once 'cikti' alani, sonra ad tahmini)."""
    mp4 = Path(mp4)
    for p in sorted(KOK.glob("video_birlestir_*_log.json")):
        d, _ = json_oku(p)
        if isinstance(d, dict) and Path(str(d.get("cikti", ""))).name == mp4.name:
            return p, d
    govde = mp4.stem[len("demo_"):] if mp4.stem.startswith("demo_") else mp4.stem
    p = KOK / f"video_birlestir_{govde}_log.json"
    if p.exists():
        d, _ = json_oku(p)
        if isinstance(d, dict):
            return p, d
    return None, None


def demo_cizelge(mp4):
    """(cizelge listesi, log dict, uyari) dondurur."""
    p, log = demo_log(mp4)
    if log is None:
        return None, None, "Bu klibe ait video_birlestir_*_log.json bulunamadi; cizelge eslestirilemedi."
    girdi = log.get("girdi")
    if not girdi:
        return None, log, f"{p.name} icinde 'girdi' alani yok."
    veri, hata = json_oku(KOK / girdi)
    if hata:
        return None, log, hata
    if not isinstance(veri, list):
        return None, log, f"{girdi} beklenen biçimde (liste) degil."
    return veri, log, None


def vtt_zaman(s):
    s = max(0.0, float(s))
    sa, r = divmod(s, 3600)
    dk, sn = divmod(r, 60)
    return f"{int(sa):02d}:{int(dk):02d}:{sn:06.3f}"


def kendi_vtt(cizelge, bas, kabul_ids=None):
    satirlar = ["WEBVTT", ""]
    for c in cizelge:
        if kabul_ids is not None and c.get("id") not in kabul_ids:
            continue
        t = float(c.get("t_sn", 0)) - bas
        if t < 0:
            continue
        bit = t + float(c.get("sure_sn") or 3.0)
        satirlar += [f"{vtt_zaman(t)} --> {vtt_zaman(bit)}", str(c.get("metin", "")), ""]
    return "\n".join(satirlar)


def vtt_yolu(mp4):
    """mp4 yanindaki .vtt; yoksa cizelgeden gecici vtt uretir. (yol|None, uyari|None)"""
    mp4 = Path(mp4)
    yan = mp4.with_suffix(".vtt")
    if yan.exists():
        return str(yan), None
    cizelge, log, uyari = demo_cizelge(mp4)
    if cizelge is None:
        return None, uyari
    bas = float((log or {}).get("bas", 0) or 0)
    kabul = (log or {}).get("kabul_ids")
    kabul = set(kabul) if kabul else None
    hedef = Path(tempfile.gettempdir()) / f"ui_{mp4.stem}.vtt"
    try:
        try:
            from altyazi import cizelge_to_vtt  # varsa projenin kendi uretici
            cizelge_to_vtt(cizelge, bas, str(hedef), kabul)
        except ImportError:
            hedef.write_text(kendi_vtt(cizelge, bas, kabul), encoding="utf-8")
    except Exception as e:
        return None, f"Altyazi uretilemedi: {e}"
    return str(hedef), None


def demo_sec(anahtar):
    """Selectbox ile demo secer; (yol|None). Hata/bos durumlari kendisi gosterir."""
    demolar = demo_listesi()
    if not demolar:
        st.info("Henuz demo_*.mp4 yok. 'Anlatimli Izleme' sayfasindan uretebilirsin.")
        return None
    if anahtar in st.session_state and st.session_state[anahtar] not in demolar:
        del st.session_state[anahtar]        # silinmis/yeniden adlandirilmis klip secili kalmasin
    return st.selectbox("Demo klibi (en yeni ustte)", demolar, format_func=lambda p: p.name, key=anahtar)
