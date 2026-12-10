"""
takim_kurulum_tus_testi.py - takim_kurulum.Kurulum.calis() tus akisinin pencere acmadan testi.

  .venv\\Scripts\\python.exe takim_kurulum_tus_testi.py

cv2 pencere fonksiyonlari sahte (tuslar senaryodan gelir), kaydet() bellekte kalir: kurulum_*.json yazilmaz.
Kareler gercek videodan KareOkuyucu ile okunur (kilitli kareler yine reddedilir); arama listesi
takim_onbellek/kurulum_tarama_<mac>.pkl'den salt-okunur kurulur (dedektor/YOLO yuklenmez).
Denetlenenler, normal mod ve --ara kaleci / --ara hakem icin:
  - sinif atamasindan (4) sonra N ve Bosluk sonraki kareye gecer (konum +1, kare no ve goruntu degisir;
    arama modunda yeni kare oncekinden >= ARA_ARALIK_SN uzak), B onceki kareye doner, n/b kucuk harf de calisir;
  - liste sonunda N / basinda B konumu degistirmez, LISTE SONU / LISTE BASI uyarisi verir;
  - arama listelerinde art arda gelen ayni an (< ARA_ARALIK_SN) sayisi.
"""
import copy
import json
import os
import pickle
import sys

import numpy as np

import takim_kurulum as tk
from etiket_ortak import SET_DIR, KareOkuyucu

HATA = []


def kontrol(kosul, mesaj):
    print(("  OK   " if kosul else "  HATA ") + mesaj)
    if not kosul:
        HATA.append(mesaj)


class SahteCv2:
    """takim_kurulum icindeki cv2'nin yerine: pencere islevleri sahte, digerleri gercek cv2."""

    def __init__(self, gercek):
        self._g = gercek
        self.senaryo, self.nesne = [], None

    def __getattr__(self, ad):
        return getattr(self._g, ad)

    def namedWindow(self, *a, **k): pass
    def setMouseCallback(self, *a, **k): pass
    def imshow(self, *a, **k): pass
    def destroyAllWindows(self): pass
    def getWindowProperty(self, *a): return 1.0

    def waitKey(self, ms):
        if not self.senaryo:
            raise RuntimeError("senaryo bitti ama calis() donmedi")
        adim = self.senaryo.pop(0)
        if isinstance(adim, tuple):          # ("tik", x, y): ekran koordinatinda fare tiklamasi
            self.nesne.tik = adim[1:]
            return -1
        return ord(adim)


def kurulum_olustur(mac, ara, okuyucu):
    k = tk.Kurulum.__new__(tk.Kurulum)        # __init__ YOLO yukler ve dosya okur; burada elle kurulur
    k.mac, k.maks, k.ara = mac, (1250, 760), ara
    k.okuyucu, k.fps = okuyucu, okuyucu.fps
    k.aday = tk.aday_kareler(mac, k.fps)
    k.yol = None
    k.konum_anahtar = "konum" if ara is None else f"konum_ara_{ara}"
    yol = os.path.join(SET_DIR, f"kurulum_{mac}.json")
    k.json_onceki = json.load(open(yol, encoding="utf-8")) if os.path.exists(yol) else {}
    k.ornekler = copy.deepcopy(k.json_onceki.get("ornekler", []))
    k.konum, k.kutu_onbellek, k.secili, k.tik, k.mesaj, k.vurgu = 0, {}, None, None, "", {}
    k.liste, k.ara_ozet = k.aday, ""
    k.kayit_sayisi = 0

    def kaydet():                             # dosyaya yazmaz
        k.kayit_sayisi += 1
    k.kaydet = kaydet
    sahte_kutu = [dict(x1=600, y1=300, x2=660, y2=440, det_sinif=0, conf=0.9)]
    if ara:
        d = pickle.load(open(os.path.join(tk.HERE, "takim_onbellek", f"kurulum_tarama_{mac}.pkl"), "rb"))
        k.tara = lambda kaleci, n: {a: d[a] for a in sorted(k.aday) if a in d}
        k.liste, k.vurgu, k.ara_ozet = k.ara_listesi(ara, None)
        k.kutular = lambda kare, img: d[kare]["kutular"] if kare in d else sahte_kutu
    else:
        k.kutular = lambda kare, img: sahte_kutu
    # gosterilen her kareyi kaydet
    k.gosterilen = []
    gercek_ciz = k.ciz

    def ciz(img, kare, kutular, olcek):
        if not k.gosterilen or k.gosterilen[-1][1] != kare or k.gosterilen[-1][0] != k.konum:
            k.gosterilen.append((k.konum, kare, img.copy()))
        k.son_mesaj = k.mesaj
        return gercek_ciz(img, kare, kutular, olcek)
    k.ciz = ciz
    return k


def calistir(k, sahte, senaryo, konum):
    k.konum, k.gosterilen = konum, []
    sahte.senaryo, sahte.nesne = list(senaryo), k
    k.calis()
    kontrol(not sahte.senaryo, f"senaryonun tamami tuketildi (kalan {len(sahte.senaryo)})")
    return [(p, kare) for p, kare, _ in k.gosterilen], [img for _, _, img in k.gosterilen]


def ayni_an_sayisi(k):
    esik = tk.ARA_ARALIK_SN * k.fps
    return sum(1 for a, b in zip(k.liste, k.liste[1:]) if abs(a - b) < esik)


def mod_testi(mac, ara, okuyucu, sahte):
    print(f"\n=== {mac} | {'normal' if ara is None else '--ara ' + ara} ===")
    k = kurulum_olustur(mac, ara, okuyucu)
    n = len(k.liste)
    esik = tk.ARA_ARALIK_SN * k.fps
    if ara:
        print(f"  liste {n} kare, art arda ayni an (< {tk.ARA_ARALIK_SN} sn): {ayni_an_sayisi(k)}")
    # tiklama koordinati: sahte kutunun ortasi (ust bant 70 px), olcek hesaplanir
    img0 = okuyucu.oku(k.liste[0])
    olcek = tk.ekrana_sigdir(img0.shape[1], img0.shape[0], *k.maks)

    # 1) asil hata senaryosu: kutuya 4 ata -> N; tekrar sec+4 -> Bosluk; B; n; b; S
    c = min(1, n - 3)
    kutular_c = k.kutular(k.liste[c], None)
    b = kutular_c[0]
    tik = ("tik", int((b["x1"] + b["x2"]) / 2 * olcek), int(70 + (b["y1"] + b["y2"]) / 2 * olcek))
    tik2_kutu = k.kutular(k.liste[c + 1], None)[0]
    tik2 = ("tik", int((tik2_kutu["x1"] + tik2_kutu["x2"]) / 2 * olcek),
            int(70 + (tik2_kutu["y1"] + tik2_kutu["y2"]) / 2 * olcek))
    ornek0 = len(k.ornekler)
    gos, imgs = calistir(k, sahte, [tik, "4", "N", tik2, "4", " ", "B", "n", "b", "s"], c)
    beklenen = [c, c + 1, c + 2, c + 1, c + 2, c + 1]
    kontrol([p for p, _ in gos] == beklenen, f"konum sirasi {[p for p, _ in gos]} == {beklenen}")
    kontrol(all(kare == k.liste[p] for p, kare in gos), "gosterilen kare = liste[konum]")
    for i, (ad, (p1, k1), (p2, k2)) in enumerate(zip(["4 sonra N", "4 sonra Bosluk", "B", "n", "b"],
                                                      gos, gos[1:])):
        fark = float(np.abs(imgs[i].astype(np.int16) - imgs[i + 1]).mean())
        kontrol(k1 != k2 and fark > 0, f"{ad}: kare {k1} -> {k2} degisti (goruntu farki {fark:.2f})")
        if ara:
            kontrol(abs(k1 - k2) >= esik, f"{ad}: {abs(k1 - k2) / k.fps:.1f} sn >= {tk.ARA_ARALIK_SN} sn")
    kontrol(gos[1][1] == gos[3][1], "B ile N sonrasi kareye geri donuldu")
    print(f"  bellekte eklenen ornek: {len(k.ornekler) - ornek0} (B_kaleci {k.sayim()['B_kaleci']}/{tk.HEDEF}), "
          f"kaydet() cagrisi: {k.kayit_sayisi} (dosya yazilmadi)")

    # 2) liste sonu: N konumu degistirmez, uyari verir; sonra B bir geri gider
    gos, _ = calistir(k, sahte, ["N", " ", "B", "s"], n - 1)
    kontrol([p for p, _ in gos] == [n - 1, n - 2], f"liste sonunda N/Bosluk yerinde, B geri: {[p for p, _ in gos]}")
    # 3) liste basi: B konumu degistirmez, uyari verir
    gos, _ = calistir(k, sahte, ["b", "s"], 0)
    kontrol([p for p, _ in gos] == [0] and k.son_mesaj == "LISTE BASI",
            f"liste basinda B yerinde, mesaj '{k.son_mesaj}'")
    gos, _ = calistir(k, sahte, ["n", "s"], n - 1)
    kontrol(k.son_mesaj == "LISTE SONU", f"liste sonunda N mesaji '{k.son_mesaj}'")
    return k


def eski_ayni_an(k):
    """Duzeltme oncesi _yayilmis (kalanlar tek blok) ile ayni listenin art arda ayni an sayisi - karsilastirma."""
    def eski(puanli):
        puanli = sorted(puanli, key=lambda x: -x[1])
        once, sonra = [], []
        for kk, _ in puanli:
            (once if all(abs(kk - s) >= tk.ARA_ARALIK_SN * k.fps for s in once) else sonra).append(kk)
        return once + sonra
    yeni = k._yayilmis
    k._yayilmis = lambda puanli, onceki=None: eski(puanli)
    liste, _, _ = k.ara_listesi(k.ara, None)
    k._yayilmis = yeni
    esik = tk.ARA_ARALIK_SN * k.fps
    return sum(1 for a, b in zip(liste, liste[1:]) if abs(a - b) < esik), len(liste)


def main():
    gercek = tk.cv2
    sahte = SahteCv2(gercek)
    tk.cv2 = sahte
    try:
        for mac in ["barcelona", "eng_jpn"]:
            okuyucu = KareOkuyucu(mac)
            mod_testi(mac, None, okuyucu, sahte)
            for ara in ["kaleci", "hakem"]:
                k = mod_testi(mac, ara, okuyucu, sahte)
                e, ne = eski_ayni_an(k)
                y = ayni_an_sayisi(k)
                kontrol(len(k.liste) == ne and sorted(k.liste) == sorted(eski_liste(k)),
                        "liste icerigi ayni (yalniz sira degisti)")
                kontrol(y <= e, f"art arda ayni an: eski {e} -> yeni {y}")
    finally:
        tk.cv2 = gercek
    print("\nSONUC:", "GECTI" if not HATA else f"{len(HATA)} HATA")
    sys.exit(1 if HATA else 0)


def eski_liste(k):
    k2 = copy.copy(k)
    k2._yayilmis = lambda puanli, onceki=None: [kk for kk, _ in puanli]
    liste, _, _ = tk.Kurulum.ara_listesi(k2, k.ara, None)
    return liste


if __name__ == "__main__":
    main()
