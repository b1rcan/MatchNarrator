"""
top_etiket.py - Top konumu yer-gercegi (GT) etiketleme araci.

Ornekler (bir kez, sabit tohum):  python top_etiket.py --hazirla
  Her mactan 150 kare: 135 zaman tabakasi (aralik 135 esit dilime bolunur, her dilimden 1 rastgele kare)
  + 15 "duran top / kale onu" karesi (etiket_ortak.MACLAR[...]["duran_top"] pencerelerinden).
  Barcelona 60-720 sn, Ingiltere-Japonya 1. devre. Kilitli araliklar (TEST_KILIDI.md) kodla dislanir.
  -> olcum_setleri/ornek_top.csv (+ SHA-256: olcum_setleri/ornek_hash.txt). Var olan liste ezilmez.

Etiketleme:  python top_etiket.py
  Sol tik = topun merkezi (durum=gorunur) | N = top gorunmuyor | U = emin degilim
  Z = geri al | S (veya Esc) = kaydet ve cik | + / - = buyutec zum
  Pencere ekrana sigmazsa: python top_etiket.py --maks 1200x650
  Her islemden sonra olcum_setleri/top_gt.csv yazilir; tekrar calistirinca kaldigi yerden devam eder.
"""
import argparse
import os
import sys

import cv2
import numpy as np

from etiket_ortak import (MACLAR, SET_DIR, KareOkuyucu, aralik_kontrol, csv_oku, csv_yaz, ekrana_sigdir,
                          hash_kaydet, ornek_oku, video_yolu)
from test_kilidi import kare_kilitli

SEED = 20261130
N_TABAKA, N_DURAN = 135, 15
ORNEK = "ornek_top.csv"
GT = os.path.join(SET_DIR, "top_gt.csv")
GT_ALAN = ["mac", "kare", "x", "y", "durum"]


def hazirla():
    yol = os.path.join(SET_DIR, ORNEK)
    if os.path.exists(yol):
        sys.exit(f"{yol} zaten var; ornek listesi degistirilmez.")
    os.makedirs(SET_DIR, exist_ok=True)
    rng = np.random.default_rng(SEED)
    rows = []
    for mac in ("barcelona", "eng_jpn"):
        aralik_kontrol(mac)
        cap = cv2.VideoCapture(video_yolu(mac))
        fps = cap.get(cv2.CAP_PROP_FPS)
        cap.release()
        a, b = MACLAR[mac]["aralik"]
        fa, fb = int(np.ceil(a * fps)), int(np.floor(b * fps)) - 1
        secilen = set()
        kenar = np.linspace(fa, fb + 1, N_TABAKA + 1).astype(int)
        for i in range(N_TABAKA):
            k = int(rng.integers(kenar[i], kenar[i + 1]))
            secilen.add(k)
            rows.append(dict(mac=mac, kare=k, fps=fps, tabaka=f"zaman_{i:03d}"))
        pencereler = MACLAR[mac]["duran_top"]
        for j in range(N_DURAN):
            x, y = pencereler[j % len(pencereler)]
            while True:
                k = int(rng.integers(int(x * fps), int(y * fps)))
                if k not in secilen:
                    break
            secilen.add(k)
            rows.append(dict(mac=mac, kare=k, fps=fps, tabaka=f"duran_top_{x}_{y}"))
    for r in rows:
        assert not kare_kilitli(video_yolu(r["mac"]), r["kare"], r["fps"])
    rows.sort(key=lambda r: (r["mac"], r["kare"]))
    for i, r in enumerate(rows):
        r["ornek_id"] = f"top_{i:03d}"
        r["zaman_sn"] = round(r["kare"] / r["fps"], 2)
    csv_yaz(yol, ["ornek_id", "mac", "kare", "zaman_sn", "fps", "tabaka"], rows)
    hash_kaydet(ORNEK)
    print(f"{len(rows)} ornek -> {yol}")
    for mac in MACLAR:
        m = [r for r in rows if r["mac"] == mac]
        print(f"  {mac}: {len(m)} kare ({sum(r['tabaka'].startswith('duran') for r in m)} duran top), "
              f"{min(r['zaman_sn'] for r in m)}-{max(r['zaman_sn'] for r in m)} sn")


class Etiketleyici:
    WIN = "top_etiket"

    def __init__(self):
        self.ornek = ornek_oku(ORNEK)
        self.gt = {(r["mac"], r["kare"]): r for r in csv_oku(GT)}
        self.gecmis = [k for k in ((r["mac"], r["kare"]) for r in self.ornek) if k in self.gt]
        self.okuyucu = {}
        self.fare = None
        self.zum = 5
        self.tik = None
        self.maks = (1400, 760)

    def sira(self):
        for i, r in enumerate(self.ornek):
            if (r["mac"], r["kare"]) not in self.gt:
                return i
        return None

    def kaydet(self):
        sirali = [self.gt[(r["mac"], r["kare"])] for r in self.ornek if (r["mac"], r["kare"]) in self.gt]
        csv_yaz(GT, GT_ALAN, sirali)

    def isaretle(self, r, durum, x="", y=""):
        k = (r["mac"], r["kare"])
        self.gt[k] = dict(mac=r["mac"], kare=r["kare"], x=x, y=y, durum=durum)
        self.gecmis.append(k)
        self.kaydet()

    def fare_cb(self, ev, x, y, flags, param):
        self.fare = (x, y)
        if ev == cv2.EVENT_LBUTTONDOWN:
            self.tik = (x, y)

    def ciz(self, img, olcek, r, i):
        H, W = img.shape[:2]
        disp = cv2.resize(img, (int(W * olcek), int(H * olcek)), interpolation=cv2.INTER_AREA) if olcek < 1 else img.copy()
        ust = np.zeros((60, disp.shape[1], 3), np.uint8)
        n_bitti = len(self.gt)
        cv2.putText(ust, f"{n_bitti}/{len(self.ornek)} bitti | {r['ornek_id']} {r['mac']} kare {r['kare']} "
                         f"({float(r['zaman_sn']):.1f} sn) [{r['tabaka']}]", (8, 22), 0, 0.6, (0, 255, 255), 1)
        cv2.putText(ust, "Sol tik = top merkezi | N = gorunmuyor | U = emin degilim | Z = geri al | "
                         "S/Esc = kaydet+cik | +/- zum", (8, 48), 0, 0.55, (255, 255, 255), 1)
        if self.fare is not None and self.fare[1] >= 60:
            fx, fy = self.fare[0], self.fare[1] - 60
            ox, oy = fx / olcek, fy / olcek                      # orijinal koordinat
            R = max(8, int(150 / self.zum))                      # buyutec yaricapi (orijinal px)
            pad = cv2.copyMakeBorder(img, R, R, R, R, cv2.BORDER_CONSTANT)
            cx, cy = int(round(ox)) + R, int(round(oy)) + R
            parca = pad[cy - R:cy + R, cx - R:cx + R]
            S = 300
            buy = cv2.resize(parca, (S, S), interpolation=cv2.INTER_NEAREST)
            cv2.line(buy, (S // 2, 0), (S // 2, S // 2 - 8), (0, 0, 255), 1)
            cv2.line(buy, (S // 2, S // 2 + 8), (S // 2, S), (0, 0, 255), 1)
            cv2.line(buy, (0, S // 2), (S // 2 - 8, S // 2), (0, 0, 255), 1)
            cv2.line(buy, (S // 2 + 8, S // 2), (S, S // 2), (0, 0, 255), 1)
            cv2.rectangle(buy, (0, 0), (S - 1, S - 1), (0, 255, 255), 2)
            cv2.putText(buy, f"x{S / (2 * R):.1f}", (5, 18), 0, 0.5, (0, 255, 255), 1)
            # buyuteci imlecten uzak koseye koy
            bx = disp.shape[1] - S - 10 if fx < disp.shape[1] / 2 else 10
            by = disp.shape[0] - S - 10 if fy < disp.shape[0] / 2 else 10
            disp[by:by + S, bx:bx + S] = buy
            cv2.drawMarker(disp, (fx, fy), (0, 0, 255), cv2.MARKER_CROSS, 14, 1)
        return np.vstack([ust, disp])

    def calis(self):
        cv2.namedWindow(self.WIN, cv2.WINDOW_AUTOSIZE)
        cv2.setMouseCallback(self.WIN, self.fare_cb)
        while True:
            i = self.sira()
            if i is None:
                print("Tum ornekler etiketlendi.")
                break
            r = self.ornek[i]
            if r["mac"] not in self.okuyucu:
                self.okuyucu[r["mac"]] = KareOkuyucu(r["mac"])
            img = self.okuyucu[r["mac"]].oku(int(r["kare"]))
            olcek = ekrana_sigdir(img.shape[1], img.shape[0], *self.maks)
            self.tik = None
            sonraki = False
            while not sonraki:
                cv2.imshow(self.WIN, self.ciz(img, olcek, r, i))
                k = cv2.waitKey(15) & 0xFF
                if cv2.getWindowProperty(self.WIN, cv2.WND_PROP_VISIBLE) < 1:
                    k = ord("s")
                if self.tik is not None:
                    tx, ty = self.tik
                    self.tik = None
                    if ty >= 60:
                        x, y = (tx) / olcek, (ty - 60) / olcek
                        self.isaretle(r, "gorunur", round(x, 1), round(y, 1))
                        sonraki = True
                elif k in (ord("n"), ord("N")):
                    self.isaretle(r, "gorunmuyor"); sonraki = True
                elif k in (ord("u"), ord("U")):
                    self.isaretle(r, "emin_degil"); sonraki = True
                elif k in (ord("z"), ord("Z")):
                    if self.gecmis:
                        self.gt.pop(self.gecmis.pop(), None)
                        self.kaydet()
                        sonraki = True                       # geri alinan kareye don
                elif k in (ord("+"), ord("=")):
                    self.zum = min(self.zum + 1, 12)
                elif k in (ord("-"), ord("_")):
                    self.zum = max(self.zum - 1, 2)
                elif k in (ord("s"), ord("S"), 27):
                    self.kaydet()
                    cv2.destroyAllWindows()
                    print(f"Kaydedildi: {GT} ({len(self.gt)}/{len(self.ornek)})")
                    return
        self.kaydet()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hazirla", action="store_true", help="ornek listesini bir kez olustur")
    ap.add_argument("--maks", default="1400x760", help="goruntu alaninin en buyuk boyutu GxY (ekrana sigmazsa kucult)")
    a = ap.parse_args()
    if a.hazirla:
        hazirla()
    else:
        e = Etiketleyici()
        e.maks = tuple(int(v) for v in a.maks.lower().split("x"))
        e.calis()
