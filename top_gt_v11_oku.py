"""top_gt_v11_oku.py - top_gt_v11.csv okuyucu (olcum22_top.gt_oku ile ayni dogrulama disinda ayni yapi)."""
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SET_DIR = os.path.join(HERE, "olcum_setleri")


def gt_oku_v11(yol=None):
    """gt_oku() ile ayni sutunlar/tipler (mac,kare,x,y,durum,tabaka,fps,duran) + ek 'gozden' sutunu.
    Hash kontrolu yok; dosya yoksa acik hata."""
    yol = yol or os.path.join(SET_DIR, "top_gt_v11.csv")
    if not os.path.exists(yol):
        raise SystemExit(f"HATA: {yol} yok; once top_gt_gozden.py ile olusturulmali.")
    gt = pd.read_csv(yol)
    orn = pd.read_csv(os.path.join(SET_DIR, "ornek_top.csv"))
    df = gt.merge(orn[["mac", "kare", "tabaka", "fps"]], on=["mac", "kare"], how="left")
    assert df["tabaka"].notna().all(), "GT karesi ornek listesinde yok"
    df["duran"] = df["tabaka"].str.startswith("duran_top")
    return df.sort_values(["mac", "kare"]).reset_index(drop=True)
