"""
olcum23_b2_veri.py - OLCUM_23 Aday B2 egitim verisi: zor negatiflerden "yedek top" sinifini ve kilitli
araliklara 30 sn'den yakin parcalari cikarir. SoccerNet parcalari (top_parca_v1) degismez.

Siniflama sicak nokta (1 m saha hucresi) basina gorsel; olcum23_top/b2_sicak_sinif.csv (her hucreden 3
yakin plan kirpma incelendi). yedek_top = tac/kale cizgisi yakininda, duragan, top gorunuslu nesne (cizgi uzerine
homografi sapmasiyla birkac m iceri dusenler dahil); boya isareti, ekipman (mikrofon, sise, direk), diger kalir.

Kullanim: python olcum23_b2_veri.py
Cikti: C:/Users/gorur/veri/top_zor_negatif_b2/{images,labels,manifest.csv}, C:/Users/gorur/veri/top_parca_v1/data_b2.yaml,
       olcum23_top/b2_veri_ozet.json
"""
import json
import os
import shutil

import pandas as pd

import etiket_ortak as E
from test_kilidi import kilitli_araliklar

HERE = os.path.dirname(os.path.abspath(__file__))
KAYNAK = "C:/Users/gorur/veri/top_zor_negatif"
HEDEF = "C:/Users/gorur/veri/top_zor_negatif_b2"
PARCA = "C:/Users/gorur/veri/top_parca_v1"
KILIT_PAY_SN = 30.0


def kilit_mesafe_sn(video, t):
    d = [0.0 if a <= t < b else min(abs(t - a), abs(t - b)) for a, b in kilitli_araliklar(video)]
    return min(d) if d else float("inf")


def main():
    m = pd.read_csv(os.path.join(KAYNAK, "manifest.csv"))
    s = pd.read_csv(os.path.join(HERE, "olcum23_top", "b2_sicak_sinif.csv"))
    m = m.merge(s[["mac", "hucre", "sinif", "cikar"]], on=["mac", "hucre"], how="left")
    assert m.sinif.notna().all(), "siniflanmamis hucre var"
    m["kilit_mesafe_sn"] = [kilit_mesafe_sn(E.video_yolu(r.mac), r.sn) for r in m.itertuples()]
    m["cikar_yedek"] = m.cikar == 1
    m["cikar_kilit"] = m.kilit_mesafe_sn < KILIT_PAY_SN
    kalan = m[~m.cikar_yedek & ~m.cikar_kilit]
    assert (kalan.kilit_mesafe_sn >= KILIT_PAY_SN).all() and (kalan.gt_mesafe_sn > 5).all()
    if os.path.isdir(HEDEF):
        shutil.rmtree(HEDEF)
    for d in ("images", "labels"):
        os.makedirs(os.path.join(HEDEF, d))
    for r in kalan.itertuples():
        shutil.copy2(os.path.join(KAYNAK, "images", r.dosya + ".jpg"), os.path.join(HEDEF, "images"))
        open(os.path.join(HEDEF, "labels", r.dosya + ".txt"), "w").close()
    kalan.drop(columns=["cikar"]).to_csv(os.path.join(HEDEF, "manifest.csv"), index=False)
    with open(os.path.join(PARCA, "data_b2.yaml"), "w") as f:
        f.write(f"path: {PARCA}\ntrain:\n  - images/train\n  - {HEDEF}/images\nval: images/val\nnames:\n  0: ball\n")
    oz = {}
    for mac, g in m.groupby("mac"):
        oz[mac] = dict(toplam=len(g), yedek_top=int(g.cikar_yedek.sum()), kilit_30sn=int(g.cikar_kilit.sum()),
                       ikisi=int((g.cikar_yedek & g.cikar_kilit).sum()),
                       kalan=int((~g.cikar_yedek & ~g.cikar_kilit).sum()),
                       kalan_sinif=g[~g.cikar_yedek & ~g.cikar_kilit].sinif.value_counts().to_dict())
    oz["toplam_kalan"] = len(kalan)
    oz["kalan_min_kilit_mesafe_sn"] = float(kalan.kilit_mesafe_sn.min())
    oz["kalan_min_gt_mesafe_sn"] = float(kalan.gt_mesafe_sn.min())
    json.dump(oz, open(os.path.join(HERE, "olcum23_top", "b2_veri_ozet.json"), "w"), indent=1)
    print(json.dumps(oz, indent=1))


if __name__ == "__main__":
    main()
