"""
olcum23_aday_b_tara.py - Aday B: yalniz-top modeliyle olcum22 parcalarini yeniden tara (yalniz top adaylari).
Dilimleme AYNI: supervision InferenceSlicer 640x640 / overlap 128x128, imgsz 640, conf 0.10 (extract_v2 BALL_CONF),
saha ici bayragi extract_v2 field_mask/inside_field ile. Homografi taranmaz (olcum22 onbellegi kullanilir).
Tek sinifli model: sinif 0 = top.
Cikti: olcum23_top/aday_b/<mac>_<f0>_<f1>.pkl = {f0, f1, fps, cands:[(f,x1,y1,x2,y2,conf,ic)], sure}
       --hiz: iki dedektorun (best.pt sinif 3 ve yeni model) ayni karelerde dilimli cikarim hizi (kare/sn)
Kullanim: python olcum23_aday_b_tara.py --model runs/top_b/egitim/weights/best.pt [--mac eng_jpn] [--hiz]
          python olcum23_aday_b_tara.py --model runs/top_b/egitim_b2/weights/best.pt --ad b2 [--hiz]   (aday_b2/, hiz_b2.json)
"""
import argparse
import json
import os
import pickle
import sys
import time

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
import olcum22_top as T                                    # noqa: E402
from etiket_ortak import video_yolu                        # noqa: E402
from test_kilidi import kare_kilitli                       # noqa: E402

OUT = os.path.join(HERE, "olcum23_top", "aday_b")


def slicer_kur(model_yolu, sinif):
    import supervision as sv
    from ultralytics import YOLO
    m = YOLO(model_yolu)

    def cb(image_slice):
        r = m.predict(image_slice, classes=[sinif], conf=T.BALL_CONF, imgsz=640, device=T.DEVICE, verbose=False)[0]
        return sv.Detections.from_ultralytics(r)
    return sv.InferenceSlicer(callback=cb, slice_wh=(640, 640), overlap_wh=(128, 128))


def adaylar(slicer, frame, f):
    field = T.field_mask(frame)
    balls = slicer(frame)
    out = []
    for xyxy, conf in zip(balls.xyxy, balls.confidence):
        bx, by = (xyxy[0] + xyxy[2]) / 2, (xyxy[1] + xyxy[3]) / 2
        out.append((f, *[round(float(v), 1) for v in xyxy], round(float(conf), 3), bool(T.inside_field(field, bx, by))))
    return out


def parca_listesi(mac):
    return sorted(tuple(map(int, fn[len(mac) + 1:-4].split("_"))) for fn in os.listdir(T.CACHE_DIR)
                  if fn.startswith(mac + "_") and fn.endswith(".pkl"))


def tara(model_yolu, maclar, OUT=OUT):
    os.makedirs(OUT, exist_ok=True)
    slicer = slicer_kur(model_yolu, 0)
    for mac in maclar:
        video = video_yolu(mac)
        cap = cv2.VideoCapture(video)
        fps = cap.get(cv2.CAP_PROP_FPS)
        par = parca_listesi(mac)
        for i, (a, b) in enumerate(par):
            kayit = os.path.join(OUT, f"{mac}_{a}_{b}.pkl")
            if os.path.exists(kayit):
                continue
            cap.set(cv2.CAP_PROP_POS_FRAMES, a)
            c, t0 = [], time.time()
            for f in range(a, b + 1):
                if kare_kilitli(video, f, fps):
                    raise SystemExit(f"TEST KILIDI: {mac} kare {f}")
                ok, fr = cap.read()
                if not ok:
                    break
                c.extend(adaylar(slicer, fr, f))
            v = dict(mac=mac, f0=a, f1=b, fps=fps, cands=c, sure=time.time() - t0, model=model_yolu)
            pickle.dump(v, open(kayit + ".tmp", "wb"))
            os.replace(kayit + ".tmp", kayit)
            print(f"{time.strftime('%H:%M:%S')} {mac} {i + 1}/{len(par)} [{a},{b}] {(b - a + 1) / v['sure']:.2f} kare/sn",
                  flush=True)
        cap.release()


def hiz(model_yolu, n=150, ek=""):
    """Ayni karelerde (her macin ilk parcasindan n kare) dilimli top cikarimi hizi: best.pt vs yeni model."""
    sonuc = {}
    for ad, yol, sinif in (("best.pt", T.MODEL, 3), ("aday_b" + ek, model_yolu, 0)):
        sl = slicer_kur(yol, sinif)
        for mac in ["barcelona", "eng_jpn"]:
            video = video_yolu(mac)
            cap = cv2.VideoCapture(video)
            a, b = parca_listesi(mac)[0]
            cap.set(cv2.CAP_PROP_POS_FRAMES, a)
            kareler = []
            for f in range(a, min(b, a + n - 1) + 1):
                assert not kare_kilitli(video, f, cap.get(cv2.CAP_PROP_FPS))
                ok, fr = cap.read()
                kareler.append(fr)
            cap.release()
            sl(kareler[0])                                   # isinma
            t0 = time.perf_counter()
            for fr in kareler:
                sl(fr)
            sonuc[f"{ad}_{mac}"] = len(kareler) / (time.perf_counter() - t0)
    print(sonuc)
    json.dump(sonuc, open(os.path.join(HERE, "olcum23_top", f"hiz_b{ek}.json"), "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--mac", nargs="*", default=["eng_jpn", "barcelona"])
    ap.add_argument("--hiz", action="store_true")
    ap.add_argument("--ad", default="", help="cikti adi eki: b2 -> olcum23_top/aday_b2, hiz_b2.json")
    a = ap.parse_args()
    ek = a.ad if a.ad else ""
    if a.hiz:
        hiz(a.model, ek=ek.replace("b", "", 1) if ek else "")
    else:
        tara(a.model, a.mac, OUT=os.path.join(HERE, "olcum23_top", "aday_" + ek) if ek else OUT)
