"""sahiplik.py sinamasi. Calistirma:  <python> arayuz/test_sahiplik.py   (ya da pytest arayuz/test_sahiplik.py)

Veri: kilitli_test/v3_T1 (KOK'ta yoksa ANA_REPO'da; possession.csv/teams.csv .gitignore'da oldugu icin
worktree'de bulunmaz). Ek olarak bir sentetik ornek, elle hesaplanmis degerlerle.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import sahiplik  # noqa: E402
import yollar  # noqa: E402


def ornek_klasor(ad="v3_T1"):
    for kok in yollar.kokler_salt_okunur():
        p = kok / "kilitli_test" / ad
        if (p / "possession.csv").exists() and (p / "meta.json").exists():
            return p
    return None


def test_sentetik():
    # 10 kare [100,110): 100-102 A(iz 1), 103 B(iz 2), 104 takimsiz(iz 9), 105-109 sahipsiz; 120 aralik disi
    pos = pd.DataFrame({"frame": [100, 101, 102, 103, 104, 120], "track_id": [1, 1, 1, 2, 9, 1]})
    tm = pd.DataFrame({"track_id": [1, 2], "team": [0, 1]})
    oz = sahiplik.sahiplik_ozeti(pos, tm, 100, 110)
    assert (oz["toplam_kare"], oz["A_kare"], oz["B_kare"], oz["takimsiz_kare"], oz["sahipsiz_kare"]) == (10, 3, 1, 1, 5)
    assert oz["aralik_disi_satir"] == 1
    assert math.isclose(oz["yuzde_sahipli"]["A"], 75.0) and math.isclose(oz["yuzde_sahipli"]["B"], 25.0)
    assert math.isclose(sum(oz["yuzde_tum"].values()), 100.0)
    zs = sahiplik.zaman_serisi(pos, tm, 100, 110, fps=10, pencere_sn=0.4, adim_sn=0.1)
    assert len(zs) == 10 and math.isclose(zs["A_pay"].iloc[0], 100.0)       # kare 100: pencere 100-102 -> 3 A
    assert math.isnan(zs["A_pay"].iloc[-1])                                  # kare 109: pencere 107-109 sahipsiz
    print("sentetik: tamam", {k: oz[k] for k in ("A_kare", "B_kare", "sahipsiz_kare", "takimsiz_kare")})


def test_v3_t1():
    k = ornek_klasor()
    if k is None:
        print("ATLANDI: kilitli_test/v3_T1 (possession.csv) bulunamadi")
        return
    veri, hata = sahiplik.klasor_oku(k)
    assert hata is None, hata
    m = veri["meta"]
    oz = sahiplik.sahiplik_ozeti(veri["possession"], veri["teams"], m["start_frame"], m["end_frame"])
    # kare sayilari meta.json ile tutarli
    assert oz["toplam_kare"] == m["end_frame"] - m["start_frame"]
    assert oz["A_kare"] + oz["B_kare"] + oz["sahipsiz_kare"] + oz["takimsiz_kare"] == oz["toplam_kare"]
    assert oz["aralik_disi_satir"] == 0 and oz["yinelenen_kare"] == 0
    assert oz["sahipli_kare"] + oz["takimsiz_kare"] == oz["possession_satir"]
    # ball_track.csv (her kare bir satir) varsa kare sayisi onunla da ayni
    if (k / "ball_track.csv").exists():
        bt = pd.read_csv(k / "ball_track.csv", usecols=["frame"])
        assert len(bt) == oz["toplam_kare"] and bt["frame"].min() == m["start_frame"]
    # yuzde toplamlari 100
    assert math.isclose(sum(oz["yuzde_tum"].values()), 100.0, abs_tol=1e-9)
    assert math.isclose(oz["yuzde_sahipli"]["A"] + oz["yuzde_sahipli"]["B"], 100.0, abs_tol=1e-9)
    # zaman serisi: her noktada A+B = 100 (sahipli kare varsa), zaman ekseni aralik icinde
    zs = sahiplik.zaman_serisi(veri["possession"], veri["teams"], m["start_frame"], m["end_frame"], m["fps"])
    dolu = zs.dropna(subset=["A_pay"])
    assert ((dolu["A_pay"] + dolu["B_pay"] - 100.0).abs() < 1e-9).all()
    assert zs["t_sn"].min() >= m["start_frame"] / m["fps"] and zs["t_sn"].max() < m["end_frame"] / m["fps"]
    print(f"v3_T1 ({k}): tamam | toplam {oz['toplam_kare']} kare | A {oz['A_kare']} B {oz['B_kare']} "
          f"sahipsiz {oz['sahipsiz_kare']} takimsiz {oz['takimsiz_kare']} | sahipli karelerde A "
          f"{oz['yuzde_sahipli']['A']:.1f}% B {oz['yuzde_sahipli']['B']:.1f}% | tum karelerde "
          + ", ".join(f"{a} {v:.1f}%" for a, v in oz["yuzde_tum"].items()) + f" | seri {len(zs)} nokta")


if __name__ == "__main__":
    test_sentetik()
    test_v3_t1()
    print("TUM SINAMALAR GECTI")
