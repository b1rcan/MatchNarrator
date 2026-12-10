"""
olcum22_top.py - OLCUM_22: top tespiti olcumu (yalnizca olcer; model, esik, parametre DEGISMEZ).

Iki seviye (her GT karesi icin):
  ham     : extract_v2.py top dedektoru (best.pt, sinif 3, InferenceSlicer 640x640 / overlap 128x128,
            imgsz 640, conf BALL_CONF=0.10, device 0). GT karesinde EN YUKSEK GUVENLI aday = tahmin.
            (Saha maskesi UYGULANMAZ. Ek bilgi olarak 'ham_saha' = extract_v2'nin saha-ici suzgeciyle.)
  sistem  : extract_v2 akisi (saha maskesi ile aday suzme) -> saha_kalibrasyon.py homografisi (cizgi
            inceltmeli) -> events_v2.py top izi (fiziksel pencere, yeniden yakalama dogrulamasi, beyaz
            nokta kurali, MAX_INTERP_GAP dogrusal doldurma). Her GT karesinin +-3 sn penceresi sirali
            islenir (cakisanlar birlestirilir), iz pencere basinda "kayip" baslar. GT karesindeki
            doldurma sonrasi konum = tahmin, NaN ise "top yok".

KOD KAYNAKLARI (modul seviyesi betik olduklari icin fonksiyon olarak cagrilamiyor, AYNEN kopyalandi):
  - sabitler: extract_v2.py (BALL_CONF, MODEL, DEVICE, GREEN_LOW/HIGH, FIELD_KERNEL, CLS_BALL) ve
    events_v2.py AYARLAR blogu (MAX_BALL_JUMP, MAX_INTERP_GAP, MAX_BALL_SPEED_MS, BALL_MARGIN_M,
    PENCERE_TABAN_M, TOP_KAYIP_SN, DOGRULAMA_KARE, ANINDA_KABUL_GUVEN, SPOT_RADIUS_M, SPOT_TAKIP_M)
    kaynak dosyalardan ast ile OKUNUR (kopya deger yok).
  - field_mask / inside_field        <- extract_v2.py satir 73-92
  - aday yazimi (yuvarlama, saha ici) <- extract_v2.py satir 151-158
  - Homografi (kare basina)           <- saha_kalibrasyon.py satir 87-139 (Homografi sinifi)
  - saha disi aday eleme              <- events_v2.py satir 101-132 ("0) SAHA DISI TOP ADAYLARINI ELEME")
  - top izi + doldurma                <- events_v2.py satir 162-273 ("1) TOP IZI", ball DataFrame ve
                                         MAX_INTERP_GAP doldurmasi dahil)  [top_izi() icinde; mantik
                                         degistirilmedi, yalniz fonksiyona sarildi]
Esdegerlik testi: python olcum22_top.py --esdeger

Kullanim:
  python olcum22_top.py                      # tum: iki mac, iki seviye (onbellekten devam eder)
  python olcum22_top.py --mac barcelona --kucuk 10    # sure olcumu: ilk 10 GT penceresi, sonuc yazmaz
  python olcum22_top.py --mac eng_jpn --yalniz-tara   # yalnizca tarama (onbellek doldur)
  python olcum22_top.py --yalniz-rapor       # tarama yapmadan, onbellekten rapor/gorsel uret
  python olcum22_top.py --yeniden            # onbellegi yok say
Cikti: olcum22_top/ (sonuc.json, ozet.md, tahminler_<mac>_<seviye>.csv, gorsel/, onbellek/, ilerleme.txt)
"""
import argparse
import ast
import json
import math
import os
import pickle
import sys
import time

import cv2
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)

from etiket_ortak import MACLAR, KareOkuyucu, video_yolu            # noqa: E402
from test_kilidi import kare_kilitli, kilit_kontrol                 # noqa: E402

OUT_DIR = os.path.join(HERE, "olcum22_top")
CACHE_DIR = os.path.join(OUT_DIR, "onbellek")
GORSEL_DIR = os.path.join(OUT_DIR, "gorsel")
SET_DIR = os.path.join(HERE, "olcum_setleri")
PENCERE_SN = 3.0


# ---------------------------------------------------------------- sabitler (kaynaktan OKUNUR)
def _sabitler(dosya, adlar):
    tree = ast.parse(open(os.path.join(HERE, dosya), encoding="utf-8").read())
    out = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) \
                and n.targets[0].id in adlar:
            out[n.targets[0].id] = ast.literal_eval(n.value)
    eksik = set(adlar) - set(out)
    assert not eksik, f"{dosya}: bulunamayan sabit {eksik}"
    return out


EX = _sabitler("extract_v2.py", ["MODEL", "DEVICE", "BALL_CONF", "PLAYER_CONF"])
_ex_src = open(os.path.join(HERE, "extract_v2.py"), encoding="utf-8").read()
assert "CLS_PLAYER, CLS_GK, CLS_REF, CLS_BALL = 0, 1, 2, 3" in _ex_src
CLS_BALL = 3
assert "slice_wh=(640, 640), overlap_wh=(128, 128)" in _ex_src and "imgsz=640" in _ex_src
assert "classes=[CLS_BALL], conf=BALL_CONF" in _ex_src
MODEL, DEVICE, BALL_CONF = EX["MODEL"], EX["DEVICE"], EX["BALL_CONF"]
GREEN_LOW = np.array([30, 30, 30])        # extract_v2.py: GREEN_LOW/HIGH/FIELD_KERNEL
GREEN_HIGH = np.array([90, 255, 255])
FIELD_KERNEL = np.ones((25, 25), np.uint8)
assert "GREEN_LOW = np.array([30, 30, 30])" in _ex_src and "GREEN_HIGH = np.array([90, 255, 255])" in _ex_src
assert "FIELD_KERNEL = np.ones((25, 25), np.uint8)" in _ex_src

_EV_ADLAR = ["MAX_BALL_JUMP", "MAX_INTERP_GAP", "MAX_BALL_SPEED_MS", "BALL_MARGIN_M", "PENCERE_TABAN_M",
             "TOP_KAYIP_SN", "DOGRULAMA_KARE", "ANINDA_KABUL_GUVEN", "SPOT_RADIUS_M", "SPOT_TAKIP_M"]
EV = _sabitler("events_v2.py", _EV_ADLAR)
MAX_BALL_JUMP, MAX_INTERP_GAP, MAX_BALL_SPEED_MS = EV["MAX_BALL_JUMP"], EV["MAX_INTERP_GAP"], EV["MAX_BALL_SPEED_MS"]
BALL_MARGIN_M, PENCERE_TABAN_M, TOP_KAYIP_SN = EV["BALL_MARGIN_M"], EV["PENCERE_TABAN_M"], EV["TOP_KAYIP_SN"]
DOGRULAMA_KARE, ANINDA_KABUL_GUVEN = EV["DOGRULAMA_KARE"], EV["ANINDA_KABUL_GUVEN"]
SPOT_RADIUS_M, SPOT_TAKIP_M = EV["SPOT_RADIUS_M"], EV["SPOT_TAKIP_M"]

_sk = _sabitler("saha_kalibrasyon.py", ["PITCH_MODEL", "KP_CONF", "MIN_POINTS", "MAX_ERR_M", "MIN_SPREAD",
                                        "MAX_AGE", "REFINE", "MIN_COVERAGE"])
PITCH_MODEL, KP_CONF, MIN_POINTS, MAX_ERR_M = _sk["PITCH_MODEL"], _sk["KP_CONF"], _sk["MIN_POINTS"], _sk["MAX_ERR_M"]
MIN_SPREAD, MAX_AGE, REFINE, MIN_COVERAGE = _sk["MIN_SPREAD"], _sk["MAX_AGE"], _sk["REFINE"], _sk["MIN_COVERAGE"]


def ilerleme(msg):
    os.makedirs(OUT_DIR, exist_ok=True)
    satir = f"{time.strftime('%H:%M:%S')} {msg}"
    print(satir, flush=True)
    with open(os.path.join(OUT_DIR, "ilerleme.txt"), "a", encoding="utf-8") as f:
        f.write(satir + "\n")


# ---------------------------------------------------------------- extract_v2 kopyasi (saha maskesi)
def field_mask(frame):                                    # extract_v2.py: field_mask (aynen)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, GREEN_LOW, GREEN_HIGH)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, FIELD_KERNEL)
    contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    field = np.zeros_like(m)
    if contours:
        largest = max(contours, key=cv2.contourArea)
        cv2.drawContours(field, [largest], -1, 255, cv2.FILLED)
    return field


def inside_field(field, x, y):                            # extract_v2.py: inside_field (aynen)
    h, w = field.shape
    xi, yi = int(x), int(y)
    if 0 <= yi < h and 0 <= xi < w:
        return field[yi, xi] > 0
    return False


# ---------------------------------------------------------------- modeller (tembel yukleme)
_M = {}


def modeller():
    if not _M:
        import supervision as sv
        from ultralytics import YOLO
        ball_model = YOLO(MODEL)

        def ball_callback(image_slice):                   # extract_v2.py: ball_callback (aynen)
            r = ball_model.predict(image_slice, classes=[CLS_BALL], conf=BALL_CONF,
                                   imgsz=640, device=DEVICE, verbose=False)[0]
            return sv.Detections.from_ultralytics(r)

        _M["slicer"] = sv.InferenceSlicer(callback=ball_callback, slice_wh=(640, 640), overlap_wh=(128, 128))
        _M["pitch"] = YOLO(PITCH_MODEL)
    return _M


class Homografi:
    """saha_kalibrasyon.py satir 87-139: kare basina homografi (durum bilgisi: last_H, last_f)."""

    def __init__(self):
        from saha_geometri import VERTICES
        from saha_cizgi import line_mask, coverage, refine
        self.V, self.line_mask, self.coverage, self.refine = VERTICES, line_mask, coverage, refine
        self.model = modeller()["pitch"]
        self.last_H, self.last_f = None, None

    def kare(self, f, frame):
        VERTICES, line_mask, coverage, refine = self.V, self.line_mask, self.coverage, self.refine
        last_H, last_f = self.last_H, self.last_f
        H, n, err = None, 0, np.nan
        r = self.model(frame, verbose=False, device=DEVICE)[0]
        if r.keypoints is not None and r.keypoints.conf is not None and len(r.keypoints.xy):
            xy = r.keypoints.xy[0].cpu().numpy()
            conf = r.keypoints.conf[0].cpu().numpy()
            good = (conf > KP_CONF) & (xy[:, 0] > 1) & (xy[:, 1] > 1)
            n = int(good.sum())
            if n < MIN_POINTS:
                pass
            else:
                tgt = VERTICES[good]
                sv_ = np.linalg.svd(tgt - tgt.mean(axis=0), compute_uv=False)
                if sv_[1] / max(sv_[0], 1e-6) < MIN_SPREAD:
                    pass
                else:
                    Hc, _ = cv2.findHomography(xy[good], tgt, cv2.RANSAC, 100.0)
                    if Hc is None:
                        pass
                    else:
                        proj = cv2.perspectiveTransform(xy[good].reshape(-1, 1, 2), Hc).reshape(-1, 2)
                        err = float(np.mean(np.linalg.norm(proj - tgt, axis=1))) / 100
                        if err <= MAX_ERR_M:
                            H = Hc / Hc[2, 2]
        if REFINE:
            inits = [h for h in (H, last_H if (last_H is not None and f - last_f <= MAX_AGE) else None)
                     if h is not None]
            if inits:
                lines = line_mask(frame)
                covs = [coverage(*lines, h) for h in inits]
                init = inits[int(np.argmax(covs))]
                Hr, c0, c1, _ = refine(frame, init, lines=lines)
                if c1 >= MIN_COVERAGE:
                    H = Hr
        if H is not None:
            durum, self.last_H, self.last_f = 1, H, f
        elif last_H is not None and f - last_f <= MAX_AGE:
            durum, H = 2, last_H
        else:
            durum = 0
        return durum, H


def kare_isle(frame, f, hom, ham_aday_listesi):
    """extract_v2'deki top adayi uretimi (satir 151-158) + homografi. Doner: adaylar [(f,x1,y1,x2,y2,conf,saha_ici)]."""
    mod = modeller()
    field = field_mask(frame)
    balls = mod["slicer"](frame)
    satirlar = []
    if len(balls) > 0:
        for xyxy, conf in zip(balls.xyxy, balls.confidence):
            bx, by = (xyxy[0] + xyxy[2]) / 2, (xyxy[1] + xyxy[3]) / 2
            ic = bool(inside_field(field, bx, by))
            satirlar.append((f, *[round(float(v), 1) for v in xyxy], round(float(conf), 3), ic))
    ham_aday_listesi.extend(satirlar)
    return hom.kare(f, frame)


# ---------------------------------------------------------------- events_v2 top izi (aynen kopya)
def top_izi(cands, HOMO, frames, fps):
    """events_v2.py satir 101-132 ve 162-273: saha disi eleme + top izi + MAX_INTERP_GAP doldurma. Mantik aynen kopya;
    yalniz fonksiyona sarildi. cands: frame,x1,y1,x2,y2,conf (extract_v2 saha-ici suzgecinden gecmis, yuvarlanmis)."""
    from saha_geometri import L as PITCH_L, W as PITCH_W
    # ---- events_v2.py "0) SAHA DISI TOP ADAYLARINI ELEME" (homografi varsa dali) ----
    cx_all = ((cands["x1"] + cands["x2"]) / 2).to_numpy(np.float32)
    cy_all = ((cands["y1"] + cands["y2"]) / 2).to_numpy(np.float32)
    pxm = np.full(len(cands), np.nan)
    pym = np.full(len(cands), np.nan)
    for f, idx in cands.groupby("frame").indices.items():
        H = HOMO.get(int(f))
        if H is None:
            continue
        pts = np.column_stack((cx_all[idx], cy_all[idx])).reshape(-1, 1, 2)
        pp = cv2.perspectiveTransform(pts, H).reshape(-1, 2) / 100.0
        pxm[idx], pym[idx] = pp[:, 0], pp[:, 1]
    known = ~np.isnan(pxm)
    inside = ((pxm >= -BALL_MARGIN_M) & (pxm <= PITCH_L / 100 + BALL_MARGIN_M)
              & (pym >= -BALL_MARGIN_M) & (pym <= PITCH_W / 100 + BALL_MARGIN_M))
    outside = known & ~inside
    cands = cands[~outside].reset_index(drop=True)

    # ---- events_v2.py "1) TOP IZI" ----
    chosen = {}
    ball_stats = {"pencere_disi": 0, "beyaz_nokta": 0, "yeniden_yakalama": 0, "dogrulanmayan_aday": 0}
    from saha_geometri import PS as _PS
    SPOTS_M = np.array([[_PS / 100, PITCH_W / 200], [PITCH_L / 200, PITCH_W / 200],
                        [(PITCH_L - _PS) / 100, PITCH_W / 200]])
    by_frame = {}
    for f, g in cands.groupby("frame"):
        c = g[["x1", "y1", "x2", "y2", "conf"]].to_numpy()
        img = np.column_stack(((c[:, 0] + c[:, 2]) / 2, (c[:, 1] + c[:, 3]) / 2))
        H = HOMO.get(int(f))
        if H is not None:
            pm = cv2.perspectiveTransform(img.reshape(-1, 1, 2).astype(np.float32), H).reshape(-1, 2) / 100.0
            spot = np.linalg.norm(pm[:, None, :] - SPOTS_M[None, :, :], axis=2).min(axis=1) < SPOT_RADIUS_M
        else:
            pm, spot = None, np.zeros(len(c), bool)
        by_frame[int(f)] = (img, pm, c[:, 4], spot)

    trk_pm, trk_img, trk_f = None, None, None      # metrik iz
    tentative = []                                 # top kayipken aday izler
    last_xy, last_f = None, None                   # homografisiz yedek yontem
    for f in frames:
        item = by_frame.get(int(f))
        if item is None:
            continue
        img, pm, conf, spot = item

        if pm is None:                             # --- yedek: piksel tabanli eski yontem ---
            if last_xy is not None and f - last_f <= fps:
                d = np.linalg.norm(img - last_xy, axis=1)
                i = int(np.argmin(d))
                if d[i] > MAX_BALL_JUMP * (f - last_f):
                    continue
            else:
                i = int(np.argmax(conf))
            chosen[f] = img[i]
            last_xy, last_f = img[i], f
            continue

        lost = trk_f is None or (f - trk_f) > TOP_KAYIP_SN * fps
        if not lost:                               # --- top biliniyor: pencere icinde en yakin aday ---
            dt = (f - trk_f) / fps
            d = np.linalg.norm(pm - trk_pm, axis=1)
            in_win = d <= PENCERE_TABAN_M + MAX_BALL_SPEED_MS * dt
            normal = in_win & ~spot
            if normal.any():                       # once beyaz nokta OLMAYAN adaylar
                i = np.where(normal)[0][np.argmin(d[normal])]
                chosen[f] = img[i]
                trk_pm, trk_img, trk_f = pm[i], img[i], f
                ball_stats["beyaz_nokta"] += int((in_win & spot).sum())
                continue
            spot_ok = in_win & spot & (d <= SPOT_TAKIP_M)
            if spot_ok.any():
                i = np.where(spot_ok)[0][np.argmin(d[spot_ok])]
                chosen[f] = img[i]
            else:
                ball_stats["beyaz_nokta"] += int((in_win & spot).sum())
                ball_stats["pencere_disi"] += 1
            continue

        # --- top kayip: yeniden yakalama icin dogrulama ---
        ball_stats["beyaz_nokta"] += int(spot.sum())
        updated = set()
        for i in np.where(~spot)[0]:
            match = None
            for k, t in enumerate(tentative):
                dt = (f - t["f"]) / fps
                if k not in updated and 0 < dt <= 0.4 and \
                        np.linalg.norm(pm[i] - t["pm"]) <= PENCERE_TABAN_M + MAX_BALL_SPEED_MS * dt:
                    match = k
                    break
            if match is None:
                tentative.append(dict(pm=pm[i], f=f, hits=1, hist=[(f, img[i])], maxconf=conf[i]))
                updated.add(len(tentative) - 1)
            else:
                t = tentative[match]
                t.update(pm=pm[i], f=f, hits=t["hits"] + 1, maxconf=max(t["maxconf"], conf[i]))
                t["hist"].append((f, img[i]))
                updated.add(match)
        tentative = [t for t in tentative if (f - t["f"]) <= 0.4 * fps]
        ready = [t for t in tentative if t["hits"] >= DOGRULAMA_KARE or t["maxconf"] >= ANINDA_KABUL_GUVEN]
        if ready:
            t = max(ready, key=lambda t: (t["hits"], t["maxconf"]))
            for ff, ii in t["hist"]:               # dogrulanan izin onceki karelerini de geri doldur
                chosen[ff] = ii
            trk_pm, trk_img, trk_f = t["pm"], t["hist"][-1][1], f
            ball_stats["yeniden_yakalama"] += 1
            ball_stats["dogrulanmayan_aday"] += sum(1 for x in tentative if x is not t)
            tentative = []

    ball = pd.DataFrame(index=pd.Index(frames, name="frame"), columns=["bx", "by"], dtype=float)
    for f, (x, y) in chosen.items():
        ball.loc[f] = (x, y)
    ball["detected"] = ball["bx"].notna()

    isna = ball["bx"].isna()
    gap_len = isna.groupby((~isna).cumsum()).transform("sum")
    interp = ball[["bx", "by"]].interpolate(limit_area="inside")
    fill = isna & (gap_len <= MAX_INTERP_GAP) & interp["bx"].notna()
    ball.loc[fill, ["bx", "by"]] = interp.loc[fill]
    return ball, by_frame


def homo_dict(hrows):
    """homography.csv -> HOMO (events_v2.py satir 117-121: yalniz durum>0)."""
    return {int(f): np.array(h, np.float64).reshape(3, 3) for f, d, h in hrows if d > 0}


# ---------------------------------------------------------------- pencereler ve tarama
def gt_oku():
    from etiket_ortak import sha256
    beklenen = {r.split()[1]: r.split()[0] for r in open(os.path.join(SET_DIR, "etiket_hash.txt"), encoding="utf-8") if r.strip()}
    if sha256(os.path.join(SET_DIR, "top_gt.csv")) != beklenen.get("top_gt.csv"):
        raise SystemExit("HATA: top_gt.csv etiket_hash.txt ile eslesmiyor (dondurulmus GT degismis olabilir).")
    gt = pd.read_csv(os.path.join(SET_DIR, "top_gt.csv"))
    orn = pd.read_csv(os.path.join(SET_DIR, "ornek_top.csv"))
    df = gt.merge(orn[["mac", "kare", "tabaka", "fps"]], on=["mac", "kare"], how="left")
    assert df["tabaka"].notna().all(), "GT karesi ornek listesinde yok"
    df["duran"] = df["tabaka"].str.startswith("duran_top")
    return df.sort_values(["mac", "kare"]).reset_index(drop=True)


def parcalar(mac, gtk, fps, toplam_kare):
    """GT karelerinin +-3 sn pencereleri; kilitli kareler kirpilir; cakisanlar/bitisikler birlestirilir.
    Doner: (parca listesi [(f0,f1)], kirpma raporu)"""
    w = int(round(PENCERE_SN * fps))
    video = video_yolu(mac)
    aralik = []
    rapor = []
    for k in gtk:
        a, b = max(0, k - w), min(toplam_kare - 1, k + w)
        kilitli = [f for f in range(a, b + 1) if kare_kilitli(video, f, fps)]
        if kilitli:
            rapor.append(dict(mac=mac, gt_kare=int(k), pencere=(a, b), kilitli_kare=len(kilitli)))
            assert k not in kilitli
            ok = [f for f in range(a, b + 1) if not kare_kilitli(video, f, fps)]
            # GT karesini iceren bitisik parcayi koru
            lo = hi = k
            while lo - 1 in ok and lo - 1 >= a:
                lo -= 1
            while hi + 1 in ok and hi + 1 <= b:
                hi += 1
            a, b = lo, hi
        aralik.append((a, b))
    aralik.sort()
    out = []
    for a, b in aralik:
        if out and a <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    for a, b in out:                                   # son savunma: parca kilide degmesin
        kilit_kontrol(video, a / fps, (b + 1) / fps, "olcum22_top parca")
    return out, rapor


def parca_tara(mac, f0, f1, fps, kayit):
    """[f0,f1] karelerini oku, aday + homografi uret, pickle'a yaz."""
    video = video_yolu(mac)
    cap = cv2.VideoCapture(video)
    cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
    hom = Homografi()
    cands, hrows = [], []
    t0 = time.time()
    for f in range(f0, f1 + 1):
        if kare_kilitli(video, f, fps):
            raise SystemExit(f"TEST KILIDI: {mac} kare {f}")
        ok, frame = cap.read()
        if not ok:
            break
        durum, H = kare_isle(frame, f, hom, cands)
        hrows.append((f, durum, (H.ravel().tolist() if H is not None else [np.nan] * 9)))
    cap.release()
    veri = dict(mac=mac, f0=f0, f1=f1, fps=fps, cands=cands, hrows=hrows, sure=time.time() - t0)
    tmp = kayit + ".tmp"
    pickle.dump(veri, open(tmp, "wb"))
    os.replace(tmp, kayit)
    return veri


def tara(mac, kucuk=None, yeniden=False):
    gt = gt_oku()
    g = gt[gt["mac"] == mac]
    cap = cv2.VideoCapture(video_yolu(mac))
    fps = cap.get(cv2.CAP_PROP_FPS)
    toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    par, rapor = parcalar(mac, g["kare"].tolist(), fps, toplam)
    if kucuk:
        par = par[:kucuk]
    os.makedirs(CACHE_DIR, exist_ok=True)
    top_kare = sum(b - a + 1 for a, b in par)
    ilerleme(f"{mac}: {len(par)} parca, {top_kare} kare taranacak (kucuk={kucuk})")
    yapilan, t0 = 0, time.time()
    for i, (a, b) in enumerate(par):
        kayit = os.path.join(CACHE_DIR, f"{mac}_{a}_{b}.pkl")
        if os.path.exists(kayit) and not yeniden:
            yapilan += b - a + 1
            continue
        v = parca_tara(mac, a, b, fps, kayit)
        yapilan += b - a + 1
        gecen = time.time() - t0
        ilerleme(f"{mac} parca {i + 1}/{len(par)} [{a},{b}] {b - a + 1} kare, {v['sure']:.0f} sn "
                 f"({(b - a + 1) / v['sure']:.2f} kare/sn)")
    return par, rapor, fps


# ---------------------------------------------------------------- tahminler
def tahminleri_uret(mac, par, fps):
    """Onbellekten iki seviye + ham_saha icin kare bazli tahmin. Doner: dict seviye -> {kare: (x,y,conf)|None}"""
    gt = gt_oku()
    g = gt[gt["mac"] == mac]
    gtk = set(g["kare"].tolist())
    out = {"ham": {}, "ham_saha": {}, "sistem": {}, "isinma": {}}
    w = int(round(PENCERE_SN * fps))
    for a, b in par:
        v = pickle.load(open(os.path.join(CACHE_DIR, f"{mac}_{a}_{b}.pkl"), "rb"))
        cdf = pd.DataFrame(v["cands"], columns=["frame", "x1", "y1", "x2", "y2", "conf", "ic"])
        for k in [k for k in gtk if a <= k <= b]:
            c = cdf[cdf["frame"] == k]
            for ad, cc in (("ham", c), ("ham_saha", c[c["ic"]])):
                if len(cc):
                    j = int(np.argmax(cc["conf"].to_numpy()))
                    r = cc.iloc[j]
                    out[ad][k] = ((r.x1 + r.x2) / 2, (r.y1 + r.y2) / 2, float(r.conf))
                else:
                    out[ad][k] = None
        sc = cdf[cdf["ic"]][["frame", "x1", "y1", "x2", "y2", "conf"]].reset_index(drop=True)
        HOMO = homo_dict(v["hrows"])
        frames = np.arange(a, b + 1)
        ball, by_frame = top_izi(sc, HOMO, frames, v["fps"])
        for k in [k for k in gtk if a <= k <= b]:
            bx, by_ = ball.at[k, "bx"], ball.at[k, "by"]
            if np.isnan(bx):
                out["sistem"][k] = None
                continue
            conf = float("nan")                       # secilen adayin guveni (yalniz gercek tespit karelerinde)
            it = by_frame.get(int(k))
            if it is not None:
                img, _, cf, _ = it
                m = np.where((np.abs(img[:, 0] - bx) < 1e-6) & (np.abs(img[:, 1] - by_) < 1e-6))[0]
                if len(m):
                    conf = float(cf[m[0]])
            out["sistem"][k] = (float(bx), float(by_), conf)
        # isinma kontrolu: birlesik parcada GT karesinden once k-a kare isinma var; iz tam [k-w, k+w] ile yeniden kurulur
        for k in [k for k in gtk if a <= k <= b]:
            k0, k1 = max(a, k - w), min(b, k + w)
            alt = sc[(sc["frame"] >= k0) & (sc["frame"] <= k1)].reset_index(drop=True)
            ball2, _ = top_izi(alt, {f: H for f, H in HOMO.items() if k0 <= f <= k1}, np.arange(k0, k1 + 1), v["fps"])
            p1, p2 = out["sistem"][k], (None if np.isnan(ball2.at[k, "bx"]) else (float(ball2.at[k, "bx"]), float(ball2.at[k, "by"])))
            ayni = (p1 is None and p2 is None) or (p1 is not None and p2 is not None and
                                                    abs(p1[0] - p2[0]) < 1e-6 and abs(p1[1] - p2[1]) < 1e-6)
            out["isinma"][k] = dict(isinma_kare=int(k - a), ayni=bool(ayni))
    return out


# ---------------------------------------------------------------- istatistik
def wilson(p, n, z=1.959964):
    if n == 0:
        return (float("nan"), float("nan"))
    ph = p / n
    d = 1 + z * z / n
    m = (ph + z * z / (2 * n)) / d
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0.0, m - h), min(1.0, m + h))


def oran(pay, payda):
    lo, hi = wilson(pay, payda)
    return dict(pay=int(pay), payda=int(payda), oran=(pay / payda if payda else None), wilson_alt=lo, wilson_ust=hi)


def olc(df, esik_px):
    """df: kare bazli tahmin satirlari (gt_durum, mesafe_px, var). Doner: oranlar sozlugu."""
    gor = df[df["gt_durum"] == "gorunur"]
    gmz = df[df["gt_durum"] == "gorunmuyor"]
    n = len(gor)
    var = gor["tahmin_var"]
    d = gor["mesafe_px"]
    isabet = int((var & (d <= esik_px)).sum())
    yanlis = int((var & (d > esik_px)).sum())
    kacirma = int((~var).sum())
    assert isabet + yanlis + kacirma == n
    out = dict(esik_px=round(float(esik_px), 3),
               isabet=oran(isabet, n), yanlis_yer=oran(yanlis, n), kacirma=oran(kacirma, n),
               gorunmuyor_yanlis_top=oran(int(gmz["tahmin_var"].sum()), len(gmz)))
    bad = gor[var & (d > esik_px)]["mesafe_px"]
    out["hata_medyan_isabetsiz_px"] = float(bad.median()) if len(bad) else None
    out["hata_medyan_tahminli_gorunur_px"] = float(d[var].median()) if var.any() else None
    return out


def kirilimlar(df):
    return {"tum": df, "duran_top": df[df["duran"]], "duran_haric": df[~df["duran"]]}


# ---------------------------------------------------------------- rapor
def tahmin_df(mac, seviye, tahmin):
    gt = gt_oku()
    g = gt[gt["mac"] == mac]
    rows = []
    for r in g.itertuples():
        t = tahmin.get(r.kare)
        var = t is not None
        tx, ty, cf = (t if var else (np.nan, np.nan, np.nan))
        gx = float(r.x) if r.durum == "gorunur" else np.nan
        gy = float(r.y) if r.durum == "gorunur" else np.nan
        dist = float(math.hypot(tx - gx, ty - gy)) if (var and r.durum == "gorunur") else np.nan
        rows.append(dict(mac=mac, kare=int(r.kare), tabaka=r.tabaka, duran=bool(r.duran), gt_durum=r.durum,
                         gt_x=gx, gt_y=gy, tahmin_x=tx, tahmin_y=ty, guven=cf, mesafe_px=dist, tahmin_var=var))
    return pd.DataFrame(rows)


def sonuc_etiketi(r, esik):
    if r.gt_durum == "emin_degil":
        return "emin_degil"
    if r.gt_durum == "gorunmuyor":
        return "yanlis_top" if r.tahmin_var else "dogru_yok"
    if not r.tahmin_var:
        return "kacirma"
    return "isabet" if r.mesafe_px <= esik else "yanlis_yer"


def gorsel_uret(mac, seviye, df, esik=10.0, n=10):
    os.makedirs(GORSEL_DIR, exist_ok=True)
    gor = df[df["gt_durum"] == "gorunur"]
    turler = {"yanlis_yer": gor[gor["tahmin_var"] & (gor["mesafe_px"] > esik)],
              "kacirma": gor[~gor["tahmin_var"]]}
    ok = KareOkuyucu(mac)
    yazilan = []
    for tur, d in turler.items():
        d = d.sort_values("kare").reset_index(drop=True)
        if len(d) > n:                                   # deterministik: esit aralikli n tane
            d = d.iloc[np.unique(np.round(np.linspace(0, len(d) - 1, n)).astype(int))]
        for r in d.itertuples():
            img = ok.oku(int(r.kare)).copy()               # KareOkuyucu kilidi kontrol eder
            H, W = img.shape[:2]
            gx, gy = int(round(r.gt_x)), int(round(r.gt_y))
            cv2.circle(img, (gx, gy), 14, (0, 255, 0), 2)
            if r.tahmin_var:
                px_, py_ = int(round(r.tahmin_x)), int(round(r.tahmin_y))
                cv2.drawMarker(img, (px_, py_), (0, 0, 255), cv2.MARKER_TILTED_CROSS, 18, 2)
            # inset: GT etrafinda 4x buyutme
            R = 40
            pad = cv2.copyMakeBorder(img, R, R, R, R, cv2.BORDER_CONSTANT)
            parca = pad[gy:gy + 2 * R, gx:gx + 2 * R]
            ins = cv2.resize(parca, (240, 240), interpolation=cv2.INTER_NEAREST)
            cv2.rectangle(ins, (0, 0), (239, 239), (0, 255, 255), 2)
            noktalar = [(gx, gy)] + ([(px_, py_)] if r.tahmin_var else [])
            koseler = [(W - 250, 50), (10, 50), (W - 250, H - 250), (10, H - 250)]
            if gx >= W / 2:
                koseler = [koseler[1], koseler[0], koseler[3], koseler[2]]
            ix, iy = next(((x0, y0) for x0, y0 in koseler
                           if not any(x0 - 20 <= px <= x0 + 260 and y0 - 20 <= py <= y0 + 260 for px, py in noktalar)),
                          koseler[0])
            img[iy:iy + 240, ix:ix + 240] = ins
            bant = np.zeros((40, W, 3), np.uint8)
            m = f"mesafe {r.mesafe_px:.1f}px" if r.tahmin_var else "tahmin yok"
            g_ = f"guven {r.guven:.2f}" if (r.tahmin_var and not np.isnan(r.guven)) else "guven -"
            cv2.putText(bant, f"{mac} {seviye} {tur} kare {int(r.kare)} | {m} | {g_} | yesil=GT kirmizi X=tahmin",
                        (8, 26), 0, 0.6, (0, 255, 255), 1)
            img = np.vstack([bant, img])
            yol = os.path.join(GORSEL_DIR, f"{mac}_{seviye}_{tur}_{int(r.kare)}.jpg")
            cv2.imwrite(yol, img, [cv2.IMWRITE_JPEG_QUALITY, 90])
            yazilan.append(os.path.basename(yol))
    return yazilan


def pct(o):
    return "-" if o["oran"] is None else f"%{100 * o['oran']:.1f}"


def hucre(o):
    if o["oran"] is None:
        return "-"
    return f"{o['pay']}/{o['payda']} = %{100 * o['oran']:.1f} [%{100 * o['wilson_alt']:.0f}-%{100 * o['wilson_ust']:.0f}]"


def rapor_yaz(sonuc, meta):
    L = []
    L.append("# OLCUM_22 - Top tespiti (ham dedektor ve sistem top izi)\n")
    L.append(meta["yontem"])
    L.append("")
    for esik_ad, esik_baslik in (("native_10", "10 px (videonun kendi pikseli)"),
                                 ("native_5", "5 px (videonun kendi pikseli)"),
                                 ("p1080_10", "10 px @1080p (t_1080 = 10 * yukseklik/1080)"),
                                 ("p1080_5", "5 px @1080p (t_1080 = 5 * yukseklik/1080)")):
        L.append(f"## Esik: {esik_baslik}\n")
        for kir, kad in (("tum", "Tum ornekler (150/mac)"), ("duran_top", "Yalniz duran_top tabakasi (15/mac)"),
                         ("duran_haric", "duran_top haric (zaman tabakasi, 135/mac)")):
            L.append(f"### {kad}\n")
            L.append("| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | "
                     "Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |")
            L.append("|---|---|---|---|---|---|---|---|---|---|")
            for mac in sonuc["mac"]:
                mm = sonuc["mac"][mac]
                for sev in ("ham", "sistem", "ham_saha"):
                    o = mm["seviye"][sev][kir][esik_ad]
                    ad = {"ham": "ham dedektor", "sistem": "sistem (iz)", "ham_saha": "ham+saha maskesi (ek)"}[sev]
                    med = o["hata_medyan_isabetsiz_px"]
                    L.append(f"| {mac} | {mm['genislik']}x{mm['yukseklik']} | {o['esik_px']} | {ad} | "
                             f"{o['isabet']['payda']} | {hucre(o['isabet'])} | {hucre(o['yanlis_yer'])} | "
                             f"{hucre(o['kacirma'])} | {hucre(o['gorunmuyor_yanlis_top'])} | "
                             f"{'-' if med is None else f'{med:.1f}'} |")
            L.append("")
    L.append("## Isinma kontrolu (sistem seviyesi)\n")
    L.append("Cakisan +-3 sn pencereleri birlestirildigi icin GT karesinden onceki isinma suresi karelere gore degisir. Her GT karesi "
             "icin top izi ayni onbellek adaylari ve homografiyle tam +-3 sn penceresinde yeniden kuruldu ve birlesik parcanin sonucuyla "
             "karsilastirildi. Homografinin isinmaya duyarliligi bu kontrolun disinda: homografi parca boyunca sirali hesaplandi.\n")
    L.append("| Mac | GT karesi | Isinma > 3 sn | Isinma medyan (kare) | Isinma min-maks (kare) | Tam +-3 sn pencereyle farkli konum |")
    L.append("|---|---|---|---|---|---|")
    for mac in sonuc["mac"]:
        i_ = sonuc["mac"][mac]["isinma"]
        L.append(f"| {mac} | {i_['gt_kare']} | {i_['uzun_3sn']} | {i_['medyan_kare']:.0f} | {i_['min_kare']}-{i_['maks_kare']} | "
                 f"{i_['tam_pencere_ile_farkli']} |")
    L.append("")
    L.append("## Insan ust siniri bilgisi: GT'de topun gorunur oldugu kare orani\n")
    L.append("Gorunur orani paydasi tum ornekler (emin_degil dahil); asil oranlarda emin_degil her iki paydadan cikarildi.\n")
    L.append("| Mac | Kirilim | Gorunur | Gorunmuyor | Emin degil | Gorunur orani [Wilson] |")
    L.append("|---|---|---|---|---|---|")
    for mac in sonuc["mac"]:
        for kir in ("tum", "duran_top", "duran_haric"):
            u = sonuc["mac"][mac]["gt_sayilari"][kir]
            L.append(f"| {mac} | {kir} | {u['gorunur']} | {u['gorunmuyor']} | {u['emin_degil']} | {hucre(u['gorunur_orani'])} |")
    L.append("")
    return "\n".join(L)


def sonuc_hesapla(maclar_par):
    sonuc = {"mac": {}}
    tum = {}
    for mac, (par, fps) in maclar_par.items():
        tahmin = tahminleri_uret(mac, par, fps)
        cap = cv2.VideoCapture(video_yolu(mac))
        W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cap.release()
        isn = tahmin["isinma"]
        uz = np.array([v["isinma_kare"] for v in isn.values()])
        mm = dict(genislik=W, yukseklik=H, fps=fps, seviye={}, gt_sayilari={},
                  isinma=dict(gt_kare=len(isn), uzun_3sn=int((uz > int(round(PENCERE_SN * fps))).sum()),
                              medyan_kare=float(np.median(uz)), maks_kare=int(uz.max()), min_kare=int(uz.min()),
                              tam_pencere_ile_farkli=int(sum(not v["ayni"] for v in isn.values()))))
        esikler = {"native_5": 5.0, "native_10": 10.0, "p1080_5": 5.0 * H / 1080, "p1080_10": 10.0 * H / 1080}
        for sev in ("ham", "ham_saha", "sistem"):
            df = tahmin_df(mac, sev, tahmin[sev])
            tum[(mac, sev)] = df
            mm["seviye"][sev] = {kir: {ad: olc(d, e) for ad, e in esikler.items()} for kir, d in kirilimlar(df).items()}
            out = df.copy()
            out["sonuc"] = [sonuc_etiketi(r, 10.0) for r in out.itertuples()]
            out["sonuc_5px"] = [sonuc_etiketi(r, 5.0) for r in out.itertuples()]
            out = out.rename(columns={"tahmin_var": "tahmin_var"})
            out[["mac", "kare", "tabaka", "gt_durum", "gt_x", "gt_y", "tahmin_x", "tahmin_y", "guven",
                 "mesafe_px", "sonuc", "sonuc_5px"]].to_csv(
                os.path.join(OUT_DIR, f"tahminler_{mac}_{sev}.csv"), index=False)
        df0 = tum[(mac, "ham")]
        for kir, d in kirilimlar(df0).items():
            nv, ng, nu = (int((d["gt_durum"] == s).sum()) for s in ("gorunur", "gorunmuyor", "emin_degil"))
            mm["gt_sayilari"][kir] = dict(gorunur=nv, gorunmuyor=ng, emin_degil=nu, toplam=len(d),
                                          gorunur_orani=oran(nv, len(d)))
        sonuc["mac"][mac] = mm
    return sonuc, tum


# ---------------------------------------------------------------- esdegerlik testi
def esdeger_testi():
    """(1) top izi: mevcut calismalarin ball_candidates.csv + homography.csv -> top_izi() == ball_track.csv
       (2) tarama asamasi: ilk N karede aday + homografi uretimi mevcut calisma dosyalariyla karsilastirilir."""
    sonuc = {"top_izi": {}, "tarama": {}}
    for tag in ("barca_60_180", "yeni_300", "yeni_1000", "yeni_2000"):
        d = os.path.join(HERE, "olcum21a", tag)
        meta = json.load(open(os.path.join(d, "meta.json")))
        fps = meta["fps"]
        frames = np.arange(meta["start_frame"], meta["end_frame"])
        cands = pd.read_csv(os.path.join(d, "ball_candidates.csv"))
        hdf = pd.read_csv(os.path.join(d, "homography.csv"))
        hdf = hdf[hdf["durum"] > 0]
        HOMO = dict(zip(hdf["frame"].astype(int), hdf[[f"h{i}" for i in range(9)]].to_numpy(np.float64).reshape(-1, 3, 3)))
        ball, _ = top_izi(cands, HOMO, frames, fps)
        ref = pd.read_csv(os.path.join(d, "ball_track.csv")).set_index("frame")
        ref = ref.reindex(frames)
        bx, by_ = ball["bx"].to_numpy(), ball["by"].to_numpy()
        rx, ry = ref["bx"].to_numpy(), ref["by"].to_numpy()
        nan_fark = int((np.isnan(bx) != np.isnan(rx)).sum())
        ikisi = ~np.isnan(bx) & ~np.isnan(rx)
        deg_fark = int((ikisi & ((np.abs(bx - rx) > 1e-6) | (np.abs(by_ - ry) > 1e-6))).sum())
        sonuc["top_izi"][tag] = dict(kare=len(frames), nan_uyusmazligi=nan_fark, konum_farki=deg_fark,
                                     toplam_fark=nan_fark + deg_fark,
                                     top_bilinen=int((~np.isnan(rx)).sum()))
        ilerleme(f"esdeger top_izi {tag}: {len(frames)} kare, fark = {nan_fark + deg_fark} "
                 f"(nan {nan_fark}, konum {deg_fark}); top bilinen kare {int((~np.isnan(rx)).sum())}")
    # tarama asamasi: Barcelona 60-180 ve Ing-Jap yeni_300 (1080p) ilk 40 kare
    for tag, mac_ in (("barca_60_180", "barcelona"), ("yeni_300", "eng_jpn")):
        sonuc["tarama" if mac_ == "barcelona" else "tarama_eng_jpn"] = _tarama_esdeger(tag, mac_, 40)
    json.dump(sonuc, open(os.path.join(OUT_DIR, "esdeger.json"), "w"), indent=2)
    return sonuc


def _tarama_esdeger(tag, mac, N):
    d = os.path.join(HERE, "olcum21a", tag)
    meta = json.load(open(os.path.join(d, "meta.json")))
    f0 = meta["start_frame"]
    video = video_yolu(mac)
    fps = cv2.VideoCapture(video).get(cv2.CAP_PROP_FPS)
    kilit_kontrol(video, f0 / fps, (f0 + N) / fps, "olcum22_top esdegerlik")
    cap = cv2.VideoCapture(video)
    cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
    hom = Homografi()
    cand, hr = [], []
    for f in range(f0, f0 + N):
        if kare_kilitli(video, f, fps):
            raise SystemExit(f"TEST KILIDI: {mac} kare {f}")
        ok, frame = cap.read()
        if not ok:
            raise SystemExit(f"HATA: {mac} kare {f} okunamadi")
        durum, H = kare_isle(frame, f, hom, cand)
        hr.append((f, durum, H))
    cap.release()
    refc = pd.read_csv(os.path.join(d, "ball_candidates.csv"))
    refc = refc[(refc["frame"] >= f0) & (refc["frame"] < f0 + N)]
    mine = pd.DataFrame([c[:6] for c in cand if c[6]], columns=["frame", "x1", "y1", "x2", "y2", "conf"])
    ka = set(map(tuple, refc.round(3).to_numpy().tolist()))
    kb = set(map(tuple, mine.round(3).to_numpy().tolist()))
    refh = pd.read_csv(os.path.join(d, "homography.csv")).set_index("frame")
    hdurum_fark = 0
    hmax = 0.0
    for f, durum, H in hr:
        if int(refh.at[f, "durum"]) != durum:
            hdurum_fark += 1
            continue
        if H is not None:
            r_ = refh.loc[f, [f"h{i}" for i in range(9)]].to_numpy(np.float64).reshape(3, 3)
            hmax = max(hmax, float(np.abs(r_ - H).max()))
    t = dict(kare=N, aday_ref=len(ka), aday_benim=len(kb), yalniz_ref=len(ka - kb), yalniz_benim=len(kb - ka),
             aday_satir_ref=len(refc), aday_satir_benim=len(mine),
             homografi_durum_farki=hdurum_fark, homografi_maks_mutlak_fark=hmax)
    ilerleme(f"esdeger tarama ({mac} kare {f0}-{f0 + N - 1}): {t}")
    return t


# ---------------------------------------------------------------- ana
def main():
    ap = argparse.ArgumentParser(description="Top tespiti olcumu (olcum22)")
    ap.add_argument("--mac", choices=list(MACLAR), default=None, help="yalniz bu mac (varsayilan: ikisi)")
    ap.add_argument("--seviye", choices=["ham", "sistem", "hepsi"], default="hepsi",
                    help="rapor/gorsel seviyesi (tarama her iki seviye icin ortaktir)")
    ap.add_argument("--kucuk", type=int, default=None, help="yalniz ilk N parcayi tara (sure olcumu); rapor yazmaz")
    ap.add_argument("--yalniz-tara", action="store_true")
    ap.add_argument("--yalniz-rapor", action="store_true", help="tarama yapmadan onbellekten rapor uret")
    ap.add_argument("--yeniden", action="store_true", help="onbellegi yok say")
    ap.add_argument("--devam", action="store_true", help="(varsayilan davranis) onbellekteki parcalari atla")
    ap.add_argument("--esdeger", action="store_true", help="esdegerlik testini calistir ve cik")
    a = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    if a.esdeger:
        esdeger_testi()
        return
    maclar = [a.mac] if a.mac else list(MACLAR)
    par_d, kirpma, sureler = {}, [], {}
    for mac in maclar:
        t0 = time.time()
        if a.yalniz_rapor:
            gt = gt_oku()
            cap = cv2.VideoCapture(video_yolu(mac))
            fps = cap.get(cv2.CAP_PROP_FPS)
            toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.release()
            par, rapor = parcalar(mac, gt[gt["mac"] == mac]["kare"].tolist(), fps, toplam)
        else:
            par, rapor, fps = tara(mac, a.kucuk, a.yeniden)
        par_d[mac] = (par, fps)
        kirpma += rapor
        sureler[mac] = time.time() - t0
    if a.kucuk or a.yalniz_tara:
        ilerleme(f"tarama bitti (rapor yazilmadi). sureler {sureler}")
        return
    sonuc, tum = sonuc_hesapla(par_d)
    sonuc["kirpilan_pencereler"] = kirpma
    sonuc["parca_sayisi"] = {m: len(p[0]) for m, p in par_d.items()}
    sonuc["parca_toplam_kare"] = {m: int(sum(b - a_ + 1 for a_, b in p[0])) for m, p in par_d.items()}
    sonuc["sabitler"] = dict(extract_v2=dict(MODEL=MODEL, DEVICE=DEVICE, BALL_CONF=BALL_CONF, slice="640x640", overlap="128x128",
                                             imgsz=640, sinif=CLS_BALL), events_v2=EV, saha_kalibrasyon=_sk, pencere_sn=PENCERE_SN)
    es = os.path.join(OUT_DIR, "esdeger.json")
    sonuc["esdegerlik_testi"] = json.load(open(es)) if os.path.exists(es) else None
    # tarama sureleri (onbellekten)
    ts = {}
    for mac in par_d:
        top = 0.0
        for a_, b_ in par_d[mac][0]:
            top += pickle.load(open(os.path.join(CACHE_DIR, f"{mac}_{a_}_{b_}.pkl"), "rb"))["sure"]
        ts[mac] = top
    sonuc["tarama_sure_sn"] = ts
    # gorseller
    gors = {}
    for mac in par_d:
        for sev in ("ham", "sistem"):
            if a.seviye in (sev, "hepsi"):
                gors[f"{mac}_{sev}"] = gorsel_uret(mac, sev, tum[(mac, sev)])
    sonuc["gorseller"] = gors
    json.dump(sonuc, open(os.path.join(OUT_DIR, "sonuc.json"), "w"), indent=2, default=float)

    esd = sonuc["esdegerlik_testi"]
    esd_txt = "Esdegerlik testi henuz calistirilmadi."
    if esd:
        parc = "; ".join(f"{t}: {v['kare']} karede {v['toplam_fark']} fark" for t, v in esd["top_izi"].items())
        ta = esd["tarama"]
        esd_txt = (f"Esdegerlik testi (top izi): mevcut calismalarin (olcum21a/*) ball_candidates.csv + homography.csv girdisiyle "
                   f"top_izi() cikti ball_track.csv ile kare kare karsilastirildi: {parc}. "
                   f"Tarama asamasi (aday + homografi, Barcelona {ta['kare']} kare): mevcut calismada {ta['aday_ref']} aday, bende "
                   f"{ta['aday_benim']}; yalniz-referans {ta['yalniz_ref']}, yalniz-benim {ta['yalniz_benim']}; homografi durum farki "
                   f"{ta['homografi_durum_farki']} kare, homografi matrisi maks mutlak fark {ta['homografi_maks_mutlak_fark']:.3g}.")
        tj = esd.get("tarama_eng_jpn")
        esd_txt += (f" Ing-Jap 1080p tarama ({tj['kare']} kare, olcum21a/yeni_300): referans {tj['aday_satir_ref']} aday satiri, bende "
                    f"{tj['aday_satir_benim']}; yalniz-referans {tj['yalniz_ref']}, yalniz-benim {tj['yalniz_benim']}; homografi durum farki "
                    f"{tj['homografi_durum_farki']}, matris maks fark {tj['homografi_maks_mutlak_fark']:.3g}." if tj else
                    " Ing-Jap 1080p tarama esdegerligi calistirilmadi.")
    emin = {m: int((tum[(m, 'ham')]['gt_durum'] == 'emin_degil').sum()) for m in par_d}
    krp = ("Kirpilan pencere yok (hicbir +-3 sn penceresi kilitli araliga degmedi)." if not kirpma
           else f"Kirpilan pencereler: {kirpma}")
    yontem = (
        "**Yontem.** GT: olcum_setleri/top_gt.csv (x,y videonun kendi pikseli; emin_degil karesi gorunur ve gorunmuyor paydalarindan "
        f"cikarildi, sayisi: {emin}). Orneklem: ornek_top.csv (zaman_* ve duran_top_* tabakalari). "
        f"Ham dedektor: extract_v2.py'deki top dedektoru birebir (best.pt, sinif 3, supervision InferenceSlicer 640x640/overlap 128x128, "
        f"imgsz 640, conf {BALL_CONF}, device {DEVICE}); GT karesinde en yuksek guvenli aday = tahmin, aday yoksa top yok; saha maskesi "
        "uygulanmaz (ek satir 'ham+saha maskesi' extract_v2'nin saha-ici suzgecini uygular). "
        "Sistem: extract_v2 aday uretimi (saha maskesi suzgeci) -> saha_kalibrasyon.py homografisi (cizgi inceltmeli, kare basina) -> "
        "events_v2.py top izi (saha disi eleme, fiziksel arama penceresi PENCERE_TABAN_M + MAX_BALL_SPEED_MS*dt, TOP_KAYIP_SN sonrasi "
        "DOGRULAMA_KARE ile yeniden yakalama, beyaz nokta kurali, MAX_INTERP_GAP dogrusal doldurma). Bu betikler modul seviyesinde "
        "calistigi icin fonksiyon olarak cagrilamadi; ilgili kod AYNEN kopyalandi (satir araliklari olcum22_top.py basinda), sabitler "
        "kaynak dosyalardan ast ile okundu. Her GT karesi icin +-3 sn penceresi sirali islendi (cakisan pencereler birlestirildi; "
        f"parca sayisi {sonuc['parca_sayisi']}, toplam kare {sonuc['parca_toplam_kare']}); homografi ve iz her parca basinda sifirdan baslar "
        "(iz 'kayip'). Oyuncu tespiti/takip bu olcum icin gerekmedigi icin calistirilmadi. "
        "Isabet = tahmin GT'ye <= esik px; yanlis yer = tahmin var ama > esik; kacirma = tahmin yok; uc oran toplami 1. "
        "t_1080 = t * (video_yuksekligi/1080): Barcelona 720p icin 5 px -> 3.33 px, 10 px -> 6.67 px; Ing-Jap 1080p icin degismez. "
        "Wilson %95 araliklari pay/payda uzerinden. "
        f"{krp} Tarama sureleri (sn): {ts}. {esd_txt}")
    meta = dict(yontem=yontem)
    open(os.path.join(OUT_DIR, "ozet.md"), "w", encoding="utf-8").write(rapor_yaz(sonuc, meta))
    ilerleme("rapor yazildi: olcum22_top/ozet.md, sonuc.json")


if __name__ == "__main__":
    main()
