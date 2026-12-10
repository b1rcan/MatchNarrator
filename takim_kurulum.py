"""
takim_kurulum.py - Mac basi gozetimli takim kurulumu: her sinif icin 5 ornek kutu secimi.

  python takim_kurulum.py --mac barcelona
  python takim_kurulum.py --mac eng_jpn

Aday kareler mac araliginden (etiket_ortak.MACLAR) sabit tohumla rastgele secilir ve takim_gt orneklerinden
(olcum_setleri/ornek_takim.csv) her birine EN AZ 5 sn uzaktadir (degerlendirmedeki +-2 sn iz pencereleriyle
cakismaz). Kilitli araliklar (TEST_KILIDI.md) kare okuyucuda kodla reddedilir. Kutular mevcut dedektorden
(best.pt, oyuncu/kaleci/hakem, conf 0.30, imgsz 960, extract_v2 saha maskesi) gelir.

Fare: kutuya tikla = sec.  Tuslar:
  1 = A takimi  2 = B takimi  3 = A kaleci  4 = B kaleci  5 = hakem  6 = yanlis tespit (istege bagli)
  N / Bosluk = sonraki kare   B = onceki kare   Z = son secimi geri al   S / Esc = kaydet ve cik
Her sinif en fazla 5 ornek. Her islemden sonra olcum_setleri/kurulum_<mac>.json yazilir; tekrar
calistirinca kaldigi kareden devam eder. Var olan secimler korunur, yenileri ustune eklenir.

Arama modu (nadir siniflari bulmak icin):
  python takim_kurulum.py --mac eng_jpn --ara kaleci
  python takim_kurulum.py --mac eng_jpn --ara hakem
  Ayni aday kareler (GT'den >= 5 sn, kilit disi) bir kez taranir (dedektor; kalecide ayrica saha anahtar
  nokta homografisi) ve sonuc takim_onbellek/kurulum_tarama_<mac>.pkl'ye yazilir (yarida kesilirse devam eder).
  kaleci: once dedektorun KALECI dedigi kutuyu iceren kareler (guvene gore, aralarinda >= 3 sn), sonra
          ceza sahasi (+2 m) icinde oyuncu/kaleci olan "kale onu" kareleri.
  hakem : dedektorun HAKEM dedigi kutuyu iceren kareler (guvene gore, aralarinda >= 3 sn).
  Aranan kutular kalin turuncu cerceveyle vurgulanir ve ilki otomatik secilir. Her modun konumu ayri saklanir.
  Liste turlar halindedir: art arda iki kare (mumkunse) en az 3 sn aralikli; ayni an sonraki turlarda tekrar
  gelebilir. Liste sonunda/basinda N/B ust satirda LISTE SONU / LISTE BASI yazar.
  Tus testi (pencere acmaz, dosya yazmaz): python takim_kurulum_tus_testi.py
  --tarama-n N: yalniz ilk N adayi tara (varsayilan hepsi).
"""
import argparse
import datetime
import json
import os
import pickle
import time

import cv2
import numpy as np

from etiket_ortak import HERE, MACLAR, SET_DIR, KareOkuyucu, aralik_kontrol, ekrana_sigdir, ornek_oku, video_yolu
from takim_etiket import field_mask, inside_field, SINIF_AD
from test_kilidi import kare_kilitli

SEED = 20261201
AYRIM_SN = 5.0
N_ADAY = 3000
HEDEF = 5
SINIF = {1: "A_takimi", 2: "B_takimi", 3: "A_kaleci", 4: "B_kaleci", 5: "hakem", 6: "yanlis_tespit"}
ZORUNLU = ["A_takimi", "B_takimi", "A_kaleci", "B_kaleci", "hakem"]
RENK = {"A_takimi": (255, 255, 0), "B_takimi": (255, 0, 255), "A_kaleci": (0, 165, 255),
        "B_kaleci": (0, 255, 0), "hakem": (0, 0, 255), "yanlis_tespit": (128, 128, 128)}


def aday_kareler(mac, fps):
    a, b = MACLAR[mac]["aralik"]
    gt_kareler = np.array(sorted({int(r["kare"]) for r in ornek_oku("ornek_takim.csv") if r["mac"] == mac}))
    rng = np.random.default_rng(SEED + (0 if mac == "barcelona" else 1))
    fa, fb = int(np.ceil(a * fps)), int(np.floor(b * fps)) - 1
    aday, deneme = [], 0
    while len(aday) < N_ADAY and deneme < 50 * N_ADAY:
        deneme += 1
        k = int(rng.integers(fa, fb + 1))
        if len(gt_kareler) and np.min(np.abs(gt_kareler - k)) < AYRIM_SN * fps:
            continue
        if kare_kilitli(video_yolu(mac), k, fps) or k in aday:
            continue
        aday.append(k)
    return aday


ARA_ARALIK_SN = 3.0     # arama listesinde iki kare arasi en az (ayni ani tekrar tekrar gostermemek icin)


class Kurulum:
    def __init__(self, mac, maks, ara=None, tarama_n=None):
        aralik_kontrol(mac)
        self.mac, self.maks, self.ara = mac, maks, ara
        self.okuyucu = KareOkuyucu(mac)
        self.fps = self.okuyucu.fps
        self.aday = aday_kareler(mac, self.fps)
        self.yol = os.path.join(SET_DIR, f"kurulum_{mac}.json")
        self.konum_anahtar = "konum" if ara is None else f"konum_ara_{ara}"
        self.json_onceki = {}
        self.ornekler, self.konum = [], 0
        if os.path.exists(self.yol):
            self.json_onceki = json.load(open(self.yol, encoding="utf-8"))
            self.ornekler = self.json_onceki["ornekler"]
            self.konum = int(self.json_onceki.get(self.konum_anahtar, 0))
        from ultralytics import YOLO
        self.model = YOLO(os.path.join(os.path.dirname(os.path.abspath(__file__)), "best.pt"))
        self.kutu_onbellek = {}
        self.secili = None
        self.tik = None
        self.mesaj = ""
        self.vurgu = {}                      # kare -> vurgulanacak kutu indeksleri
        self.liste = self.aday
        self.ara_ozet = ""
        if ara:
            self.liste, self.vurgu, self.ara_ozet = self.ara_listesi(ara, tarama_n)
            if not self.liste:
                raise SystemExit(f"Aranan ({ara}) icin aday kare bulunamadi.")
        self.konum = min(self.konum, len(self.liste) - 1)

    # ---------------- arama modu ----------------
    def tara(self, kaleci, tarama_n):
        """Aday kareleri dedektorle (kalecide ayrica anahtar nokta homografisiyle) bir kez tarar; onbellekli."""
        import takim_siniflandirici as ts
        onb_dir = os.path.join(HERE, "takim_onbellek")
        os.makedirs(onb_dir, exist_ok=True)
        onb = os.path.join(onb_dir, f"kurulum_tarama_{self.mac}.pkl")
        d = pickle.load(open(onb, "rb")) if os.path.exists(onb) else {}
        hedef = sorted(self.aday[:tarama_n] if tarama_n else self.aday)   # sirali okuma daha hizli
        eksik = [k for k in hedef if k not in d or (kaleci and d[k].get("ceza") is None)]
        saha = None
        if kaleci and eksik:
            from ultralytics import YOLO
            saha = YOLO(os.path.join(HERE, "football-pitch-detection.pt"))
        t0 = time.time()
        for n, k in enumerate(eksik):
            img = self.okuyucu.oku(k)                      # kilitli kare burada reddedilir
            kayit = d.get(k) or {"kutular": self.kutular(k, img), "ceza": None}
            if kaleci and kayit["ceza"] is None:
                H, _ = ts.tek_kare_homografi(saha, img, incelt=False)
                kayit["ceza"] = [] if H is None else [
                    i for i, b in enumerate(kayit["kutular"])
                    if b["det_sinif"] in (0, 1) and ts.ceza_sahasi_tarafi(H, (b["x1"] + b["x2"]) / 2, b["y2"])]
            d[k] = kayit
            if (n + 1) % 100 == 0 or n + 1 == len(eksik):
                pickle.dump(d, open(onb + ".tmp", "wb"))
                os.replace(onb + ".tmp", onb)
                el = time.time() - t0
                print(f"  tarama {n + 1}/{len(eksik)} | {el / 60:.1f} dk, kalan ~{el / (n + 1) * (len(eksik) - n - 1) / 60:.1f} dk",
                      flush=True)
        for k in hedef:
            self.kutu_onbellek[k] = d[k]["kutular"]
        return {k: d[k] for k in hedef}

    def _yayilmis(self, puanli, onceki=None):
        """(kare, puan) listesini puana gore siralar; aralarinda >= ARA_ARALIK_SN olanlar once, kalanlar sonra.

        Kalanlar da ayni kuralla turlar halinde dizilir. (Eskiden kalanlar tek blok halinde puan sirasiyla
        eklenirdi; esit puanlilar kare sirasinda kaldigi icin 14113, 14114, 14122 gibi ayni anin komsu kareleri
        art arda geliyordu: N/Bosluk sayaci arttiriyor ama goruntu degismiyor gibiydi.)"""
        uzak = lambda k, ref: all(abs(k - s) >= ARA_ARALIK_SN * self.fps for s in ref)
        kalan = [k for k, _ in sorted(puanli, key=lambda x: -x[1])]
        sira, onceki = [], list(onceki or [])
        while kalan:
            # turun ilk karesi bir onceki gosterilen kareye (tur siniri) de uzak olsun; mumkun degilse kural gevsetilir
            for sinir in (True, False):
                tur, sonra = [], []
                for k in kalan:
                    if uzak(k, tur if tur or not sinir else (sira or onceki)[-1:]):
                        tur.append(k)
                    else:
                        sonra.append(k)
                if tur:
                    break
            sira += tur
            kalan = sonra
        return sira

    def ara_listesi(self, ara, tarama_n):
        tr = self.tara(ara == "kaleci", tarama_n)
        cls = 1 if ara == "kaleci" else 2
        vurgu, puanli = {}, []
        for k, v in tr.items():
            ids = [i for i, b in enumerate(v["kutular"]) if b["det_sinif"] == cls]
            if ids:
                vurgu[k] = sorted(ids, key=lambda i: -v["kutular"][i]["conf"])
                puanli.append((k, max(v["kutular"][i]["conf"] for i in ids)))
        liste = self._yayilmis(puanli)
        ozet = f"{'kaleci' if cls == 1 else 'hakem'} sinifli kare: {len(liste)}"
        if ara == "kaleci":
            ceza = [(k, len(v["ceza"])) for k, v in tr.items() if v["ceza"] and k not in vurgu]
            for k, _ in ceza:
                vurgu[k] = list(tr[k]["ceza"])
            ek = self._yayilmis(ceza, onceki=liste[-1:])
            liste += ek
            ozet += f" + ceza sahasinda oyuncu olan kare: {len(ek)}"
        print(f"ARA {ara}: {len(tr)} aday tarandi -> {ozet}")
        return liste, vurgu, ozet

    def kutular(self, k, img):
        if k not in self.kutu_onbellek:
            field = field_mask(img)
            r = self.model.predict(img, classes=[0, 1, 2], conf=0.30, imgsz=960, device=0, verbose=False)[0]
            out = []
            for cls, conf, xyxy in zip(r.boxes.cls.int().tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.tolist()):
                x1, y1, x2, y2 = map(int, xyxy)
                if inside_field(field, (x1 + x2) / 2, y2):
                    out.append(dict(x1=x1, y1=y1, x2=x2, y2=y2, det_sinif=cls, conf=round(conf, 3)))
            self.kutu_onbellek[k] = out
        return self.kutu_onbellek[k]

    def sayim(self):
        return {s: sum(1 for o in self.ornekler if o["sinif"] == s) for s in SINIF.values()}

    def kaydet(self):
        d = dict(self.json_onceki)          # onceki alanlar (diger modlarin konumlari dahil) korunur
        d.update(mac=self.mac, video=MACLAR[self.mac]["video"], takim_A=MACLAR[self.mac]["takim_A"],
                 takim_B=MACLAR[self.mac]["takim_B"], tohum=SEED, aday_ayrim_sn=AYRIM_SN,
                 guncelleme=datetime.datetime.now().isoformat(timespec="seconds"),
                 sayim=self.sayim(), ornekler=self.ornekler)
        d[self.konum_anahtar] = self.konum
        d.setdefault("konum", 0)
        self.json_onceki = d
        tmp = self.yol + ".tmp"
        json.dump(d, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        os.replace(tmp, self.yol)

    def fare_cb(self, ev, x, y, flags, param):
        if ev == cv2.EVENT_LBUTTONDOWN:
            self.tik = (x, y)

    def kutu_bul(self, kutular, ox, oy, olcek):
        ic = [(b["x2"] - b["x1"]) * (b["y2"] - b["y1"]) for b in kutular]
        aday = [i for i, b in enumerate(kutular) if b["x1"] <= ox <= b["x2"] and b["y1"] <= oy <= b["y2"]]
        if aday:
            return min(aday, key=lambda i: ic[i])
        if not kutular:
            return None
        d = [np.hypot((b["x1"] + b["x2"]) / 2 - ox, (b["y1"] + b["y2"]) / 2 - oy) for b in kutular]
        i = int(np.argmin(d))
        return i if d[i] * olcek <= 25 else None

    def ciz(self, img, k, kutular, olcek):
        H, W = img.shape[:2]
        disp = cv2.resize(img, (int(W * olcek), int(H * olcek)), interpolation=cv2.INTER_AREA) if olcek < 1 else img.copy()
        secilmis = {(o["kare"], o["x1"], o["y1"], o["x2"], o["y2"]): o["sinif"] for o in self.ornekler}
        for i, b in enumerate(kutular):
            s = secilmis.get((k, b["x1"], b["y1"], b["x2"], b["y2"]))
            renk = RENK[s] if s else (0, 255, 255)
            kal = 3 if (s or i == self.secili) else 1
            p1 = (int(b["x1"] * olcek), int(b["y1"] * olcek))
            p2 = (int(b["x2"] * olcek), int(b["y2"] * olcek))
            if i in self.vurgu.get(k, []):        # arama modunda aranan kutu: kalin turuncu dis cerceve
                cv2.rectangle(disp, (p1[0] - 6, p1[1] - 6), (p2[0] + 6, p2[1] + 6), (0, 128, 255), 3)
                cv2.putText(disp, SINIF_AD[b["det_sinif"]], (p1[0] - 6, p1[1] - 10), 0, 0.5, (0, 128, 255), 2)
            cv2.rectangle(disp, p1, p2, (255, 255, 255) if i == self.secili else renk, kal)
        # sag panel
        PW = 320
        panel = np.zeros((disp.shape[0], PW, 3), np.uint8)
        if self.secili is not None and self.secili < len(kutular):
            b = kutular[self.secili]
            bw, bh = b["x2"] - b["x1"], b["y2"] - b["y1"]
            cx1, cy1 = max(b["x1"] - bw // 2, 0), max(b["y1"] - bh // 4, 0)
            cx2, cy2 = min(b["x2"] + bw // 2, W), min(b["y2"] + bh // 4, H)
            kes = img[cy1:cy2, cx1:cx2]
            s = min((PW - 10) / max(kes.shape[1], 1), 300 / max(kes.shape[0], 1))
            kes = cv2.resize(kes, (max(int(kes.shape[1] * s), 1), max(int(kes.shape[0] * s), 1)),
                             interpolation=cv2.INTER_CUBIC)
            panel[5:5 + kes.shape[0], 5:5 + kes.shape[1]] = kes
            cv2.putText(panel, f"dedektor: {SINIF_AD[b['det_sinif']]} {b['conf']:.2f}", (5, 325), 0, 0.5,
                        (255, 255, 255), 1)
        y = 360
        say = self.sayim()
        for kod, s in SINIF.items():
            cv2.putText(panel, f"{kod} {s}: {say[s]}/{HEDEF}" + ("" if s in ZORUNLU else " (istege bagli)"),
                        (5, y), 0, 0.5, RENK[s], 1)
            y += 24
        if all(say[s] >= HEDEF for s in ZORUNLU):
            cv2.putText(panel, "ZORUNLU SINIFLAR TAMAM - S", (5, y + 10), 0, 0.5, (0, 255, 0), 2)
        govde = np.hstack([disp, panel])
        ust = np.zeros((70, govde.shape[1], 3), np.uint8)
        m = MACLAR[self.mac]
        mod = f" | ARA {self.ara.upper()}" if self.ara else ""
        cv2.putText(ust, f"KURULUM {self.mac}{mod}: {m['takim_A']} | {m['takim_B']} | kare {k} ({k / self.fps:.1f} sn) "
                         f"{self.konum + 1}/{len(self.liste)}", (8, 24), 0, 0.6, (0, 255, 255), 1)
        if self.mesaj:
            cv2.putText(ust, self.mesaj, (ust.shape[1] - 160, 24), 0, 0.7, (0, 0, 255), 2)
        cv2.putText(ust, "Tikla=kutu sec | 1=A 2=B 3=A kaleci 4=B kaleci 5=hakem 6=yanlis | N/Bosluk=sonraki "
                         "B=onceki Z=geri al S/Esc=kaydet+cik", (8, 54), 0, 0.5, (255, 255, 255), 1)
        return np.vstack([ust, govde])

    def calis(self):
        win = f"takim_kurulum_{self.mac}"
        cv2.namedWindow(win, cv2.WINDOW_AUTOSIZE)
        cv2.setMouseCallback(win, self.fare_cb)
        while True:
            k = self.liste[self.konum]
            img = self.okuyucu.oku(k)
            kutular = self.kutular(k, img)
            olcek = ekrana_sigdir(img.shape[1], img.shape[0], *self.maks)
            self.secili, self.tik = (self.vurgu[k][0] if self.vurgu.get(k) else None), None
            self.mesaj = ""
            degisti = False
            while not degisti:
                cv2.imshow(win, self.ciz(img, k, kutular, olcek))
                t = cv2.waitKey(20) & 0xFF
                if cv2.getWindowProperty(win, cv2.WND_PROP_VISIBLE) < 1:
                    t = ord("s")
                if self.tik is not None:
                    tx, ty = self.tik
                    self.tik = None
                    if ty >= 70 and tx < int(img.shape[1] * olcek):
                        self.secili = self.kutu_bul(kutular, tx / olcek, (ty - 70) / olcek, olcek)
                if ord("1") <= t <= ord("6") and self.secili is not None:
                    s = SINIF[t - ord("0")]
                    b = kutular[self.secili]
                    zaten = any(o["kare"] == k and o["x1"] == b["x1"] and o["y1"] == b["y1"] and o["x2"] == b["x2"]
                                and o["y2"] == b["y2"] for o in self.ornekler)
                    if not zaten and self.sayim()[s] < HEDEF:
                        self.ornekler.append(dict(sinif=s, kare=k, zaman_sn=round(k / self.fps, 2), **b))
                        self.kaydet()
                    self.secili = None
                elif t in (ord("z"), ord("Z")) and self.ornekler:
                    self.ornekler.pop()
                    self.kaydet()
                elif t in (ord("n"), ord("N"), ord(" ")):
                    if self.konum + 1 < len(self.liste):
                        self.konum += 1
                        self.kaydet()
                        degisti = True
                    else:
                        self.mesaj = "LISTE SONU"
                elif t in (ord("b"), ord("B")):
                    if self.konum > 0:
                        self.konum -= 1
                        self.kaydet()
                        degisti = True
                    else:
                        self.mesaj = "LISTE BASI"
                elif t in (ord("s"), ord("S"), 27):
                    self.kaydet()
                    cv2.destroyAllWindows()
                    print(f"Kaydedildi: {self.yol} {self.sayim()}")
                    return


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mac", required=True, choices=list(MACLAR))
    ap.add_argument("--maks", default="1250x760", help="kare alaninin en buyuk boyutu GxY")
    ap.add_argument("--ara", choices=["kaleci", "hakem"], help="nadir sinifi iceren kareleri one al")
    ap.add_argument("--tarama-n", type=int, default=None, help="arama modunda yalniz ilk N aday taransin")
    a = ap.parse_args()
    Kurulum(a.mac, tuple(int(v) for v in a.maks.lower().split("x")), a.ara, a.tarama_n).calis()
