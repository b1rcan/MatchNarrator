"""
takim_etiket.py - Takim / rol yer-gercegi (GT) etiketleme araci.

Ornekler (bir kez, sabit tohum):  python takim_etiket.py --hazirla
  Her mac icin: araliktan 150 zaman tabakali kare secilir, bu karelerde MEVCUT dedektor (best.pt,
  oyuncu/kaleci/hakem siniflari, extract_v2.py ile ayni conf=0.30, imgsz=960 ve ayni saha maskesi filtresi)
  calistirilir; cikan TUM kutular havuzlanir ve havuzdan 150 kutu esit olasilikla (tohumlu) secilir.
  Not: extract_v2 'track' kullanir; burada izleyicisiz 'predict' kullanildi (ayni model ve esikler).
  Barcelona 60-720 sn, Ingiltere-Japonya 1. devre. Kilitli araliklar (TEST_KILIDI.md) kodla dislanir.
  -> olcum_setleri/ornek_takim.csv (+ SHA-256: olcum_setleri/ornek_hash.txt). Var olan liste ezilmez.

Etiketleme:  python takim_etiket.py
  1 = A takimi | 2 = B takimi | 3 = A kaleci | 4 = B kaleci | 5 = hakem | 6 = yanlis tespit / oyuncu degil
  7 = belirsiz | Z = geri al | S (veya Esc) = kaydet ve cik
  Her islemden sonra olcum_setleri/takim_gt.csv yazilir; tekrar calistirinca kaldigi yerden devam eder.
"""
import argparse
import os
import sys

import cv2
import numpy as np

from etiket_ortak import (MACLAR, SET_DIR, KareOkuyucu, aralik_kontrol, csv_oku, csv_yaz, hash_kaydet,
                          ornek_oku, video_yolu)
from test_kilidi import kare_kilitli

SEED = 20261131
N_KARE, N_KUTU = 150, 150
ORNEK = "ornek_takim.csv"
GT = os.path.join(SET_DIR, "takim_gt.csv")
GT_ALAN = ["ornek_id", "mac", "kare", "x1", "y1", "x2", "y2", "det_sinif", "etiket", "etiket_ad"]
ETIKET = {1: "A_takimi", 2: "B_takimi", 3: "A_kaleci", 4: "B_kaleci", 5: "hakem", 6: "yanlis_tespit", 7: "belirsiz"}
SINIF_AD = {0: "oyuncu", 1: "kaleci", 2: "hakem"}

# --- extract_v2.py ile birebir (saha maskesi) ---
GREEN_LOW = np.array([30, 30, 30])
GREEN_HIGH = np.array([90, 255, 255])
FIELD_KERNEL = np.ones((25, 25), np.uint8)


def field_mask(frame):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, GREEN_LOW, GREEN_HIGH)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, FIELD_KERNEL)
    contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    field = np.zeros_like(m)
    if contours:
        largest = max(contours, key=cv2.contourArea)
        cv2.drawContours(field, [largest], -1, 255, cv2.FILLED)
    return field


def inside_field(field, x, y):
    h, w = field.shape
    xi, yi = int(x), int(y)
    return 0 <= yi < h and 0 <= xi < w and field[yi, xi] > 0
# ------------------------------------------------


def hazirla():
    yol = os.path.join(SET_DIR, ORNEK)
    if os.path.exists(yol):
        sys.exit(f"{yol} zaten var; ornek listesi degistirilmez.")
    os.makedirs(SET_DIR, exist_ok=True)
    from ultralytics import YOLO
    model = YOLO(os.path.join(os.path.dirname(os.path.abspath(__file__)), "best.pt"))
    rng = np.random.default_rng(SEED)
    rows = []
    for mac in ("barcelona", "eng_jpn"):
        aralik_kontrol(mac)
        ok_ = KareOkuyucu(mac)
        fps = ok_.fps
        a, b = MACLAR[mac]["aralik"]
        fa, fb = int(np.ceil(a * fps)), int(np.floor(b * fps)) - 1
        kenar = np.linspace(fa, fb + 1, N_KARE + 1).astype(int)
        kareler = [int(rng.integers(kenar[i], kenar[i + 1])) for i in range(N_KARE)]
        havuz = []
        for k in kareler:
            assert not kare_kilitli(video_yolu(mac), k, fps)
            img = ok_.oku(k)
            field = field_mask(img)
            r = model.predict(img, classes=[0, 1, 2], conf=0.30, imgsz=960, device=0, verbose=False)[0]
            for cls, conf, xyxy in zip(r.boxes.cls.int().tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.tolist()):
                x1, y1, x2, y2 = map(int, xyxy)
                if inside_field(field, (x1 + x2) / 2, y2):
                    havuz.append(dict(mac=mac, kare=k, fps=fps, x1=x1, y1=y1, x2=x2, y2=y2,
                                      det_sinif=cls, conf=round(conf, 3)))
        sec = rng.choice(len(havuz), N_KUTU, replace=False)
        secilen = [havuz[i] for i in sorted(sec)]
        rows += secilen
        sin = {SINIF_AD[c]: sum(1 for s in secilen if s["det_sinif"] == c) for c in SINIF_AD}
        print(f"  {mac}: {len(kareler)} kare, havuz {len(havuz)} kutu -> {len(secilen)} secildi {sin}")
    rows.sort(key=lambda r: (r["mac"], r["kare"], r["x1"]))
    for i, r in enumerate(rows):
        r["ornek_id"] = f"tkm_{i:03d}"
        r["zaman_sn"] = round(r["kare"] / r["fps"], 2)
    csv_yaz(yol, ["ornek_id", "mac", "kare", "zaman_sn", "fps", "x1", "y1", "x2", "y2", "det_sinif", "conf"], rows)
    hash_kaydet(ORNEK)
    print(f"{len(rows)} ornek -> {yol}")


class Etiketleyici:
    WIN = "takim_etiket"

    def __init__(self):
        self.ornek = ornek_oku(ORNEK)
        self.gt = {r["ornek_id"]: r for r in csv_oku(GT)}
        self.gecmis = [r["ornek_id"] for r in self.ornek if r["ornek_id"] in self.gt]
        self.okuyucu = {}

    def sira(self):
        for i, r in enumerate(self.ornek):
            if r["ornek_id"] not in self.gt:
                return i
        return None

    def kaydet(self):
        csv_yaz(GT, GT_ALAN, [self.gt[r["ornek_id"]] for r in self.ornek if r["ornek_id"] in self.gt])

    def ciz(self, img, r):
        x1, y1, x2, y2 = (int(r[k]) for k in ("x1", "y1", "x2", "y2"))
        H, W = img.shape[:2]
        # sol: buyutulmus kesit (kutu + %40 kenar payi)
        bw, bh = x2 - x1, y2 - y1
        px, py = int(0.4 * bw) + 4, int(0.25 * bh) + 4
        cx1, cy1, cx2, cy2 = max(x1 - px, 0), max(y1 - py, 0), min(x2 + px, W), min(y2 + py, H)
        kes = img[cy1:cy2, cx1:cx2].copy()
        SH = 560
        s = SH / max(kes.shape[0], 1)
        kes = cv2.resize(kes, (max(int(kes.shape[1] * s), 1), SH), interpolation=cv2.INTER_CUBIC)
        cv2.rectangle(kes, (int((x1 - cx1) * s), int((y1 - cy1) * s)), (int((x2 - cx1) * s), int((y2 - cy1) * s)),
                      (0, 255, 255), 1)
        sol = np.zeros((SH, max(kes.shape[1], 320), 3), np.uint8)
        sol[:, :kes.shape[1]] = kes
        # sag: tam kare kucuk, kutu isaretli
        TW = 900
        t = TW / W
        tam = cv2.resize(img, (TW, int(H * t)), interpolation=cv2.INTER_AREA)
        cv2.rectangle(tam, (int(x1 * t) - 3, int(y1 * t) - 3), (int(x2 * t) + 3, int(y2 * t) + 3), (0, 255, 255), 2)
        cv2.circle(tam, (int((x1 + x2) / 2 * t), int((y1 + y2) / 2 * t)), 28, (0, 0, 255), 2)
        sag = np.zeros((SH, TW, 3), np.uint8)
        sag[:min(tam.shape[0], SH)] = tam[:SH]
        govde = np.hstack([sol, sag])
        # ust bilgi
        m = MACLAR[r["mac"]]
        ust = np.zeros((96, govde.shape[1], 3), np.uint8)
        cv2.putText(ust, f"MAC: {r['mac']}   {m['takim_A']}   |   {m['takim_B']}", (8, 26), 0, 0.7, (0, 255, 255), 2)
        cv2.putText(ust, f"{len(self.gt)}/{len(self.ornek)} bitti | {r['ornek_id']} kare {r['kare']} "
                         f"({float(r['zaman_sn']):.1f} sn) | dedektor: {SINIF_AD[int(r['det_sinif'])]} "
                         f"{float(r['conf']):.2f} | kutu {x2 - x1}x{y2 - y1}px", (8, 56), 0, 0.55, (255, 255, 255), 1)
        cv2.putText(ust, "1=A takimi 2=B takimi 3=A kaleci 4=B kaleci 5=hakem 6=yanlis tespit 7=belirsiz | "
                         "Z=geri al | S/Esc=kaydet+cik", (8, 84), 0, 0.55, (255, 255, 255), 1)
        return np.vstack([ust, govde])

    def calis(self):
        cv2.namedWindow(self.WIN, cv2.WINDOW_AUTOSIZE)
        while True:
            i = self.sira()
            if i is None:
                print("Tum ornekler etiketlendi.")
                break
            r = self.ornek[i]
            if r["mac"] not in self.okuyucu:
                self.okuyucu[r["mac"]] = KareOkuyucu(r["mac"])
            ekran = self.ciz(self.okuyucu[r["mac"]].oku(int(r["kare"])), r)
            while True:
                cv2.imshow(self.WIN, ekran)
                k = cv2.waitKey(30) & 0xFF
                if cv2.getWindowProperty(self.WIN, cv2.WND_PROP_VISIBLE) < 1:
                    k = ord("s")
                if ord("1") <= k <= ord("7"):
                    e = k - ord("0")
                    self.gt[r["ornek_id"]] = dict(ornek_id=r["ornek_id"], mac=r["mac"], kare=r["kare"],
                                                  x1=r["x1"], y1=r["y1"], x2=r["x2"], y2=r["y2"],
                                                  det_sinif=r["det_sinif"], etiket=e, etiket_ad=ETIKET[e])
                    self.gecmis.append(r["ornek_id"])
                    self.kaydet()
                    break
                if k in (ord("z"), ord("Z")):
                    if self.gecmis:
                        self.gt.pop(self.gecmis.pop(), None)
                        self.kaydet()
                    break
                if k in (ord("s"), ord("S"), 27):
                    self.kaydet()
                    cv2.destroyAllWindows()
                    print(f"Kaydedildi: {GT} ({len(self.gt)}/{len(self.ornek)})")
                    return
        self.kaydet()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hazirla", action="store_true", help="ornek listesini bir kez olustur")
    a = ap.parse_args()
    hazirla() if a.hazirla else Etiketleyici().calis()
