"""
top_gt_gozden.py - top GT gozden gecirme araci (kor yeniden etiketleme).

top_gt.csv'de durumu "gorunmuyor" / "emin_degil" olan TUM kareler (iki mac) karisik, sabit tohumlu
sirayla yeniden etiketlenir. Ekranda eski etiket / sistem ciktisi / tahmin GOSTERILMEZ (yalniz mac adi, i/N).
Kontrol kareleri: "gorunur" etiketli karelerden sabit tohumla (KONTROL_TOHUM) her mactan KONTROL_N kare ayni
siraya karistirilir, ekranda ayirt edilemez. Bunlarin yeni etiketi v11'e YAZILMAZ (gorunur satirlar dondurulmus
etiketle kopyalanir); yalniz etiketleyicinin tutarliligini olcmek icin top_gt_v11_kontrol.csv'ye yazilir.
Tuslar top_etiket.py ile ayni: sol tik = top merkezi | N = gorunmuyor | U = emin degilim | Z = geri al |
S/Esc = kaydet+cik | +/- zum.

Calistirma:  python top_gt_gozden.py [--maks 1400x760]
  --kontrol : GUI yok, gozden gecirilecek satir sayisi (mac x durum); dosya yazmaz
  --ozet    : GUI yok, top_gt_v11.csv ile top_gt.csv karsilastirmasi

Cikti: olcum_setleri/top_gt_v11.csv (tum satirlar + gozden: 1 = yeniden etiketlendi, 0 = kopya)
       olcum_setleri/top_gt_v11_kontrol.csv (kontrol kareleri: eski konum, yeni durum/konum, mesafe px)
Ilerleme: olcum_setleri/top_gt_v11_ilerleme.json (sira + tamamlananlar). Her islemden sonra ikisi de yazilir.
Dondurulmus top_gt.csv'ye dokunulmaz; SHA-256 etiket_hash.txt ile basta dogrulanir.
"""
import argparse
import collections
import json
import os
import random
import sys

import cv2
import numpy as np

from etiket_ortak import (SET_DIR, KareOkuyucu, csv_oku, csv_yaz, ekrana_sigdir, ornek_oku, sha256)

ORNEK = "ornek_top.csv"
GT = os.path.join(SET_DIR, "top_gt.csv")
V11 = os.path.join(SET_DIR, "top_gt_v11.csv")
ILERLEME = os.path.join(SET_DIR, "top_gt_v11_ilerleme.json")
KONTROL = os.path.join(SET_DIR, "top_gt_v11_kontrol.csv")
HASH = os.path.join(SET_DIR, "etiket_hash.txt")
GT_ALAN = ["mac", "kare", "x", "y", "durum"]
V11_ALAN = GT_ALAN + ["gozden"]
TOHUM = 23
KONTROL_TOHUM, KONTROL_N = 2311, 15                # gorunur kontrol kareleri: her mactan 15
DURUMLAR = ("gorunur", "gorunmuyor", "emin_degil")


def gt_hash_dogrula():
    beklenen = {}
    if os.path.exists(HASH):
        for s in open(HASH, encoding="utf-8"):
            if s.strip():
                h, n = s.split()
                beklenen[n] = h
    if sha256(GT) != beklenen.get("top_gt.csv"):
        sys.exit("HATA: top_gt.csv etiket_hash.txt ile eslesmiyor (dondurulmus GT degismis olabilir).")


def gt_satirlari():
    gt_hash_dogrula()
    return csv_oku(GT)


def anahtar(r):
    return f"{r['mac']}:{int(r['kare'])}"


def gozden_listesi(gt):
    """Gozden gecirilecek (gorunur olmayan) satirlar, mac+kare'ye gore deterministik temel sirada."""
    return sorted((r for r in gt if r["durum"] != "gorunur"), key=lambda r: (r["mac"], int(r["kare"])))


def kontrol_listesi(gt):
    """Gorunur etiketli karelerden sabit tohumla her mactan KONTROL_N kare (mac+kare'ye gore deterministik)."""
    rng = random.Random(KONTROL_TOHUM)
    out = []
    for mac in sorted({r["mac"] for r in gt}):
        aday = sorted((r for r in gt if r["mac"] == mac and r["durum"] == "gorunur"), key=lambda r: int(r["kare"]))
        out += rng.sample(aday, KONTROL_N)
    return out


def karisik_sira(gt):
    liste = [(r["mac"], int(r["kare"])) for r in gozden_listesi(gt) + kontrol_listesi(gt)]
    random.Random(TOHUM).shuffle(liste)
    return liste


def kontrol_satirlari(gt, il):
    """Kontrol kareleri: dondurulmus konum ile yeni etiket karsilastirmasi (etiketlenmemisler bos)."""
    yeni = {f"{t['mac']}:{int(t['kare'])}": t for t in il["tamam"]}
    out = []
    for r in sorted(kontrol_listesi(gt), key=lambda r: (r["mac"], int(r["kare"]))):
        t = yeni.get(anahtar(r))
        d = ""
        if t is not None and t["durum"] == "gorunur":
            d = round(float(np.hypot(float(t["x"]) - float(r["x"]), float(t["y"]) - float(r["y"]))), 1)
        out.append(dict(mac=r["mac"], kare=r["kare"], eski_x=r["x"], eski_y=r["y"],
                        yeni_durum=t["durum"] if t else "", yeni_x=t["x"] if t else "", yeni_y=t["y"] if t else "",
                        mesafe_px=d))
    return out


def ilerleme_oku():
    if not os.path.exists(ILERLEME):
        return None
    return json.load(open(ILERLEME, encoding="utf-8"))


def ilerleme_yaz(il):
    tmp = ILERLEME + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(il, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ILERLEME)


def v11_satirlari(gt, il):
    yeni = {f"{t['mac']}:{int(t['kare'])}": t for t in il["tamam"]}
    out = []
    for r in gt:
        t = yeni.get(anahtar(r)) if r["durum"] != "gorunur" else None     # kontrol kareleri v11'e yazilmaz
        if t is not None:
            out.append(dict(mac=r["mac"], kare=r["kare"], x=t["x"], y=t["y"], durum=t["durum"], gozden=1))
        else:
            out.append(dict(mac=r["mac"], kare=r["kare"], x=r["x"], y=r["y"], durum=r["durum"], gozden=0))
    return out


def kontrol():
    gt = gt_satirlari()
    liste = gozden_listesi(gt)
    c = collections.Counter((r["mac"], r["durum"]) for r in liste)
    print(f"Gozden gecirilecek satir: {len(liste)} (toplam GT {len(gt)}, gorunur kopya {len(gt) - len(liste)})"
          f" + gorunur kontrol karesi {len(kontrol_listesi(gt))} (her mactan {KONTROL_N}, tohum {KONTROL_TOHUM})")
    for (mac, d), n in sorted(c.items()):
        print(f"  {mac:10s} {d:12s} {n}")
    for mac in sorted({m for m, _ in c}):
        print(f"  {mac:10s} toplam        {sum(n for (m, _), n in c.items() if m == mac)}")
    il = ilerleme_oku()
    if il is None:
        print(f"Sira dosyasi yok ({ILERLEME}); olusturulmadi. Ilk calistirmada tohum {TOHUM} ile olusur.")
    else:
        print(f"Sira dosyasi var: {len(il['tamam'])}/{len(il['sira'])} tamam.")


def ozet():
    gt = gt_satirlari()
    if not os.path.exists(V11):
        sys.exit(f"HATA: {V11} yok; once etiketleme araci calistirilmali (python top_gt_gozden.py).")
    v = {anahtar(r): r for r in csv_oku(V11)}
    for mac in sorted({r["mac"] for r in gt}):
        eski = [r for r in gt if r["mac"] == mac]
        liste = [r for r in eski if r["durum"] != "gorunur"]
        gecen = [r for r in liste if v.get(anahtar(r), {}).get("gozden") == "1"]
        mat = collections.Counter()
        for r in gecen:
            mat[(r["durum"], v[anahtar(r)]["durum"])] += 1
        print(f"[{mac}] gozden gecirilen {len(gecen)} / kalan {len(liste) - len(gecen)} (hedef {len(liste)}); "
              f"gorunur'a donen {sum(n for (e, y), n in mat.items() if y == 'gorunur')}")
        print("  gecis (eski -> yeni):")
        print("  " + " " * 12 + "".join(f"{d:>12s}" for d in DURUMLAR))
        for e in ("gorunmuyor", "emin_degil"):
            print("  " + f"{e:12s}" + "".join(f"{mat[(e, y)]:12d}" for y in DURUMLAR))
    il = ilerleme_oku()
    if il is None:
        return
    k = kontrol_satirlari(gt, il)
    print(f"[kontrol] gorunur etiketli {len(k)} kare (dondurulmus konuma gore tutarlilik):")
    for mac in sorted({r["mac"] for r in k}) + ["toplam"]:
        kk = [r for r in k if mac == "toplam" or r["mac"] == mac]
        bitti = [r for r in kk if r["yeni_durum"]]
        gor = [r for r in bitti if r["yeni_durum"] == "gorunur"]
        m = np.array([r["mesafe_px"] for r in gor], float)
        ek = (f"; mesafe medyan {np.median(m):.1f} px, <=5 px {int((m <= 5).sum())}, <=10 px {int((m <= 10).sum())}, "
              f"en cok {m.max():.1f} px") if len(m) else ""
        print(f"  {mac:10s} etiketlenen {len(bitti)}/{len(kk)}; yine gorunur {len(gor)}, gorunmuyor "
              f"{sum(r['yeni_durum'] == 'gorunmuyor' for r in bitti)}, emin_degil "
              f"{sum(r['yeni_durum'] == 'emin_degil' for r in bitti)}{ek}")


class Gozden:
    WIN = "top_gt_gozden"

    def __init__(self):
        self.gt = gt_satirlari()
        self.ornek = {(r["mac"], int(r["kare"])): r for r in ornek_oku(ORNEK)}   # hash dogrulamali
        self.gt_map = {(r["mac"], int(r["kare"])): r for r in self.gt}
        il = ilerleme_oku()
        if il is None:
            il = dict(tohum=TOHUM, sira=[list(k) for k in karisik_sira(self.gt)], tamam=[])
            ilerleme_yaz(il)
        else:
            beklenen = sorted(tuple(k) for k in il["sira"])
            gercek = sorted(karisik_sira(self.gt))
            if beklenen != gercek:
                sys.exit("HATA: ilerleme dosyasindaki sira, top_gt.csv'deki gozden gecirme + kontrol kumesiyle uyusmuyor.")
        self.il = il
        self.okuyucu = {}
        self.fare = None
        self.zum = 5
        self.tik = None
        self.maks = (1400, 760)

    def kaydet(self):
        ilerleme_yaz(self.il)
        csv_yaz(V11, V11_ALAN, v11_satirlari(self.gt, self.il))
        csv_yaz(KONTROL, ["mac", "kare", "eski_x", "eski_y", "yeni_durum", "yeni_x", "yeni_y", "mesafe_px"],
                kontrol_satirlari(self.gt, self.il))

    def bitenler(self):
        return {(t["mac"], int(t["kare"])) for t in self.il["tamam"]}

    def sira(self):
        b = self.bitenler()
        for i, (mac, kare) in enumerate(self.il["sira"]):
            if (mac, int(kare)) not in b:
                return i
        return None

    def isaretle(self, mac, kare, durum, x="", y=""):
        self.il["tamam"].append(dict(mac=mac, kare=int(kare), x=x, y=y, durum=durum))
        self.kaydet()

    def fare_cb(self, ev, x, y, flags, param):
        self.fare = (x, y)
        if ev == cv2.EVENT_LBUTTONDOWN:
            self.tik = (x, y)

    def ciz(self, img, olcek, mac, n_bitti):
        H, W = img.shape[:2]
        disp = cv2.resize(img, (int(W * olcek), int(H * olcek)), interpolation=cv2.INTER_AREA) if olcek < 1 else img.copy()
        ust = np.zeros((60, disp.shape[1], 3), np.uint8)
        cv2.putText(ust, f"{n_bitti + 1}/{len(self.il['sira'])} | {mac}", (8, 22), 0, 0.6, (0, 255, 255), 1)
        cv2.putText(ust, "Sol tik = top merkezi | N = gorunmuyor | U = emin degilim | Z = geri al | "
                         "S/Esc = kaydet+cik | +/- zum", (8, 48), 0, 0.55, (255, 255, 255), 1)
        if self.fare is not None and self.fare[1] >= 60:
            fx, fy = self.fare[0], self.fare[1] - 60
            ox, oy = fx / olcek, fy / olcek
            R = max(8, int(150 / self.zum))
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
            bx = disp.shape[1] - S - 10 if fx < disp.shape[1] / 2 else 10
            by = disp.shape[0] - S - 10 if fy < disp.shape[0] / 2 else 10
            disp[by:by + S, bx:bx + S] = buy
            cv2.drawMarker(disp, (fx, fy), (0, 0, 255), cv2.MARKER_CROSS, 14, 1)
        return np.vstack([ust, disp])

    def calis(self):
        self.kaydet()                                   # dosya her an tam
        cv2.namedWindow(self.WIN, cv2.WINDOW_AUTOSIZE)
        cv2.setMouseCallback(self.WIN, self.fare_cb)
        while True:
            i = self.sira()
            if i is None:
                print("Tum gozden gecirme satirlari etiketlendi.")
                break
            mac, kare = self.il["sira"][i][0], int(self.il["sira"][i][1])
            if mac not in self.okuyucu:
                self.okuyucu[mac] = KareOkuyucu(mac)
            img = self.okuyucu[mac].oku(kare)           # kilitli aralikta SystemExit
            olcek = ekrana_sigdir(img.shape[1], img.shape[0], *self.maks)
            self.tik = None
            sonraki = False
            while not sonraki:
                cv2.imshow(self.WIN, self.ciz(img, olcek, mac, len(self.il["tamam"])))
                k = cv2.waitKey(15) & 0xFF
                if cv2.getWindowProperty(self.WIN, cv2.WND_PROP_VISIBLE) < 1:
                    k = ord("s")
                if self.tik is not None:
                    tx, ty = self.tik
                    self.tik = None
                    if ty >= 60:
                        self.isaretle(mac, kare, "gorunur", round(tx / olcek, 1), round((ty - 60) / olcek, 1))
                        sonraki = True
                elif k in (ord("n"), ord("N")):
                    self.isaretle(mac, kare, "gorunmuyor"); sonraki = True
                elif k in (ord("u"), ord("U")):
                    self.isaretle(mac, kare, "emin_degil"); sonraki = True
                elif k in (ord("z"), ord("Z")):
                    if self.il["tamam"]:
                        self.il["tamam"].pop()
                        self.kaydet()
                        sonraki = True
                elif k in (ord("+"), ord("=")):
                    self.zum = min(self.zum + 1, 12)
                elif k in (ord("-"), ord("_")):
                    self.zum = max(self.zum - 1, 2)
                elif k in (ord("s"), ord("S"), 27):
                    self.kaydet()
                    cv2.destroyAllWindows()
                    print(f"Kaydedildi: {V11} ({len(self.il['tamam'])}/{len(self.il['sira'])})")
                    return
        self.kaydet()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--kontrol", action="store_true", help="GUI yok: gozden gecirilecek satir sayilari")
    ap.add_argument("--ozet", action="store_true", help="GUI yok: v11 - top_gt karsilastirmasi")
    ap.add_argument("--maks", default="1400x760")
    a = ap.parse_args()
    if a.kontrol:
        kontrol()
    elif a.ozet:
        ozet()
    else:
        g = Gozden()
        g.maks = tuple(int(v) for v in a.maks.lower().split("x"))
        g.calis()
