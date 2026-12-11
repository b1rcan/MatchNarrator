"""
olcum23_zor_negatif.py - OLCUM_23 Aday B: iki mactan ZOR NEGATIF 640x640 parcalar.

Tanim: mevcut sistemin sahte top verdigi konumlar = dedektorun (best.pt + InferenceSlicer, extract_v2 ayarlari)
saha uzerinde AYNI 1 m hucrede uzun sure (>= SICAK_SPAN_SN) ve cok sayida ornek karede (>= SICAK_MIN_KARE) aday
urettigi "sicak noktalar". Oyundaki top bir noktada dakikalarca durmaz; bu noktalar teshiste gorulen sabit sahte
nesnelerdir (cim ustu logo, boya isaretleri, taca yakin duragan beyaz nesneler, cizgi kesisimleri).
Not: taca yakin duragan beyaz nesnelerin bir kismi oyun disi yedek top olabilir (teshis raporu).

Kare secimi (kodla dogrulanir): her mactan ADIM_SN aralikla kare; her GT karesinden (top_gt + takim_gt) en az
UZAK_SN ve kilitli araliklardan en az UZAK_SN uzakta. Kaydedilen her parca icin kosul yeniden kontrol edilir.
Parca: sicak nokta adayi parca icinde rastgele konumda; parcada sicak nokta disinda conf >= TEMIZ_CONF aday varsa
(gercek top olabilir) parca atlanir. Etiket dosyasi bos (negatif).

Cikti: C:/Users/gorur/veri/top_zor_negatif/images/*.jpg, labels/*.txt (bos), manifest.csv, kontrol/montaj.jpg
       olcum23_top/zor_negatif/ (tarama onbellegi, ozet.json)
"""
import json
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
import olcum22_top as T                                    # noqa: E402
from etiket_ortak import video_yolu                        # noqa: E402
from test_kilidi import kare_kilitli, aralik_kilitli        # noqa: E402

ADIM_SN, UZAK_SN = 2.0, 5.0
SICAK_SPAN_SN, SICAK_MIN_KARE, HUCRE_M = 120.0, 15, 1.0
TEMIZ_CONF = 0.25
MAKS_PARCA_SICAK = 40
TOHUM = 0
OUT = r"C:/Users/gorur/veri/top_zor_negatif"
CACHE = os.path.join(HERE, "olcum23_top", "zor_negatif")


def gt_kareleri(mac):
    a = pd.read_csv(os.path.join(T.SET_DIR, "top_gt.csv"))
    b = pd.read_csv(os.path.join(T.SET_DIR, "takim_gt.csv"))
    return np.array(sorted(set(a[a.mac == mac].kare) | set(b[b.mac == mac].kare)))


def uygun(video, f, fps, gtk):
    w = int(round(UZAK_SN * fps))
    if len(gtk) and np.abs(gtk - f).min() <= w:
        return False
    if aralik_kilitli(video, max(0, f - w) / fps, (f + w + 1) / fps):   # kilitli araliga en az UZAK_SN
        return False
    return True


def tara(mac):
    os.makedirs(CACHE, exist_ok=True)
    kayit = os.path.join(CACHE, f"{mac}.pkl")
    if os.path.exists(kayit):
        return pickle.load(open(kayit, "rb"))
    video = video_yolu(mac)
    cap = cv2.VideoCapture(video)
    fps, toplam = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    gtk = gt_kareleri(mac)
    kareler = [f for f in range(0, toplam, int(round(ADIM_SN * fps))) if uygun(video, f, fps, gtk)]
    print(f"{mac}: {len(kareler)} ornek kare taranacak", flush=True)
    hom = T.Homografi()
    ara = kayit + ".ara"                                  # ara kayit: kesilirse kaldigi yerden devam
    veri, gecen = (pickle.load(open(ara, "rb")) if os.path.exists(ara) else ([], 0.0))
    yapildi = {d["f"] for d in veri}
    t0 = time.time() - gecen
    for i, f in enumerate(kareler):
        if f in yapildi:
            continue
        if (i + 1) % 100 == 0:
            pickle.dump((veri, time.time() - t0), open(ara + ".tmp", "wb"))
            os.replace(ara + ".tmp", ara)
        assert not kare_kilitli(video, f, fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, fr = cap.read()
        if not ok:
            continue
        hom.last_H, hom.last_f = None, None              # seyrek kareler: her kare bagimsiz
        c = []
        durum, H = T.kare_isle(fr, f, hom, c)
        veri.append(dict(f=f, cands=c, H=(H if durum > 0 else None)))
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{len(kareler)} {(i + 1) / (time.time() - t0):.2f} kare/sn", flush=True)
    cap.release()
    v = dict(mac=mac, fps=fps, veri=veri, sure=time.time() - t0)
    pickle.dump(v, open(kayit, "wb"))
    return v


def sicak_noktalar(v):
    from saha_geometri import L, W
    rows = []
    for d in v["veri"]:
        if d["H"] is None:
            continue
        for (f, x1, y1, x2, y2, conf, ic) in d["cands"]:
            if not ic:
                continue
            p = cv2.perspectiveTransform(np.array([[[(x1 + x2) / 2, (y1 + y2) / 2]]], np.float32), d["H"]).reshape(2) / 100
            if -1 <= p[0] <= L / 100 + 1 and -1 <= p[1] <= W / 100 + 1:
                rows.append((f, x1, y1, x2, y2, conf, p[0], p[1]))
    df = pd.DataFrame(rows, columns=["f", "x1", "y1", "x2", "y2", "conf", "sx", "sy"])
    df["hx"], df["hy"] = np.floor(df.sx / HUCRE_M).astype(int), np.floor(df.sy / HUCRE_M).astype(int)
    g = df.groupby(["hx", "hy"]).agg(n=("f", "nunique"), fmin=("f", "min"), fmax=("f", "max")).reset_index()
    g["span_sn"] = (g.fmax - g.fmin) / v["fps"]
    sic = g[(g.n >= SICAK_MIN_KARE) & (g.span_sn >= SICAK_SPAN_SN)]
    df = df.merge(sic[["hx", "hy"]].assign(sicak=True), on=["hx", "hy"], how="left")
    df["sicak"] = df["sicak"].fillna(False).astype(bool)
    return df, sic


def parcalar(mac, v, df, rng, manifest):
    video = video_yolu(mac)
    cap = cv2.VideoCapture(video)
    fps = v["fps"]
    gtk = gt_kareleri(mac)
    tum = {d["f"]: d["cands"] for d in v["veri"]}
    sec = []
    for (hx, hy), g in df[df.sicak].groupby(["hx", "hy"]):
        g = g.sample(frac=1, random_state=int(rng.integers(1e9)))
        sec.extend([r for _, r in g.head(MAKS_PARCA_SICAK).iterrows()])
    os.makedirs(os.path.join(OUT, "images"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "labels"), exist_ok=True)
    n = 0
    for r in sec:
        f = int(r.f)
        assert uygun(video, f, fps, gtk), (mac, f)          # kodla dogrulama (kayittan once)
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, fr = cap.read()
        if not ok:
            continue
        hh, ww = fr.shape[:2]
        cx, cy = (r.x1 + r.x2) / 2, (r.y1 + r.y2) / 2
        x0 = int(np.clip(cx - rng.uniform(32, 608), 0, ww - 640))
        y0 = int(np.clip(cy - rng.uniform(32, 608), 0, hh - 640))
        # parcada sicak nokta disi guclu aday var mi (gercek top olabilir)
        diger = [c for c in tum[f] if c[5] >= TEMIZ_CONF and x0 <= (c[1] + c[3]) / 2 < x0 + 640
                 and y0 <= (c[2] + c[4]) / 2 < y0 + 640 and np.hypot((c[1] + c[3]) / 2 - cx, (c[2] + c[4]) / 2 - cy) > 8]
        sicak_xy = df[(df.f == f) & df.sicak][["x1", "y1", "x2", "y2"]].to_numpy()
        diger = [c for c in diger if not any(abs((c[1] + c[3]) / 2 - (s[0] + s[2]) / 2) < 8 and
                                             abs((c[2] + c[4]) / 2 - (s[1] + s[3]) / 2) < 8 for s in sicak_xy)]
        if diger:
            continue
        ad = f"zn_{mac}_{f}_{int(cx)}_{int(cy)}"
        cv2.imwrite(os.path.join(OUT, "images", ad + ".jpg"), fr[y0:y0 + 640, x0:x0 + 640], [cv2.IMWRITE_JPEG_QUALITY, 95])
        open(os.path.join(OUT, "labels", ad + ".txt"), "w").close()
        gt_mes = int(np.abs(gtk - f).min())
        manifest.append(dict(dosya=ad, mac=mac, kare=f, sn=f / fps, x0=x0, y0=y0, cx=cx, cy=cy, conf=r.conf,
                             saha_x=r.sx, saha_y=r.sy, hucre=f"{r.hx},{r.hy}", gt_mesafe_sn=gt_mes / fps))
        n += 1
    cap.release()
    return n


def montaj(manifest):
    m = pd.DataFrame(manifest).sample(min(24, len(manifest)), random_state=TOHUM)
    tiles = []
    for _, r in m.iterrows():
        im = cv2.imread(os.path.join(OUT, "images", r.dosya + ".jpg"))
        px, py = int(r.cx - r.x0), int(r.cy - r.y0)
        c = im[max(0, py - 60):py + 60, max(0, px - 60):px + 60]
        c = cv2.resize(c, (240, 240))
        cv2.putText(c, f"{r.mac[:3]} {r.hucre}", (3, 14), 0, 0.45, (0, 255, 255), 1)
        tiles.append(c)
    while len(tiles) % 6:
        tiles.append(np.zeros((240, 240, 3), np.uint8))
    os.makedirs(os.path.join(OUT, "kontrol"), exist_ok=True)
    cv2.imwrite(os.path.join(OUT, "kontrol", "montaj.jpg"),
                np.vstack([np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)]))


def main():
    rng = np.random.default_rng(TOHUM)
    manifest, ozet = [], {}
    for mac in ["eng_jpn", "barcelona"]:
        v = tara(mac)
        df, sic = sicak_noktalar(v)
        n = parcalar(mac, v, df, rng, manifest)
        ozet[mac] = dict(ornek_kare=len(v["veri"]), tarama_sn=v["sure"], aday=len(df), sicak_hucre=len(sic),
                         sicak_aday=int(df.sicak.sum()), parca=n,
                         sicak_hucreler=sic.sort_values("n", ascending=False).to_dict("records"))
        print(mac, {k: ozet[mac][k] for k in ["ornek_kare", "aday", "sicak_hucre", "parca"]}, flush=True)
    pd.DataFrame(manifest).to_csv(os.path.join(OUT, "manifest.csv"), index=False)
    m = pd.DataFrame(manifest)
    ozet["dogrulama"] = dict(min_gt_mesafe_sn=float(m.gt_mesafe_sn.min()), parca=len(m))
    assert m.gt_mesafe_sn.min() > UZAK_SN
    json.dump(ozet, open(os.path.join(CACHE, "ozet.json"), "w"), indent=1, default=float)
    montaj(manifest)


if __name__ == "__main__":
    main()
