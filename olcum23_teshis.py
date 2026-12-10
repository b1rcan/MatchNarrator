"""
olcum23_teshis.py - OLCUM_23 teshis: sistem top izinin "yanlis yer" ve "gorunmeyen karede top" hatalari.
Yeni GPU taramasi yok: olcum22_top onbellegi (aday + homografi) + olcum23_oyuncu.py oyuncu kutulari.

Her hata (GT karesi) icin:
  - kaynak: o karede secilen aday mi, MAX_INTERP_GAP doldurmasi mi
  - otomatik ozellikler (gorsel siniflandirmaya yardim): saha koordinati, en yakin beyaz nokta / cizgi mesafesi (m),
    en yakin oyuncu kutusu mesafesi (px) ve kutu icindeki dikey konum (0 = bas, 1 = ayak)
  - takili kalma: iz parcasinin (segment) baslangici/sonu, hata karesinden geriye/ileriye sahte konumda kalma suresi,
    sahte konumun hareketi (saha m), sabit mi
  - dedektor gercek topu buldu mu (GT'ye <= 10 px aday: ham / saha ici / saha disi elemesinden sonra) ve iz neden
    almadi (pencere disi / beyaz nokta / top kayip iken dogrulanamadi)
Cikti: olcum23_top/teshis/hatalar.csv, ozet.json, montaj_*.jpg (gorsel siniflandirma icin), iz_sabitlik.csv
Gorsel siniflandirma (insan/ajan bakarak): olcum23_top/teshis/hata_sinif.csv (ornek_id, sinif, not) - bu betik
yalniz otomatik oneri yazar (oneri_sinif); nihai sinif el ile girilir ve rapor onu kullanir.
"""
import json
import os
import pickle
import sys

import cv2
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
import olcum22_top as T                                    # noqa: E402
from olcum23_iz import top_izi_k, oyuncu_mesafe_px         # noqa: E402
from etiket_ortak import video_yolu                        # noqa: E402
from test_kilidi import kare_kilitli                       # noqa: E402

OUT = os.path.join(HERE, "olcum23_top", "teshis")
OYUNCU = os.path.join(HERE, "olcum23_top", "oyuncu")
ESIK = 10.0


def saha_cizgileri():
    from saha_geometri import VERTICES, EDGES, L, W
    from saha_cizgi import CC_R
    seg = np.array([[VERTICES[a - 1], VERTICES[b - 1]] for a, b in EDGES], float) / 100.0
    return seg, np.array([L / 200, W / 200]), CC_R / 100.0


SEG, MERKEZ, CC_R_M = saha_cizgileri()
from saha_geometri import PS as _PS, L as _L, W as _W     # noqa: E402
SPOTS = np.array([[_PS / 100, _W / 200], [_L / 200, _W / 200], [(_L - _PS) / 100, _W / 200]])


def cizgi_mesafe(p):
    a, b = SEG[:, 0], SEG[:, 1]
    ab = b - a
    t = np.clip(((p - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-9), 0, 1)
    d = np.linalg.norm(a + t[:, None] * ab - p, axis=1).min()
    return float(min(d, abs(np.linalg.norm(p - MERKEZ) - CC_R_M)))


def pm_of(H, xy):
    return cv2.perspectiveTransform(np.array([[xy]], np.float32), H).reshape(2) / 100.0


def oyuncu_konum(xy, kutular):
    """En yakin kutu mesafesi (px) ve kutu icinde dikey konum (0 bas .. 1 ayak; kutu disinda nan)."""
    if kutular is None or len(kutular) == 0:
        return np.inf, np.nan, np.nan
    d = oyuncu_mesafe_px(xy, kutular)
    x1, y1, x2, y2 = kutular[:, 0], kutular[:, 1], kutular[:, 2], kutular[:, 3]
    icinde = (xy[0] >= x1 - 4) & (xy[0] <= x2 + 4) & (xy[1] >= y1 - 4) & (xy[1] <= y2 + 4)
    if icinde.any():
        j = np.where(icinde)[0][0]
        return d, float((xy[1] - y1[j]) / max(y2[j] - y1[j], 1)), float(y2[j] - y1[j])
    return d, np.nan, np.nan


def oneri(r):
    if r["spot_m"] <= 1.5:
        return "beyaz_nokta"
    if not np.isnan(r["kutu_dikey"]):
        return "oyuncu_ayak" if r["kutu_dikey"] >= 0.75 else ("oyuncu_bas" if r["kutu_dikey"] <= 0.2 else "oyuncu_govde")
    if r["cizgi_m"] <= 0.75:
        return "saha_cizgisi"
    return "diger"


def parca_isle(mac, fn, gtm, kayitlar, sabitlik):
    v = pickle.load(open(os.path.join(T.CACHE_DIR, fn), "rb"))
    a, b, fps = v["f0"], v["f1"], v["fps"]
    cdf = pd.DataFrame(v["cands"], columns=["frame", "x1", "y1", "x2", "y2", "conf", "ic"])
    cdf["cx"], cdf["cy"] = (cdf.x1 + cdf.x2) / 2, (cdf.y1 + cdf.y2) / 2
    sc = cdf[cdf["ic"]][["frame", "x1", "y1", "x2", "y2", "conf"]].reset_index(drop=True)
    HOMO = T.homo_dict(v["hrows"])
    frames = np.arange(a, b + 1)
    ball, by_frame, log = top_izi_k(sc, HOMO, frames, fps)
    oy = pickle.load(open(os.path.join(OYUNCU, fn), "rb")) if os.path.exists(os.path.join(OYUNCU, fn)) else None

    # secilen konumlar (gercek aday secimi) ve segment kimligi kare basina
    sec = ball[ball["detected"]][["bx", "by"]]
    seg_of = {}
    cur = 0
    for f in frames:
        e = log.get(int(f))
        if e is not None:
            cur = e.get("geri_dolduruldu", e["seg"])
        seg_of[int(f)] = cur
    # iz sabitligi: her secilen karede, geriye dogru konumun 1 m icinde kaldigi sure (tum iz, GT'den bagimsiz)
    pm_sec = {}
    for f, (x, y) in sec.iterrows():
        H = HOMO.get(int(f))
        if H is not None:
            pm_sec[int(f)] = pm_of(H, (x, y))
    fl = sorted(pm_sec)
    for idx, f in enumerate(fl):
        j = idx
        while j - 1 >= 0 and seg_of[fl[j - 1]] == seg_of[f] and np.linalg.norm(pm_sec[fl[j - 1]] - pm_sec[f]) <= 1.0:
            j -= 1
        sabitlik.append(dict(mac=mac, kare=f, seg=seg_of[f], sabit_geri_sn=(f - fl[j]) / fps,
                             oyuncu_px=(oyuncu_mesafe_px(sec.loc[f].to_numpy(), oy.get(f)) if oy else np.nan)))

    for k in [k for k in gtm.index if a <= k <= b]:
        g = gtm.loc[k]
        bx, by_ = ball.at[k, "bx"], ball.at[k, "by"]
        tahmin = not np.isnan(bx)
        gor = g["durum"] == "gorunur"
        dist = float(np.hypot(bx - g["x"], by_ - g["y"])) if (tahmin and gor) else np.nan
        if gor and tahmin and dist <= ESIK:
            tur = "isabet"
        elif gor and tahmin:
            tur = "yanlis_yer"
        elif gor:
            tur = "kacirma"
        elif g["durum"] == "gorunmuyor":
            tur = "gorunmeyende_top" if tahmin else "dogru_bos"
        else:
            tur = "emin_degil"
        r = dict(mac=mac, kare=int(k), tabaka=g["tabaka"], gt_durum=g["durum"], gt_x=g["x"], gt_y=g["y"],
                 sis_x=bx, sis_y=by_, mesafe_px=dist, tur=tur, parca=fn[:-4], fps=fps)
        e = log.get(int(k), {})
        r["kaynak"] = ("secim" if bool(ball.at[k, "detected"]) else "doldurma") if tahmin else "yok"
        r["iz_durum"] = e.get("durum")
        H = HOMO.get(int(k))
        # dedektor gercek topu buldu mu?
        if gor:
            ck = cdf[cdf["frame"] == k]
            dd = np.hypot(ck.cx - g["x"], ck.cy - g["y"])
            r["gercek_ham"] = bool((dd <= ESIK).any())
            r["gercek_saha_ici"] = bool(((dd <= ESIK) & ck.ic).any())
            it = by_frame.get(int(k))
            r["gercek_iz_adayi"] = False
            r["gercek_neden"] = ""
            if it is not None:
                img, pmk, cf, spot = it
                di = np.hypot(img[:, 0] - g["x"], img[:, 1] - g["y"])
                if (di <= ESIK).any():
                    i = int(np.argmin(di))
                    r["gercek_iz_adayi"] = True
                    r["gercek_guven"] = float(cf[i])
                    if pmk is None:
                        r["gercek_neden"] = "homografi_yok"
                    elif e.get("durum") == "bilinen":
                        dm = float(np.linalg.norm(pmk[i] - e["trk_pm"]))
                        r["gercek_iz_mesafe_m"] = dm
                        r["pencere_m"] = float(e["r"])
                        if e.get("sec") == i:
                            r["gercek_neden"] = "secildi"
                        elif spot[i]:
                            r["gercek_neden"] = "beyaz_nokta"
                        elif dm > e["r"]:
                            r["gercek_neden"] = "pencere_disi"
                        else:
                            r["gercek_neden"] = "pencerede_daha_yakin_aday"
                    elif e.get("durum") == "kayip":
                        r["gercek_neden"] = "kayip_dogrulanmadi" if not e.get("yakalama") else "kayip_baska_iz_yakalandi"
            elif r["gercek_saha_ici"]:
                r["gercek_neden"] = "saha_disi_elendi"
        if tur in ("yanlis_yer", "gorunmeyende_top"):
            xy = np.array([bx, by_])
            if H is not None:
                p = pm_of(H, xy)
                r.update(saha_x=float(p[0]), saha_y=float(p[1]), spot_m=float(np.linalg.norm(SPOTS - p, axis=1).min()),
                         cizgi_m=cizgi_mesafe(p))
            else:
                r.update(saha_x=np.nan, saha_y=np.nan, spot_m=np.inf, cizgi_m=np.inf)
            d, dik, boy = oyuncu_konum(xy, oy.get(int(k)) if oy else None)
            r.update(oyuncu_px=d, kutu_dikey=dik, kutu_boy=boy)
            r["oneri_sinif"] = oneri(r)
            # takili kalma: segment ve sahte konumda kalma suresi
            s = seg_of[int(k)]
            seg_kareler = [f for f in fl if seg_of[f] == s]
            r["seg_bas"], r["seg_son"] = (seg_kareler[0], seg_kareler[-1]) if seg_kareler else (np.nan, np.nan)
            r["seg_parca_basi"] = bool(seg_kareler and seg_kareler[0] - a < 3)
            r["seg_parca_sonu"] = bool(seg_kareler and b - seg_kareler[-1] < 3)
            # sahte konumda kalma: hata karesindeki konuma piksel olarak yakin (<= 25 px) kalinan ardisik secimler
            ref = xy
            if seg_kareler:
                yakin = [f for f in seg_kareler if np.hypot(*(sec.loc[f].to_numpy() - ref)) <= 25]
                # k'yi iceren ardisik (bosluk <= MAX_INTERP_GAP) zincir
                zin = sorted(set(yakin) | {int(k)})
                i0 = zin.index(int(k))
                lo = hi = i0
                while lo - 1 >= 0 and zin[lo] - zin[lo - 1] <= T.MAX_INTERP_GAP + 1:
                    lo -= 1
                while hi + 1 < len(zin) and zin[hi + 1] - zin[hi] <= T.MAX_INTERP_GAP + 1:
                    hi += 1
                r["kilit_bas"], r["kilit_son"] = zin[lo], zin[hi]
                r["kilit_sn"] = (zin[hi] - zin[lo]) / fps
                r["kilit_parca_basi"] = zin[lo] - a < 3
                r["kilit_parca_sonu"] = b - zin[hi] < 3
                # sahte konumun hareketi (saha m) kilit boyunca
                pts = [pm_sec[f] for f in seg_kareler if zin[lo] <= f <= zin[hi] and f in pm_sec]
                if len(pts) >= 2:
                    P = np.array(pts)
                    r["kilit_yayilim_m"] = float(np.linalg.norm(P - P.mean(0), axis=1).max())
                # segment boyunca hareket
                pts = [pm_sec[f] for f in seg_kareler if f in pm_sec]
                if len(pts) >= 2:
                    P = np.array(pts)
                    r["seg_yayilim_m"] = float(np.linalg.norm(P - P.mean(0), axis=1).max())
                # kilit boyunca oyuncuya en yakin mesafe (px)
                if oy:
                    ds = [oyuncu_mesafe_px(sec.loc[f].to_numpy(), oy.get(f)) for f in seg_kareler if zin[lo] <= f <= zin[hi]]
                    r["kilit_min_oyuncu_px"] = float(np.min(ds)) if ds else np.nan
                    r["kilit_oyuncu_yakin_oran"] = float(np.mean(np.array(ds) <= 15)) if ds else np.nan
        kayitlar.append(r)


def montaj(df, mac, ad, n_sutun=6, boyut=220):
    """Her hata icin sistem konumu etrafinda kirpma (kirmizi X); GT gorunurse yesil cember. Kare okunur."""
    video = video_yolu(mac)
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    karolar = []
    for _, r in df.iterrows():
        f = int(r.kare)
        assert not kare_kilitli(video, f, fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, fr = cap.read()
        if not ok:
            continue
        hh, ww = fr.shape[:2]
        h2 = boyut // 2
        x, y = int(r.sis_x), int(r.sis_y)
        x0, y0 = min(max(x - h2, 0), ww - boyut), min(max(y - h2, 0), hh - boyut)
        cr = fr[y0:y0 + boyut, x0:x0 + boyut].copy()
        cr = cv2.resize(cr, (boyut * 2, boyut * 2), interpolation=cv2.INTER_CUBIC)
        sx, sy = (x - x0) * 2, (y - y0) * 2
        cv2.drawMarker(cr, (sx, sy), (0, 0, 255), cv2.MARKER_TILTED_CROSS, 18, 2)
        if r.gt_durum == "gorunur":
            gx, gy = (r.gt_x - x0) * 2, (r.gt_y - y0) * 2
            if 0 <= gx < boyut * 2 and 0 <= gy < boyut * 2:
                cv2.circle(cr, (int(gx), int(gy)), 16, (0, 255, 0), 2)
        cv2.rectangle(cr, (0, 0), (boyut * 2, 22), (0, 0, 0), -1)
        cv2.putText(cr, f"{r.ornek_id} {r.tur[:6]} {r.oneri_sinif}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (0, 255, 255), 1)
        karolar.append(cr)
    cap.release()
    for s in range(0, len(karolar), n_sutun * 4):
        grup = karolar[s:s + n_sutun * 4]
        while len(grup) % n_sutun:
            grup.append(np.zeros_like(karolar[0]))
        satirlar = [np.hstack(grup[i:i + n_sutun]) for i in range(0, len(grup), n_sutun)]
        cv2.imwrite(os.path.join(OUT, f"montaj_{ad}_{s // (n_sutun * 4) + 1}.jpg"), np.vstack(satirlar),
                    [cv2.IMWRITE_JPEG_QUALITY, 85])


def main():
    os.makedirs(OUT, exist_ok=True)
    gt = T.gt_oku()
    kayitlar, sabitlik = [], []
    for mac in ["barcelona", "eng_jpn"]:
        gtm = gt[gt["mac"] == mac].set_index("kare")
        for fn in sorted(os.listdir(T.CACHE_DIR)):
            if fn.startswith(mac + "_") and fn.endswith(".pkl"):
                parca_isle(mac, fn, gtm, kayitlar, sabitlik)
    df = pd.DataFrame(kayitlar).sort_values(["mac", "kare"]).reset_index(drop=True)
    # OLCUM_22 ile tutarlilik: tur sayilari tahminler_*_sistem.csv ile ayni olmali
    for mac in ["barcelona", "eng_jpn"]:
        ref = pd.read_csv(os.path.join(T.OUT_DIR, f"tahminler_{mac}_sistem.csv"))
        m = df[df.mac == mac].merge(ref[["kare", "tahmin_x", "sonuc"]], on="kare")
        assert len(m) == 150
        assert np.allclose(np.nan_to_num(m.sis_x, nan=-1), np.nan_to_num(m.tahmin_x, nan=-1), atol=1e-3), mac
    hata = df[df.tur.isin(["yanlis_yer", "gorunmeyende_top"])].copy()
    hata["ornek_id"] = [f"{'B' if m == 'barcelona' else 'E'}{i:03d}" for i, m in enumerate(hata.mac)]
    df = df.merge(hata[["mac", "kare", "ornek_id"]], on=["mac", "kare"], how="left")
    df.to_csv(os.path.join(OUT, "hatalar.csv"), index=False)
    pd.DataFrame(sabitlik).to_csv(os.path.join(OUT, "iz_sabitlik.csv"), index=False)
    for mac in ["barcelona", "eng_jpn"]:
        h = df[(df.mac == mac) & df.ornek_id.notna()]
        montaj(h, mac, mac)
    print(df.groupby(["mac", "tur"]).size())
    print(f"hata: {df.ornek_id.notna().sum()}; montajlar {OUT}")


if __name__ == "__main__":
    main()
