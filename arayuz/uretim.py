"""Arka plan demo uretimi: run_demo.ps1'i ayri surecte calistirir, log dosyasina yazar, ilerleme/iptal saglar.

Surec kaydi @st.cache_resource ile SUNUCU genelinde tektir: ayni anda yalniz bir uretim calisabilir
(GPU/dosya cakismasini onlemek icin; baska bir tarayici sekmesi de ayni uretimi gorur).
Log dosyalari: <proje>/arayuz_calisma/<etiket>.log
"""
import re
import subprocess
import threading
import time
from pathlib import Path

import streamlit as st

from ortak import KOK

LOG_DIR = KOK / "arayuz_calisma"
ADIM_RE = re.compile(r"\[(\d+)/(\d+)\]")


@st.cache_resource
def kayit():
    """Sunucu genelinde tek uretim kaydi (sozluk) + kilit."""
    return {"kilit": threading.Lock(), "is": None}


def desteklenen_parametreler():
    """run_demo.ps1 param() blogundaki parametre adlari (kucuk harf); dosya yoksa None."""
    p = KOK / "run_demo.ps1"
    if not p.exists():
        return None
    metin = p.read_text(encoding="utf-8-sig", errors="replace")
    m = re.search(r"param\s*\((.*?)^\)", metin, re.S | re.I | re.M)
    blok = m.group(1) if m else ""
    return set(x.lower() for x in re.findall(r"\$([A-Za-z]+)", blok))


def calisiyor_mu(i):
    return i is not None and i["proc"].poll() is None


def aktif():
    """Calisan ya da en son biten uretim (sozluk) veya None."""
    return kayit()["is"]


def baslat(istek, etiket, cikti):
    """istek: [(ParametreAdi, deger), ...]. (is|None, hata|None, atlanan_parametreler)."""
    k = kayit()
    with k["kilit"]:
        if calisiyor_mu(k["is"]):
            return None, "Zaten calisan bir uretim var; once bitmesini bekleyin ya da iptal edin.", []
        desteklenen = desteklenen_parametreler()
        if desteklenen is None:
            return None, "run_demo.ps1 bulunamadi; demo uretilemez.", []
        komut = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(KOK / "run_demo.ps1")]
        atlanan = []
        for ad, deger in istek:
            if ad.lower() in desteklenen:
                komut += [f"-{ad}", str(deger)]
            else:
                atlanan.append(ad)
        LOG_DIR.mkdir(exist_ok=True)
        log = LOG_DIR / f"{etiket}.log"
        try:
            f = open(log, "wb")
            proc = subprocess.Popen(komut, cwd=str(KOK), stdout=f, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception as e:
            return None, f"run_demo.ps1 baslatilamadi: {e}", atlanan
        k["is"] = {"proc": proc, "pid": proc.pid, "log": log, "dosya": f, "etiket": etiket, "cikti": cikti,
                   "komut": komut, "baslangic": time.time(), "bitis": None, "iptal": False, "atlanan": atlanan,
                   "bildirilen_oturumlar": set()}
        return k["is"], None, atlanan


def iptal():
    """Calisan uretimin surec agacini sonlandirir (taskkill /T /F). (basarili, mesaj)."""
    i = aktif()
    if not calisiyor_mu(i):
        return False, "Calisan bir uretim yok."
    r = subprocess.run(["taskkill", "/PID", str(i["pid"]), "/T", "/F"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    i["iptal"] = True
    try:
        i["proc"].wait(timeout=10)
    except Exception:
        pass
    durum(i)
    if r.returncode != 0 and i["proc"].poll() is None:
        return False, f"taskkill basarisiz: {(r.stdout or '') + (r.stderr or '')}".strip()
    return True, "Uretim iptal edildi."


def durum(i):
    """Is sozlugunu gunceller; (calisiyor, cikis_kodu, adim, toplam_adim, son_satirlar, gecen_sn)."""
    kod = i["proc"].poll()
    if kod is not None and i["bitis"] is None:
        i["bitis"] = time.time()
        try:
            i["dosya"].close()
        except Exception:
            pass
    try:
        metin = Path(i["log"]).read_bytes().decode("utf-8", errors="replace")
    except Exception:
        metin = ""
    satirlar = [s.rstrip() for s in metin.replace("\r", "\n").split("\n") if s.strip()]
    adim, toplam = 0, None
    for s in satirlar:
        m = ADIM_RE.search(s)
        if m and s.lstrip().startswith("["):
            adim, toplam = int(m.group(1)), int(m.group(2))
    gecen = (i["bitis"] or time.time()) - i["baslangic"]
    return kod is None, kod, adim, toplam, satirlar[-40:], gecen
