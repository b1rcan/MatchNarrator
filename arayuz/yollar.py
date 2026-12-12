"""Yol ayarlari (Streamlit'e bagli degil). Hepsi ortam degiskeniyle degistirilebilir.

KOK            : arayuzun bulundugu depo koku (arayuz/..). Arayuzun yazdigi her sey KOK/arayuz_calisma/ altina gider.
HAT_KOKU       : analiz.py'nin calistirilacagi kok (agirliklar HAT_KOKU/best.pt, runs/... ondan okunur).
                 FUTBOL_HAT_KOKU; varsayilan KOK. analiz.py'nin ice aktardigi moduller kendi klasorlerine chdir yapip
                 oraya (ornek: olcum22_top/) yazabildigi icin varsayilan BILEREK ana depo degil, arayuzun kendi kokudur.
ANA_REPO       : salt okunur kaynaklar (videolar/, ornek cikti klasorleri) icin ek kok. FUTBOL_ANA_REPO; yoksa
                 `git rev-parse --git-common-dir` ile bulunan ana calisma agaci (git worktree icindeyken ana depo,
                 normal depoda KOK'un kendisi).
VIDEO_DIZINLERI: FUTBOL_VIDEO_DIZINI (os.pathsep ile birden cok); yoksa HAT_KOKU/videolar, KOK/videolar,
                 ANA_REPO/videolar (var olanlar, tekrarsiz).
PYTHON         : analiz.py'yi calistiran yorumlayici. FUTBOL_PYTHON; varsayilan arayuzu calistiran yorumlayici.
"""
import functools
import os
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
CALISMA = KOK / "arayuz_calisma"
ANALIZ_DIZINI = CALISMA / "analiz"
YUKLENEN = CALISMA / "yuklenen"
KESITLER = CALISMA / "kesitler"
VIDEO_UZANTI = (".mp4", ".mkv", ".avi", ".mov", ".m4v")


def _yol_env(ad):
    v = os.environ.get(ad, "").strip()
    return Path(v).expanduser().resolve() if v else None


HAT_KOKU = _yol_env("FUTBOL_HAT_KOKU") or KOK
PYTHON = os.environ.get("FUTBOL_PYTHON", "").strip() or sys.executable


@functools.lru_cache(maxsize=1)
def ana_repo():
    p = _yol_env("FUTBOL_ANA_REPO")
    if p:
        return p
    try:
        r = subprocess.run(["git", "-C", str(KOK), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                           capture_output=True, text=True, timeout=10,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode == 0 and r.stdout.strip():
            ortak_git = Path(r.stdout.strip())
            if ortak_git.name == ".git" and ortak_git.parent.is_dir():
                return ortak_git.parent.resolve()
    except Exception:
        pass
    return KOK


def tekrarsiz(yollar):
    gorulen, sonuc = set(), []
    for p in yollar:
        try:
            k = str(Path(p).resolve()).lower()
        except Exception:
            continue
        if k not in gorulen:
            gorulen.add(k)
            sonuc.append(Path(p))
    return sonuc


def video_dizinleri():
    env = os.environ.get("FUTBOL_VIDEO_DIZINI", "").strip()
    if env:
        adaylar = [Path(x) for x in env.split(os.pathsep) if x.strip()]
    else:
        adaylar = [HAT_KOKU / "videolar", KOK / "videolar", ana_repo() / "videolar"]
    return [p for p in tekrarsiz(adaylar) if p.is_dir()]


def kokler_salt_okunur():
    """Ornek cikti klasorlerinin aranacagi kokler (tekrarsiz)."""
    return tekrarsiz([KOK, HAT_KOKU, ana_repo()])
