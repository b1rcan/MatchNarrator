"""
olcum24/ortak.py - OLCUM_24 (nihai kilitli testin betimleyici hata analizi) icin ortak yukleyiciler.

YALNIZ OKUR: kilitli_test/ altindaki mevcut kosu ciktilari, etiketler ve puanlama girdileri.
Hicbir algilama/olay kodu calistirilmaz; events_v2.py ICE AKTARILMAZ (ice aktarmak onu calistirirdi),
parametreleri metinden okunur. degerlendir.py yalniz eslestirme fonksiyonu icin ice aktarilir (yan etkisiz).
Calistirma: .venv\\Scripts\\python.exe -B olcum24\\<betik>.py   (-B: __pycache__ yazilmasin)
"""
import os
import re
import sys

import numpy as np
import pandas as pd

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
sys.dont_write_bytecode = True

import degerlendir as dg  # noqa: E402

FPS = 25.0
KT = os.path.join(KOK, "kilitli_test")
PG = os.path.join(KT, "puanlama_girdi")
CIKTI = os.path.join(KOK, "olcum24")
GORSEL = os.path.join(KOK, "olcum24_gorseller")
VIDEO = os.path.join(KOK, "videolar", "england_japan_tactical_1080p.mp4")
ARALIK = {"T1": (3600.0, 3780.0), "T2": (4800.0, 4980.0)}


def parametreler():
    """events_v2.py AYARLAR blogundaki sabitleri METINDEN okur (dosya calistirilmaz)."""
    txt = open(os.path.join(KOK, "events_v2.py"), encoding="utf-8").read()
    out = {}
    for ad in ("POSS_DIST", "DRIBBLE_GAP", "MIN_POSS_FRAMES", "MAX_PASS_GAP_SEC", "MIN_RECEIVE_FRAMES",
               "MIN_RECEIVE_FRAMES_LOSS", "MIN_PASS_DIST_M", "MAX_BALL_SPEED_MS", "MAX_INTERP_GAP",
               "SAME_PLAYER_DIST"):
        m = re.search(rf"^{ad}\s*=\s*([0-9.]+)", txt, re.M)
        out[ad] = float(m.group(1))
    return out


P = parametreler()


def kosu(sistem, ar):
    """Bir kosunun (ornek: 'v3','T1') klasorundeki dosyalar. Donus: sozluk."""
    d = os.path.join(KT, f"{sistem}_{ar}")
    r = {"klasor": d}
    r["bt"] = pd.read_csv(os.path.join(d, "ball_track.csv")).set_index("frame")
    r["pl"] = pd.read_csv(os.path.join(d, "players_fixed.csv"))
    r["pos"] = pd.read_csv(os.path.join(d, "possession.csv"))
    r["ea"] = pd.read_csv(os.path.join(d, "events_adaylar.csv"))
    r["ev"] = pd.read_csv(os.path.join(d, "olaylar.csv"))
    r["cand"] = pd.read_csv(os.path.join(d, "ball_candidates.csv"))
    if sistem == "v3":
        r["tm"] = pd.read_csv(os.path.join(d, "teams_m3.csv")).set_index("track_id")
        r["iz"] = pd.read_csv(os.path.join(d, "izler_m3.csv")).set_index("track_id")
        r["ti"] = pd.read_csv(os.path.join(d, "top_izi.csv")).set_index("frame")
        r["team"] = r["tm"]["team"].to_dict()
        r["m3"] = r["iz"]["m3"].to_dict()
    else:
        r["team"] = pd.read_csv(os.path.join(d, "teams.csv")).set_index("track_id")["team"].to_dict()
    return r


def nd_tablosu(pl, bt, siniflar=(0, 1, 2)):
    """Her oyuncu kutusu icin top-ayak normalize mesafe (events_v2 ile ayni formul):
    nd = hypot(ayak_x - bx, ayak_y - by) / kutu_boyu; ayak = (alt orta), boy = y2 - y1 (>=1).
    Top = ball_track.csv (interpolasyonlu son iz). Topun bilinmedigi kareler duser."""
    p = pl[pl["class_id"].isin(siniflar)].copy()
    p["fx"] = (p["x1"] + p["x2"]) / 2
    p["fy"] = p["y2"]
    p["h"] = (p["y2"] - p["y1"]).clip(lower=1)
    b = bt[["bx", "by", "detected"]]
    p = p.merge(b, left_on="frame", right_index=True).dropna(subset=["bx"])
    p["nd"] = np.hypot(p["fx"] - p["bx"], p["fy"] - p["by"]) / p["h"]
    return p


def en_yakin(nd, siniflar=(0, 1)):
    """Kare basina en yakin oyuncu (verilen siniflar). Donus: frame index'li DataFrame."""
    q = nd[nd["class_id"].isin(siniflar)]
    return q.loc[q.groupby("frame")["nd"].idxmin()].set_index("frame")


def eslesme(ar):
    """degerlendir.run ile puanlamanin aynisi (A analizi, v3). ar: 'T1','T2','BIRLESIK'."""
    lo = 3600.0 if ar in ("T1", "BIRLESIK") else 4800.0
    hi = 3780.0 if ar == "T1" else 4980.0
    r = dg.run(os.path.join(PG, f"ev_v3_{ar}_A.csv"), os.path.join(PG, f"gt_{ar}.csv"), lo, hi, 1.0,
               quiet=True, n_boot=10)
    return r


def aralik_of(sec):
    for a, (lo, hi) in ARALIK.items():
        if lo <= sec < hi:
            return a
    return None


def zfmt(sec):
    return f"{int(sec // 60)}:{sec % 60:05.2f}"
