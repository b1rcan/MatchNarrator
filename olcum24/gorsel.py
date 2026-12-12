"""
olcum24/gorsel.py - Kategorilerden temsili ornek gorseller (olcum24_gorseller/*.png).
Kare videodan cv2 ile dogrudan okunur (kilitli araliklar bu analiz icin kullanici izniyle okunuyor; test kullanildi).
Cizim: oyuncu kutulari (beyaz = A Ingiltere, mavi = B Japonya, sari = kaleci, mor = M3 hakem; etiket = iz no + takim),
kirmizi artı = top izi (gercek tespit), turuncu = interpolasyonla doldurulmus top, gri daire = top adaylari,
yesil cizgi = en yakin uygun oyuncunun ayagina mesafe ve nd. Her panelin altinda/ustunde etiket ve sistem olayi.
"""
import os

import cv2
import numpy as np
import pandas as pd

from cizim import Video, ciz, kirp
from ortak import CIKTI, GORSEL, FPS, zfmt
from ozellik import hazirla

d = pd.read_csv(os.path.join(CIKTI, "hata_kategorileri.csv"))


def satir(tur, zaman):
    x = d[(d.tur == tur) & (d.zaman == zaman)]
    return x.iloc[0]


ORNEKLER = [
    # ad, aralik, [(kare, panel basligi)], vurgu izleri, baslik satirlari
    ("1_yanlis_topa_kilit_80-23.32", "T2", "FN", "80:23.32", None, (), []),
    ("2_belirsiz_sahip_tip_karisikligi_62-49.68", "T1", "FP", "62:49.68", "eski", (1875000, 2019000, 1554000), []),
    ("3_takim_hatasi_iz_bolme_61-05.48", "T1", "FP", "61:05.48", "eski", (437003, 437004), []),
    ("4_kisa_sahiplik_filtresi_80-46.64", "T2", "FN", "80:46.64", "cift", (674000, 654002), []),
    ("5_sahiplik_mesafesi_disinda_62-05.24", "T1", "FN", "62:05.24", "cift", (), []),
    ("6_zaman_kaymasi_TK_60-55.80", "T1", "FN", "60:55.80", "kayma", (1000, 543000, 11000), []),
]


def panel(V, r, f, vurgu, yazilar, zoom=True):
    img = ciz(V.kare(f), r, f, yazilar=yazilar, vurgu=vurgu, fs=1.05)
    full = cv2.resize(img, (1152, 648))
    if not zoom:
        return full
    bt = r["bt"]
    ok = f in bt.index and not np.isnan(bt.at[f, "bx"])
    if ok:
        cx, cy = bt.at[f, "bx"], bt.at[f, "by"]
    else:
        ey = r["ey_uygun"]
        cx, cy = 960, 540
    z = cv2.resize(kirp(img, cx, cy, 360, 360), (648, 648), interpolation=cv2.INTER_CUBIC)
    cv2.rectangle(z, (0, 0), (647, 647), (255, 255, 255), 2)
    cv2.putText(z, "yakin plan (top izi merkezli, 1,8x)", (8, 636), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    return np.hstack([full, z])


def main():
    os.makedirs(GORSEL, exist_ok=True)
    K = {a: hazirla(a) for a in ("T1", "T2")}
    V = Video()
    for ad, ar, tur, zaman, mod, vurgu, _ in ORNEKLER:
        r = K[ar]
        o = satir(tur, zaman)
        f = int(o.kare)
        bas = f"{tur} {zaman} | etiket: {o.etiket_tip if tur == 'FN' else '-'} | sistem: {o.sistem_tip if tur == 'FP' else '-'} " \
              f"{(o.kimden + '->' + o.kime) if tur == 'FP' else ''} | kategori: {o.kategori}"
        acik = str(o.kural_aciklama)[:150]
        paneller = []
        if mod == "eski":
            fe = int(o.eski_son_kare)
            paneller.append(panel(V, r, fe, vurgu, [bas, f"eski sahibin son karesi {fe} ({zfmt(fe / FPS)})"]))
            paneller.append(panel(V, r, f, vurgu, [f"olay karesi {f} ({zfmt(f / FPS)}) - alicinin ilk sahiplik karesi", acik]))
        elif mod == "cift":
            paneller.append(panel(V, r, f, vurgu, [bas, f"etiket karesi {f}", acik]))
            paneller.append(panel(V, r, f + 12, vurgu, [f"etiket + 0,5 sn (kare {f + 12})"]))
        elif mod == "kayma":
            paneller.append(panel(V, r, f, vurgu, [bas, f"etiket karesi {f} (rakibin ilk temasi)", acik]))
            ts = float(str(o.kayma_ile).split("(")[1].rstrip(")"))
            fs = int(round((o.sec + ts) * FPS))
            paneller.append(panel(V, r, fs, vurgu, [f"sistemin TOP KAYBI karesi {fs} ({zfmt(fs / FPS)}, {ts:+.2f} sn): "
                                                   "alicinin nd < 0,45 ilk karesi"]))
        else:
            paneller.append(panel(V, r, f, vurgu, [bas, f"etiket karesi {f}", acik]))
        out = np.vstack(paneller)
        cv2.imwrite(os.path.join(GORSEL, ad + ".png"), out)
        print(ad, out.shape)


if __name__ == "__main__":
    main()
