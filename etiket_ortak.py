"""
etiket_ortak.py - top_etiket.py ve takim_etiket.py icin ortak: mac tanimlari, kilitli kare okuma,
ornek listesi butunluk kontrolu (SHA-256), atomik CSV yazma.
"""
import csv
import hashlib
import os

import cv2

from test_kilidi import kare_kilitli, kilit_kontrol

HERE = os.path.dirname(os.path.abspath(__file__))
SET_DIR = os.path.join(HERE, "olcum_setleri")
HASH_DOSYA = os.path.join(SET_DIR, "ornek_hash.txt")

# Ornekleme araliklari (video sn). Kilit (TEST_KILIDI.md) ayrica kod ile kontrol edilir.
MACLAR = {
    "barcelona": {
        "video": "barca_tactical.mp4",
        "aralik": (60.0, 720.0),
        # kamera kaleye donuk / olasi duran top pencereleri (10 sn'lik kontak sayfasindan gozle secildi)
        "duran_top": [(190, 210), (520, 550), (630, 650)],
        "takim_A": "A = Barcelona (lacivert-bordo)",
        "takim_B": "B = sari formali takim",
    },
    "eng_jpn": {
        "video": "videolar/england_japan_tactical_1080p.mp4",
        "aralik": (0.0, 2788.08),             # 1. devre (OLCUM_21a)
        # kale onu kalabaligi / korner / serbest vurus pencereleri (20 sn'lik kontak sayfasindan gozle secildi)
        "duran_top": [(640, 740), (1760, 1790), (1990, 2030), (2480, 2510), (2620, 2650)],
        "takim_A": "A = Ingiltere (beyaz)",
        "takim_B": "B = Japonya (lacivert)",
    },
}


def video_yolu(mac):
    return os.path.join(HERE, MACLAR[mac]["video"])


class KareOkuyucu:
    """Kilitli karelere erisimi kod duzeyinde reddeden okuyucu."""

    def __init__(self, mac):
        self.mac, self.yol = mac, video_yolu(mac)
        self.cap = cv2.VideoCapture(self.yol)
        if not self.cap.isOpened():
            raise SystemExit(f"HATA: video acilamadi: {self.yol}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.son = None

    def oku(self, kare):
        if kare_kilitli(self.yol, kare, self.fps):
            raise SystemExit(f"TEST KILIDI: {self.mac} kare {kare} kilitli aralikta. Bkz. TEST_KILIDI.md")
        if self.son is not None and self.son[0] == kare:
            return self.son[1]
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, int(kare))
        ok, img = self.cap.read()
        if not ok:
            raise SystemExit(f"HATA: {self.mac} kare {kare} okunamadi")
        self.son = (kare, img)
        return img


def aralik_kontrol(mac):
    a, b = MACLAR[mac]["aralik"]
    kilit_kontrol(video_yolu(mac), a, b, f"ornekleme {mac}")
    for x, y in MACLAR[mac]["duran_top"]:
        kilit_kontrol(video_yolu(mac), x, y, f"duran top {mac}")


def sha256(yol):
    # satir sonu normalize: git autocrlf ayari hash'i degistirmesin
    return hashlib.sha256(open(yol, "rb").read().replace(b"
", b"
")).hexdigest()


def hash_kaydet(ad):
    satirlar = {}
    if os.path.exists(HASH_DOSYA):
        for s in open(HASH_DOSYA, encoding="utf-8"):
            if s.strip():
                h, n = s.split()
                satirlar[n] = h
    satirlar[ad] = sha256(os.path.join(SET_DIR, ad))
    with open(HASH_DOSYA, "w", encoding="utf-8", newline="\n") as f:
        for n in sorted(satirlar):
            f.write(f"{satirlar[n]}  {n}\n")


def ornek_oku(ad):
    """Ornek listesini okur; commit'lenmis SHA-256 ile eslesmiyorsa durur (liste degistirilemez)."""
    yol = os.path.join(SET_DIR, ad)
    if not os.path.exists(yol):
        raise SystemExit(f"HATA: {yol} yok. Once --hazirla ile olusturulmali.")
    beklenen = None
    if os.path.exists(HASH_DOSYA):
        for s in open(HASH_DOSYA, encoding="utf-8"):
            if s.strip() and s.split()[1] == ad:
                beklenen = s.split()[0]
    if beklenen is None or sha256(yol) != beklenen:
        raise SystemExit(f"HATA: {ad} ornek_hash.txt ile eslesmiyor - ornek listesi degistirilmis olabilir.")
    rows = list(csv.DictReader(open(yol, encoding="utf-8")))
    for r in rows:                                   # ikinci savunma hatti: listede kilitli kare olamaz
        if kare_kilitli(video_yolu(r["mac"]), int(r["kare"]), float(r["fps"])):
            raise SystemExit(f"TEST KILIDI: {ad} icinde kilitli kare var: {r['mac']} {r['kare']}")
    return rows


def csv_yaz(yol, alanlar, satirlar):
    tmp = yol + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        for r in satirlar:
            w.writerow({k: r.get(k, "") for k in alanlar})
    os.replace(tmp, yol)


def csv_oku(yol):
    return list(csv.DictReader(open(yol, encoding="utf-8"))) if os.path.exists(yol) else []


def ekrana_sigdir(w, h, maks_w=1600, maks_h=860):
    return min(maks_w / w, maks_h / h, 1.0)
