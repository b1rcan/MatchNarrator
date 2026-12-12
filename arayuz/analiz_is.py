"""Arka plan analiz isi: analiz.py'yi ayri surecte calistirir; durum dosyasi, ilerleme ve iptal saglar.

uretim.py desenine benzer, farklari:
  - Her is kendi klasorunde: arayuz_calisma/analiz/<etiket>/{durum.json, log.txt, cikti/}.
  - durum.json kalici kayittir (pid + surecin baslama zamani). Sayfa yenilense de surec sunucu tarafinda surer;
    Streamlit sunucusu yeniden baslasa bile durum.json'dan surec bulunur (psutil ile pid + create_time eslesmesi),
    ilerleme log'dan okunur, iptal edilebilir.
  - Popen nesneleri @st.cache_resource kaydinda tutulur (cikis kodu icin); kayit yoksa cikis kodu log'dan cikarilir.
  - Ayni anda tek analiz (GPU). Iptal yalniz bu isin kaydettigi pid'i (create_time eslesirse) ve alt surec
    agacini sonlandirir: `taskkill /PID <pid> /T /F` (Windows), ardindan kalan alt surecler psutil ile.
"""
import json
import os
import re
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

import psutil
import streamlit as st

import yollar
from yollar import ANALIZ_DIZINI, CALISMA, HAT_KOKU, PYTHON

KARE_RE = re.compile(r"^\s*(\d+)/(\d+) kare\b(?:\s*\|\s*([\d.]+) kare/sn)?(?:\s*\|\s*kalan ~([\d.]+) dk)?")
AGIRLIKLAR = ("best.pt", "runs/top_b/egitim_b2/weights/best.pt", "football-pitch-detection.pt")


@st.cache_resource
def kayit():
    """Sunucu genelinde: kilit + etiket -> Popen."""
    return {"kilit": threading.Lock(), "surecler": {}}


def analiz_py():
    return HAT_KOKU / "analiz.py"


def eksik_agirliklar():
    """analiz.py'nin HAT_KOKU'ndan okudugu agirliklardan eksik olanlar (bilgi amacli; analiz.py kendisi de durur)."""
    return [a for a in AGIRLIKLAR if not (HAT_KOKU / a).exists()]


def _help_cwd():
    CALISMA.mkdir(exist_ok=True)               # --help de arayuz_calisma/ icinden (HAT_KOKU'na cwd verilmez)
    return CALISMA


@st.cache_data(show_spinner=False)
def _yardim_metni(yol, mtime, python):
    try:
        r = subprocess.run([python, str(yol), "--help"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=120, cwd=str(_help_cwd()),
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return -1, str(e)


def anlatim_destegi():
    """(destekleniyor, aciklama). analiz.py --help ciktisinda --anlatim var mi (analiz.py degistikce yeniden bakilir)."""
    yol = analiz_py()
    if not yol.exists():
        return False, f"analiz.py bulunamadi: {yol}"
    kod, metin = _yardim_metni(str(yol), yol.stat().st_mtime, PYTHON)
    if kod != 0:
        return False, f"analiz.py --help calismadi (kod {kod}): {metin.strip().splitlines()[-1:] or ''}"
    if "--anlatim" in metin:
        return True, "analiz.py --anlatim destekliyor: olaylar.csv'den sonra <cikti>/anlatim/anlatimli.mp4 uretilir."
    return False, f"Bu analiz.py ({yol}) --help ciktisinda --anlatim secenegi yok; anlatim uretilemez."


def kurulumlar():
    return sorted((HAT_KOKU / "olcum_setleri").glob("kurulum_*.json"))


def kurulum_bilgi(yol):
    """(video_adi, eksik_siniflar) - kurulumun hangi video icin oldugu ve 5'ten az ornekli siniflar."""
    try:
        d = json.loads(Path(yol).read_text(encoding="utf-8-sig"))
    except Exception:
        return None, []
    sayim = d.get("sayim") or {}
    eksik = [s for s in ("A_takimi", "B_takimi", "A_kaleci", "B_kaleci", "hakem")
             if isinstance(sayim, dict) and int(sayim.get(s, 0) or 0) < 5]
    return os.path.basename(str(d.get("video", ""))), eksik


def videolar():
    sonuc = []
    for d in yollar.video_dizinleri() + [yollar.YUKLENEN]:
        if d.is_dir():
            sonuc += [p for p in sorted(d.iterdir()) if p.suffix.lower() in yollar.VIDEO_UZANTI and p.is_file()]
    return yollar.tekrarsiz(sonuc)


# ------------------------------------------------------------------ durum dosyasi
def _durum_yolu(etiket):
    return ANALIZ_DIZINI / etiket / "durum.json"


def _yaz(d):
    p = _durum_yolu(d["etiket"])
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def _oku(etiket):
    try:
        return json.loads(_durum_yolu(etiket).read_text(encoding="utf-8"))
    except Exception:
        return None


def isler():
    """Tum isler (durum sozlukleri), en yeni ustte. Her biri guncellenmis durumla."""
    if not ANALIZ_DIZINI.is_dir():
        return []
    sonuc = []
    for p in sorted(ANALIZ_DIZINI.iterdir(), key=lambda x: x.name, reverse=True):
        if (p / "durum.json").exists():
            d = guncelle(p.name)
            if d:
                sonuc.append(d)
    return sonuc


def calisan():
    for d in isler():
        if d["durum"] == "calisiyor":
            return d
    return None


def _surec_canli(d):
    """durum.json'daki pid hala BU is mi (create_time eslesmesi) ve calisiyor mu."""
    try:
        p = psutil.Process(int(d["pid"]))
        if abs(p.create_time() - float(d["pid_baslangic"])) > 1.0:
            return None                        # pid baska bir surece gecmis
        if p.status() == psutil.STATUS_ZOMBIE:
            return None
        return p
    except (psutil.NoSuchProcess, psutil.AccessDenied, KeyError, TypeError, ValueError):
        return None


def guncelle(etiket):
    """Calisiyor gorunen isin bitip bitmedigine bakar, durum.json'u gunceller, sozlugu dondurur."""
    d = _oku(etiket)
    if d is None or d.get("durum") != "calisiyor":
        return d
    proc = kayit()["surecler"].get(etiket)
    kod = None
    if proc is not None:
        kod = proc.poll()
        if kod is None:
            return d
    elif _surec_canli(d) is not None:
        return d
    metin = log_metni(d)
    if kod is None:                            # sunucu yeniden baslamis: cikis kodu bilinmiyor, log'dan cikar
        kod = 0 if re.search(r"^BITTI:", metin, re.M) else None
    d["cikis_kodu"] = kod
    d["bitis"] = time.time()
    if d.get("iptal"):
        d["durum"] = "iptal"
    elif kod == 0:
        d["durum"] = "bitti"
    else:
        d["durum"] = "hata"
    _yaz(d)
    kayit()["surecler"].pop(etiket, None)
    return d


# ------------------------------------------------------------------ baslat / iptal
def _guvenli(s):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(s))[:60]


def baslat(video, kurulum, bas, bit, eksik_kurulum=False, anlatim=False):
    """(durum|None, hata|None)."""
    k = kayit()
    with k["kilit"]:
        c = calisan()
        if c is not None:
            return None, f"Zaten calisan bir analiz var ({c['etiket']}); once bitmesini bekleyin ya da iptal edin."
        if not analiz_py().exists():
            return None, f"analiz.py bulunamadi: {analiz_py()} (FUTBOL_HAT_KOKU ile ayarlanir)."
        etiket = f"{datetime.now():%Y%m%d_%H%M%S}_{_guvenli(Path(video).stem)}_{int(bas)}_{int(bit)}"
        klasor = ANALIZ_DIZINI / etiket
        cikti = klasor / "cikti"
        klasor.mkdir(parents=True, exist_ok=False)
        log = klasor / "log.txt"
        komut = [PYTHON, "-u", str(analiz_py()), str(Path(video).resolve()), "--kurulum", str(Path(kurulum).resolve()),
                 "--aralik", f"{float(bas):g}", f"{float(bit):g}", "--cikti", str(cikti)]
        if eksik_kurulum:
            komut.append("--eksik-kurulum")
        if anlatim:
            komut.append("--anlatim")
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
        bayrak = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        try:
            f = open(log, "wb")
            # cwd = is klasoru (arayuz_calisma altinda): analiz.py'nin goreli bir yere yazdigi bir sey olursa oraya gider
            proc = subprocess.Popen(komut, cwd=str(klasor), stdout=f, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, env=env, creationflags=bayrak)
            f.close()                          # alt surec kendi kopyasini tutar
        except Exception as e:
            return None, f"analiz.py baslatilamadi: {e}"
        try:
            pid_bas = psutil.Process(proc.pid).create_time()
        except Exception:
            pid_bas = None
        d = {"etiket": etiket, "durum": "calisiyor", "pid": proc.pid, "pid_baslangic": pid_bas,
             "komut": komut, "cwd": str(klasor), "hat_koku": str(HAT_KOKU),
             "video": str(Path(video).resolve()), "kurulum": str(Path(kurulum).resolve()),
             "bas": float(bas), "bit": float(bit), "eksik_kurulum": bool(eksik_kurulum), "anlatim": bool(anlatim),
             "cikti": str(cikti), "log": str(log), "baslangic": time.time(), "bitis": None,
             "cikis_kodu": None, "iptal": False}
        _yaz(d)
        k["surecler"][etiket] = proc
        return d, None


def iptal(etiket):
    """(basarili, mesaj). Yalniz bu isin surecini ve alt surec agacini sonlandirir."""
    d = guncelle(etiket)
    if d is None or d.get("durum") != "calisiyor":
        return False, "Calisan bir analiz yok."
    p = _surec_canli(d)
    proc = kayit()["surecler"].get(etiket)
    if p is None and (proc is None or proc.poll() is not None):
        guncelle(etiket)
        return False, "Surec zaten bitmis."
    try:
        cocuklar = p.children(recursive=True) if p is not None else []
    except Exception:
        cocuklar = []
    d["iptal"] = True
    _yaz(d)
    r = subprocess.run(["taskkill", "/PID", str(d["pid"]), "/T", "/F"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    for c in cocuklar:                         # taskkill'in kacirdigi (agactan kopmus) alt surecler
        try:
            c.kill()
        except Exception:
            pass
    if proc is not None:
        try:
            proc.wait(timeout=10)
        except Exception:
            pass
    elif p is not None:
        try:
            p.wait(timeout=10)
        except Exception:
            pass
    d = guncelle(etiket)
    if d and d.get("durum") == "calisiyor":
        return False, f"taskkill basarisiz: {(r.stdout or '') + (r.stderr or '')}".strip()
    return True, "Analiz iptal edildi (surec agaci sonlandirildi)."


# ------------------------------------------------------------------ log / ilerleme
def log_metni(d):
    try:
        return Path(d["log"]).read_bytes().decode("utf-8", errors="replace")
    except Exception:
        return ""


def log_satirlari(d, n=40):
    satirlar = [s.rstrip() for s in log_metni(d).replace("\r", "\n").split("\n") if s.strip()]
    return satirlar[-n:] if n else satirlar


def ilerleme(d):
    """(oran 0-1, metin). Kare dongusu satirlarindan ("  250/4500 kare | 2.3 kare/sn | kalan ~31.0 dk")."""
    satirlar = log_satirlari(d, 0)
    son = None
    for s in satirlar:
        m = KARE_RE.match(s)
        if m:
            son = m
    if d.get("durum") == "bitti":
        return 1.0, "Bitti"
    if son is None:
        evre = "Hazirlik (model/kurulum yukleniyor)"
        if any(s.startswith("M3 tabani") for s in satirlar):
            evre = "Kare dongusu basliyor"
        return 0.0, evre
    n, top = int(son.group(1)), int(son.group(2))
    oran = n / top if top else 0.0
    metin = f"Kare {n}/{top} (%{100 * oran:.0f})"
    if son.group(3):
        metin += f" | {son.group(3)} kare/sn"
    if n < top and son.group(4):
        metin += f" | kalan ~{son.group(4)} dk"
    if n >= top:
        metin += " | kareler bitti; olay motoru" + (" ve anlatim" if d.get("anlatim") else "") + " calisiyor"
    return min(max(oran, 0.0), 1.0), metin


def calisma_dizini_hazir():
    CALISMA.mkdir(exist_ok=True)
    ANALIZ_DIZINI.mkdir(parents=True, exist_ok=True)
