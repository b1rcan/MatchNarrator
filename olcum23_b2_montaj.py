"""
olcum23_b2_montaj.py - B2 siniflamasinda bakilan sicak nokta montajlarini yeniden uretir (OLCUM_23 §4).
Her (mac, hucre) icin manifest'ten random_state=0 ile en cok 3 parca; adayin cevresi 80x80 px, 2x buyutulmus,
isaretsiz. Siniflama (olcum23_top/b2_sicak_sinif.csv) bu montajlara bakilarak yapildi; montajlar ilk kez
scratchpad'de ayni kodla uretilip sonra olcum23_top/b2_kontrol/'e kopyalandi.
Kullanim: python olcum23_b2_montaj.py
"""
import os

import cv2
import numpy as np
import pandas as pd

D = "C:/Users/gorur/veri/top_zor_negatif"
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "olcum23_top", "b2_kontrol")


def main():
    os.makedirs(O, exist_ok=True)
    m = pd.read_csv(D + "/manifest.csv")
    m["lx"], m["ly"] = m.cx - m.x0, m.cy - m.y0
    g = m.groupby(["mac", "hucre"]).agg(n=("dosya", "size"), sx=("saha_x", "median"), sy=("saha_y", "median")).reset_index()
    g = g.sort_values(["mac", "sx"]).reset_index(drop=True)
    tiles = []
    for i, r in g.iterrows():
        s = m[(m.mac == r.mac) & (m.hucre == r.hucre)].sample(min(3, int(r.n)), random_state=0)
        ims = []
        for _, q in s.iterrows():
            im = cv2.imread(f"{D}/images/{q.dosya}.jpg")
            x, y = int(q.lx), int(q.ly)
            im = cv2.copyMakeBorder(im, 40, 40, 40, 40, cv2.BORDER_CONSTANT)
            ims.append(cv2.resize(im[y:y + 80, x:x + 80], (160, 160), interpolation=cv2.INTER_NEAREST))
        while len(ims) < 3:
            ims.append(np.zeros((160, 160, 3), np.uint8))
        t = cv2.copyMakeBorder(np.hstack(ims), 22, 4, 2, 2, cv2.BORDER_CONSTANT)
        cv2.putText(t, f"{i} {r.mac[:3]} {r.hucre} n={r.n} y={r.sy:.1f}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (0, 255, 255), 1)
        tiles.append(t)
    for k in range(0, len(tiles), 16):
        ch = tiles[k:k + 16]
        ch += [np.zeros_like(tiles[0])] * ((4 - len(ch) % 4) % 4)
        cv2.imwrite(f"{O}/sicak_{k // 16}.jpg", np.vstack([np.hstack(ch[j:j + 4]) for j in range(0, len(ch), 4)]))


if __name__ == "__main__":
    main()
