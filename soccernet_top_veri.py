"""
soccernet_top_veri.py - OLCUM_23 Aday B: SoccerNet-Tracking (SNMOT, 1920x1080) dizilerinden yalniz-top YOLO veri seti.

- Top izleri gameinfo.ini'deki trackletID_N = "ball;..." satirlarindan; kutular gt/gt.txt (MOT: frame,id,x,y,w,h,...).
- Pozitif: top etiketli karelerde (ADIM karede bir) topu iceren 640x640 parca; top parca icinde rastgele konumda
  (kenardan >= 16 px). Parcadaki diger top kutulari da etiketlenir (kirpilip parca icinde kalan alani >= %50 ise).
- Negatif: ayni karelerden hicbir top kutusuyla kesismeyen rastgele 640x640 parca (bos etiket). Pozitif:negatif ~ 1:1.
- Bolme: OYUN (gameinfo gameID; yoksa dizi) bazinda; val oyunlari sabit tohumla secilir (val_oran).
- Zor negatifler (iki mactan) ayri dizinden data.yaml train listesine eklenir (--zor).
Kullanim: python soccernet_top_veri.py --kaynak C:/Users/gorur/veri/soccernet_tracking/tracking/train
             --cikti C:/Users/gorur/veri/top_parca_v1 [--adim 5] [--tohum 0] [--zor C:/Users/gorur/veri/top_zor_negatif]
"""
import argparse
import configparser
import glob
import json
import os

import cv2
import numpy as np

P = 640


def oku_dizi(d):
    cp = configparser.ConfigParser()
    cp.read(os.path.join(d, "gameinfo.ini"), encoding="utf-8")
    sec = cp[cp.sections()[0]]
    top_id = set()
    for k, v in sec.items():
        if k.lower().startswith("trackletid_") and "ball" in v.lower():
            top_id.add(int(k.split("_")[1]))
    oyun = None
    for k in ("gameid", "game_id", "gameID"):
        if k in sec:
            oyun = sec[k]
    gt = np.loadtxt(os.path.join(d, "gt", "gt.txt"), delimiter=",", ndmin=2)
    return top_id, oyun, gt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kaynak", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--adim", type=int, default=5)
    ap.add_argument("--tohum", type=int, default=0)
    ap.add_argument("--val-oran", type=float, default=0.15)
    ap.add_argument("--zor", default=None)
    a = ap.parse_args()
    rng = np.random.default_rng(a.tohum)
    diziler = sorted(d for d in glob.glob(os.path.join(a.kaynak, "*")) if os.path.isdir(os.path.join(d, "img1")))
    bilgi = {}
    for d in diziler:
        bilgi[d] = oku_dizi(d)
    oyunlar = sorted({(b[1] or os.path.basename(d)) for d, b in bilgi.items()})
    n_val = max(1, int(round(a.val_oran * len(oyunlar))))
    val_oyun = set(rng.choice(oyunlar, n_val, replace=False).tolist())
    say = dict(dizi=len(diziler), oyun=len(oyunlar), val_oyun=sorted(val_oyun), atilan_kutu=0, pozitif={}, negatif={},
               kutu_wh=[], dizi_bolme={})
    for b in ("train", "val"):
        os.makedirs(os.path.join(a.cikti, "images", b), exist_ok=True)
        os.makedirs(os.path.join(a.cikti, "labels", b), exist_ok=True)
        say["pozitif"][b] = say["negatif"][b] = 0
    for d in diziler:
        top_id, oyun, gt = bilgi[d]
        bol = "val" if (oyun or os.path.basename(d)) in val_oyun else "train"
        say["dizi_bolme"][os.path.basename(d)] = bol
        if not top_id:
            continue
        tg = gt[np.isin(gt[:, 1].astype(int), list(top_id))]
        kutular = {}
        for fr, _, x, y, w, h, *_ in tg:
            fr = int(fr)
            if w <= 0 or h <= 0 or x + w <= 0 or y + h <= 0 or x >= 1920 or y >= 1080:
                say["atilan_kutu"] += 1
                continue
            kutular.setdefault(fr, []).append((x, y, w, h))
        for fr in sorted(kutular)[::a.adim]:
            yol = os.path.join(d, "img1", f"{fr:06d}.jpg")
            im = cv2.imread(yol)
            if im is None:
                continue
            H, W = im.shape[:2]
            kb = kutular[fr]
            ad = f"{os.path.basename(d)}_{fr:06d}"
            # pozitif
            x, y, w, h = kb[int(rng.integers(len(kb)))]
            cx, cy = x + w / 2, y + h / 2
            x0 = int(np.clip(cx - rng.uniform(16, P - 16), 0, W - P))
            y0 = int(np.clip(cy - rng.uniform(16, P - 16), 0, H - P))
            satir = []
            for (bx, by, bw, bh) in kb:
                ax1, ay1 = max(bx, x0), max(by, y0)
                ax2, ay2 = min(bx + bw, x0 + P), min(by + bh, y0 + P)
                if ax2 <= ax1 or ay2 <= ay1 or (ax2 - ax1) * (ay2 - ay1) < 0.5 * bw * bh:
                    continue
                satir.append(f"0 {((ax1 + ax2) / 2 - x0) / P:.6f} {((ay1 + ay2) / 2 - y0) / P:.6f} "
                             f"{(ax2 - ax1) / P:.6f} {(ay2 - ay1) / P:.6f}")
                say["kutu_wh"].append((bw, bh))
            if satir:
                cv2.imwrite(os.path.join(a.cikti, "images", bol, ad + "_p.jpg"), im[y0:y0 + P, x0:x0 + P],
                            [cv2.IMWRITE_JPEG_QUALITY, 95])
                open(os.path.join(a.cikti, "labels", bol, ad + "_p.txt"), "w").write("\n".join(satir) + "\n")
                say["pozitif"][bol] += 1
            # negatif
            for _ in range(20):
                x0 = int(rng.integers(0, W - P + 1))
                y0 = int(rng.integers(0, H - P + 1))
                if not any(bx < x0 + P and bx + bw > x0 and by < y0 + P and by + bh > y0 for (bx, by, bw, bh) in kb):
                    cv2.imwrite(os.path.join(a.cikti, "images", bol, ad + "_n.jpg"), im[y0:y0 + P, x0:x0 + P],
                                [cv2.IMWRITE_JPEG_QUALITY, 95])
                    open(os.path.join(a.cikti, "labels", bol, ad + "_n.txt"), "w").close()
                    say["negatif"][bol] += 1
                    break
    train = ["images/train"]
    if a.zor:
        train.append(os.path.join(a.zor, "images").replace("\\", "/"))
    yaml = (f"path: {a.cikti.replace(chr(92), '/')}\ntrain:\n" + "".join(f"  - {t}\n" for t in train) +
            "val: images/val\nnames:\n  0: ball\n")
    open(os.path.join(a.cikti, "data.yaml"), "w").write(yaml)
    wh = np.array(say.pop("kutu_wh"))
    say["kutu_genislik_px"] = dict(zip(["q25", "medyan", "q75"], np.percentile(wh[:, 0], [25, 50, 75]).round(1).tolist()))
    say["kutu_yukseklik_px"] = dict(zip(["q25", "medyan", "q75"], np.percentile(wh[:, 1], [25, 50, 75]).round(1).tolist()))
    json.dump(say, open(os.path.join(a.cikti, "ozet.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in say.items() if k != "dizi_bolme"}, indent=1))


if __name__ == "__main__":
    main()
