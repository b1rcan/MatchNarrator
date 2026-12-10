"""
olcum23_oyuncu.py - OLCUM_23 teshis/Aday A icin oyuncu konumlari: olcum22_top parcalarinda (ayni +-3 sn
pencereleri) kare basina oyuncu tespiti. extract_v2.py ayarlari: best.pt, siniflar [0,1,2] (oyuncu, kaleci,
hakem), conf PLAYER_CONF=0.30, imgsz 960, device 0. extract_v2 .track() kullanir; burada yalniz konum
gerektigi icin .predict() (iz kimligi yok) - tespit kutulari ayni dedektor/esikten gelir.
Cikti: olcum23_top/oyuncu/<mac>_<f0>_<f1>.pkl = {f: np.array[[x1,y1,x2,y2,conf,cls], ...]}
Kullanim: python olcum23_oyuncu.py [--mac eng_jpn]
"""
import argparse
import os
import pickle
import sys
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
import olcum22_top as T                                   # noqa: E402
from etiket_ortak import video_yolu                       # noqa: E402
from test_kilidi import kare_kilitli                      # noqa: E402

OUT = os.path.join(HERE, "olcum23_top", "oyuncu")
EX = T._sabitler("extract_v2.py", ["MODEL", "DEVICE", "PLAYER_CONF"])
assert "classes=[CLS_PLAYER, CLS_GK, CLS_REF]" in T._ex_src and "conf=PLAYER_CONF, imgsz=960" in T._ex_src


def parcalar_onbellekten(mac):
    out = []
    for fn in os.listdir(T.CACHE_DIR):
        if fn.startswith(mac + "_") and fn.endswith(".pkl"):
            a, b = map(int, fn[len(mac) + 1:-4].split("_"))
            out.append((a, b))
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mac", choices=["barcelona", "eng_jpn"], nargs="*", default=["eng_jpn", "barcelona"])
    a = ap.parse_args()
    from ultralytics import YOLO
    model = YOLO(EX["MODEL"])
    os.makedirs(OUT, exist_ok=True)
    for mac in a.mac:
        video = video_yolu(mac)
        cap = cv2.VideoCapture(video)
        fps = cap.get(cv2.CAP_PROP_FPS)
        par = parcalar_onbellekten(mac)
        t0, n = time.time(), 0
        for i, (f0, f1) in enumerate(par):
            kayit = os.path.join(OUT, f"{mac}_{f0}_{f1}.pkl")
            if os.path.exists(kayit):
                continue
            cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
            d = {}
            for f in range(f0, f1 + 1):
                if kare_kilitli(video, f, fps):
                    raise SystemExit(f"TEST KILIDI: {mac} kare {f}")
                ok, frame = cap.read()
                if not ok:
                    break
                r = model.predict(frame, classes=[0, 1, 2], conf=EX["PLAYER_CONF"], imgsz=960,
                                  device=EX["DEVICE"], verbose=False)[0]
                b = r.boxes
                d[f] = np.column_stack((b.xyxy.cpu().numpy(), b.conf.cpu().numpy(), b.cls.cpu().numpy())) \
                    if len(b) else np.zeros((0, 6))
                n += 1
            pickle.dump(d, open(kayit + ".tmp", "wb"))
            os.replace(kayit + ".tmp", kayit)
            print(f"{time.strftime('%H:%M:%S')} {mac} {i + 1}/{len(par)} [{f0},{f1}] "
                  f"toplam {n} kare, {n / (time.time() - t0):.1f} kare/sn", flush=True)
        cap.release()


if __name__ == "__main__":
    main()
