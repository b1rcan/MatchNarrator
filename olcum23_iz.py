"""
olcum23_iz.py - OLCUM_23: events_v2 top izinin KAYITLI kopyasi + Aday A (takili kalma kontrolu) secenekleri.

top_izi_k(cands, HOMO, frames, fps, A=None, oyuncu=None) -> (ball, by_frame, log)
  A=None  : olcum22_top.top_izi ile BIREBIR ayni mantik (esdegerlik: olcum23_iz.py --esdeger, tum onbellek parcalari).
  log     : kare basina iz durumu (teshis icin): durum ('bilinen'|'kayip'|'yedek'), secilen aday indeksi,
            iz konumu (saha m), pencere yaricapi, iz parcasi (segment) kimligi, birakma nedeni.
  A (dict): Aday A kurallari (OLCUM_23 teshisinden; parametreler TOP_KABUL_KURALI.md'ye gore top_gt'de taranmaz):
     sabit_sn, sabit_m   : iz son sabit_sn boyunca sabit_m yaricap icinde kaldiysa izi birak
     oyuncusuz_sn, oyuncu_px: iz son oyuncusuz_sn boyunca hicbir oyuncu kutusuna oyuncu_px'ten yakin olmadiysa izi birak
     sabit_oyuncusuz     : sabit kurali ayrica bu sure boyunca hicbir oyuncunun oyuncu_px icinde olmamasini ister
     yasak_sn, yasak_m   : birakilan konum yasak_sn boyunca yasak_m yaricapta yeniden yakalamaya ve iz gecisine kapali
     yakalama_oyuncu     : yeniden yakalamada hazir aday izler arasinda oyuncuya (oyuncu_px) yakin olan once secilir
     oyuncu (dict f -> Nx6 [x1,y1,x2,y2,conf,cls]) oyuncusuz kurali icin gerekir.
"""
import os
import sys

import cv2
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import olcum22_top as T                                    # noqa: E402

MAX_BALL_JUMP, MAX_INTERP_GAP, MAX_BALL_SPEED_MS = T.MAX_BALL_JUMP, T.MAX_INTERP_GAP, T.MAX_BALL_SPEED_MS
BALL_MARGIN_M, PENCERE_TABAN_M, TOP_KAYIP_SN = T.BALL_MARGIN_M, T.PENCERE_TABAN_M, T.TOP_KAYIP_SN
DOGRULAMA_KARE, ANINDA_KABUL_GUVEN = T.DOGRULAMA_KARE, T.ANINDA_KABUL_GUVEN
SPOT_RADIUS_M, SPOT_TAKIP_M = T.SPOT_RADIUS_M, T.SPOT_TAKIP_M


def oyuncu_mesafe_px(xy, kutular):
    """Nokta ile en yakin oyuncu kutusu arasi piksel mesafe (kutu icindeyse 0). Kutu yoksa inf."""
    if kutular is None or len(kutular) == 0:
        return np.inf
    x1, y1, x2, y2 = kutular[:, 0], kutular[:, 1], kutular[:, 2], kutular[:, 3]
    dx = np.maximum(np.maximum(x1 - xy[0], 0), xy[0] - x2)
    dy = np.maximum(np.maximum(y1 - xy[1], 0), xy[1] - y2)
    return float(np.sqrt(dx * dx + dy * dy).min())


def top_izi_k(cands, HOMO, frames, fps, A=None, oyuncu=None):
    from saha_geometri import L as PITCH_L, W as PITCH_W
    # ---- events_v2.py "0) SAHA DISI TOP ADAYLARINI ELEME" (aynen) ----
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

    # ---- events_v2.py "1) TOP IZI" (aynen) + kayit + Aday A ----
    chosen = {}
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

    log = {}
    seg = 0
    gecmis = []                                    # Aday A: (f, pm, oyuncu_px) iz secimleri (yalniz bilinen iz)
    yasak = []                                     # Aday A: (f_bitis, pm) yeniden yakalamaya kapali konumlar

    trk_pm, trk_img, trk_f = None, None, None
    tentative = []
    last_xy, last_f = None, None
    for f in frames:
        item = by_frame.get(int(f))
        if item is None:
            continue
        img, pm, conf, spot = item

        if pm is None:
            if last_xy is not None and f - last_f <= fps:
                d = np.linalg.norm(img - last_xy, axis=1)
                i = int(np.argmin(d))
                if d[i] > MAX_BALL_JUMP * (f - last_f):
                    log[int(f)] = dict(durum="yedek", sec=None, seg=seg)
                    continue
            else:
                i = int(np.argmax(conf))
            chosen[f] = img[i]
            last_xy, last_f = img[i], f
            log[int(f)] = dict(durum="yedek", sec=i, seg=seg)
            continue

        lost = trk_f is None or (f - trk_f) > TOP_KAYIP_SN * fps
        if not lost:
            dt = (f - trk_f) / fps
            d = np.linalg.norm(pm - trk_pm, axis=1)
            r = PENCERE_TABAN_M + MAX_BALL_SPEED_MS * dt
            in_win = d <= r
            if A is not None and yasak:
                yasak = [(fb, p) for fb, p in yasak if fb >= f]
                for _, p in yasak:
                    in_win = in_win & (np.linalg.norm(pm - p, axis=1) > A["yasak_m"])
            normal = in_win & ~spot
            kayit = dict(durum="bilinen", sec=None, seg=seg, trk_pm=trk_pm.copy(), r=r)
            if normal.any():
                i = np.where(normal)[0][np.argmin(d[normal])]
                chosen[f] = img[i]
                trk_pm, trk_img, trk_f = pm[i], img[i], f
                kayit["sec"] = int(i)
                log[int(f)] = kayit
                if A is not None and _birak_mi(A, gecmis, f, pm[i], img[i], oyuncu, fps):
                    yasak.append((f + A["yasak_sn"] * fps, pm[i].copy()))
                    kayit["birak"] = gecmis[-1][3]
                    trk_pm, trk_img, trk_f = None, None, None
                    gecmis = []
                    seg += 1
                continue
            spot_ok = in_win & spot & (d <= SPOT_TAKIP_M)
            if spot_ok.any():
                i = np.where(spot_ok)[0][np.argmin(d[spot_ok])]
                chosen[f] = img[i]
                kayit["sec"] = int(i)
                kayit["spot"] = True
            log[int(f)] = kayit
            continue

        # --- top kayip: yeniden yakalama icin dogrulama ---
        aday_ok = ~spot
        if A is not None and yasak:
            yasak = [(fb, p) for fb, p in yasak if fb >= f]
            for _, p in yasak:
                aday_ok = aday_ok & (np.linalg.norm(pm - p, axis=1) > A["yasak_m"])
        updated = set()
        for i in np.where(aday_ok)[0]:
            match = None
            for k, t in enumerate(tentative):
                dt = (f - t["f"]) / fps
                if k not in updated and 0 < dt <= 0.4 and \
                        np.linalg.norm(pm[i] - t["pm"]) <= PENCERE_TABAN_M + MAX_BALL_SPEED_MS * dt:
                    match = k
                    break
            yakin = bool(A is not None and A.get("yakalama_oyuncu") and
                         oyuncu_mesafe_px(img[i], oyuncu.get(int(f)) if oyuncu is not None else None) <= A["oyuncu_px"])
            if match is None:
                tentative.append(dict(pm=pm[i], f=f, hits=1, hist=[(f, img[i])], maxconf=conf[i], yakin=yakin))
                updated.add(len(tentative) - 1)
            else:
                t = tentative[match]
                t.update(pm=pm[i], f=f, hits=t["hits"] + 1, maxconf=max(t["maxconf"], conf[i]),
                         yakin=t["yakin"] or yakin)
                t["hist"].append((f, img[i]))
                updated.add(match)
        tentative = [t for t in tentative if (f - t["f"]) <= 0.4 * fps]
        ready = [t for t in tentative if t["hits"] >= DOGRULAMA_KARE or t["maxconf"] >= ANINDA_KABUL_GUVEN]
        kayit = dict(durum="kayip", sec=None, seg=seg)
        if ready:
            if A is not None and A.get("yakalama_oyuncu"):   # Aday A: oyuncuya yakin aday iz once
                t = max(ready, key=lambda t: (t["yakin"], t["hits"], t["maxconf"]))
            else:
                t = max(ready, key=lambda t: (t["hits"], t["maxconf"]))
            for ff, ii in t["hist"]:
                chosen[ff] = ii
            seg += 1
            for ff, _ in t["hist"]:
                if int(ff) in log:
                    log[int(ff)]["geri_dolduruldu"] = seg
            trk_pm, trk_img, trk_f = t["pm"], t["hist"][-1][1], f
            kayit.update(yakalama=True, seg=seg, hits=t["hits"], maxconf=float(t["maxconf"]))
            tentative = []
            gecmis = []
        log[int(f)] = kayit

    ball = pd.DataFrame(index=pd.Index(frames, name="frame"), columns=["bx", "by"], dtype=float)
    for f, (x, y) in chosen.items():
        ball.loc[f] = (x, y)
    ball["detected"] = ball["bx"].notna()
    isna = ball["bx"].isna()
    gap_len = isna.groupby((~isna).cumsum()).transform("sum")
    interp = ball[["bx", "by"]].interpolate(limit_area="inside")
    fill = isna & (gap_len <= MAX_INTERP_GAP) & interp["bx"].notna()
    ball.loc[fill, ["bx", "by"]] = interp.loc[fill]
    return ball, by_frame, log


def _birak_mi(A, gecmis, f, pm, img, oyuncu, fps):
    """Aday A: bilinen izde her secimden sonra cagrilir. gecmis'e ekler; birakma gerekiyorsa True ve neden."""
    opx = oyuncu_mesafe_px(img, oyuncu.get(int(f)) if oyuncu is not None else None)         if (A.get("oyuncusuz_sn") or A.get("sabit_oyuncusuz")) else np.nan
    gecmis.append((f, pm.copy(), opx, None))
    # bellek: en uzun kural penceresi kadar
    ufuk = max(A.get("sabit_sn") or 0, A.get("oyuncusuz_sn") or 0) * fps
    while gecmis and gecmis[0][0] < f - ufuk:
        gecmis.pop(0)
    if A.get("sabit_sn"):
        bas = f - A["sabit_sn"] * fps
        son = [g for g in gecmis if g[0] >= bas]
        # pencere tam dolu olmali: iz en az sabit_sn'dir bu segmentte
        if son and son[0][0] <= bas + 1 and len(son) >= 2:
            P = np.array([g[1] for g in son])
            if np.linalg.norm(P - P.mean(axis=0), axis=1).max() <= A["sabit_m"] and                     (not A.get("sabit_oyuncusuz") or all(g[2] > A["oyuncu_px"] for g in son)):
                gecmis[-1] = (f, pm.copy(), opx, "sabit")
                return True
    if A.get("oyuncusuz_sn"):
        bas = f - A["oyuncusuz_sn"] * fps
        son = [g for g in gecmis if g[0] >= bas]
        if son and son[0][0] <= bas + 1 and all(g[2] > A["oyuncu_px"] for g in son):
            gecmis[-1] = (f, pm.copy(), opx, "oyuncusuz")
            return True
    return False


def esdeger():
    """A=None iken top_izi_k == olcum22_top.top_izi (tum onbellek parcalari, iki mac)."""
    import pickle
    n_parca = n_kare = fark = 0
    for fn in sorted(os.listdir(T.CACHE_DIR)):
        if not fn.endswith(".pkl"):
            continue
        v = pickle.load(open(os.path.join(T.CACHE_DIR, fn), "rb"))
        cdf = pd.DataFrame(v["cands"], columns=["frame", "x1", "y1", "x2", "y2", "conf", "ic"])
        sc = cdf[cdf["ic"]][["frame", "x1", "y1", "x2", "y2", "conf"]].reset_index(drop=True)
        HOMO = T.homo_dict(v["hrows"])
        frames = np.arange(v["f0"], v["f1"] + 1)
        b1, _ = T.top_izi(sc, HOMO, frames, v["fps"])
        b2, _, _ = top_izi_k(sc, HOMO, frames, v["fps"])
        a1, a2 = b1[["bx", "by"]].to_numpy(float), b2[["bx", "by"]].to_numpy(float)
        esit = (np.isnan(a1) == np.isnan(a2)).all(axis=1) & ((np.abs(np.nan_to_num(a1) - np.nan_to_num(a2)) < 1e-9).all(axis=1))
        fark += int((~esit).sum())
        n_parca += 1
        n_kare += len(frames)
    print(f"esdegerlik: {n_parca} parca, {n_kare} kare, fark {fark}")
    return fark


if __name__ == "__main__":
    if "--esdeger" in sys.argv:
        raise SystemExit(1 if esdeger() else 0)
