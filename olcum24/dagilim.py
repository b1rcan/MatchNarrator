"""
olcum24/dagilim.py - Oyuncu kutu yuksekligi ve top-ayak normalize sahiplik mesafesi (nd) dagilimlari:
Ingiltere-Japonya (kilitli test T1+T2; v3 ve v2.1 kosulari) ve Barcelona (gelistirme maci; v2.1 hatti,
veri_360_540 + veri_540_720 = 2 x 180 sn). Ayni yontem, ayni formul (events_v2.py ile ayni nd tanimi).
Cikti: olcum24/dagilim_ozet.csv, olcum24_gorseller/dagilim_karsilastirma.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ortak import CIKTI, GORSEL, KOK, KT, P, en_yakin, nd_tablosu  # noqa: E402

PD = P["POSS_DIST"]
SETLER = {
    "Barcelona v2.1": ([os.path.join(KOK, "veri_360_540"), os.path.join(KOK, "veri_540_720")], 720),
    "Ing-Jap v2.1": ([os.path.join(KT, "v21_T1"), os.path.join(KT, "v21_T2")], 1080),
    "Ing-Jap v3": ([os.path.join(KT, "v3_T1"), os.path.join(KT, "v3_T2")], 1080),
}
RENK = {"Barcelona v2.1": "#257de0", "Ing-Jap v2.1": "#f47230", "Ing-Jap v3": "#00b894"}


def yukle(klasor):
    pl = pd.read_csv(os.path.join(klasor, "players_fixed.csv"))
    bt = pd.read_csv(os.path.join(klasor, "ball_track.csv")).set_index("frame")
    tf = os.path.join(klasor, "teams_m3.csv") if os.path.exists(os.path.join(klasor, "teams_m3.csv")) \
        else os.path.join(klasor, "teams.csv")
    team = pd.read_csv(tf).set_index("track_id")["team"].to_dict()
    return pl, bt, team


def sabit_maske(bt, ey_tum):
    """'Sabit kilit' karesi: top izinin saha konumu 1 sn once ve 1 sn sonra 1 m'den az farkli VE
    (hakem dahil) en yakin oyuncu nd > 1 (top oyundan uzak, kipirdamayan bir noktada)."""
    xy = bt[["saha_x_m", "saha_y_m"]]
    d1 = np.hypot(*(xy.values - xy.shift(25).values).T)
    d2 = np.hypot(*(xy.values - xy.shift(-25).values).T)
    ndt = ey_tum["nd"].reindex(bt.index)
    return pd.Series((d1 < 1.0) & (d2 < 1.0) & (ndt > 1.0), index=bt.index)


def q(s, p):
    return float(np.nanpercentile(s, p)) if len(s) else np.nan


def olc(ad, klasorler, yuk):
    H, ND, AMB, POSS_ALL, NKARE, NTESPIT, NBIL = [], [], [], 0, 0, 0, 0
    ND_SH, NSABIT, DY = [], 0, []
    for k in klasorler:
        pl, bt, team = yukle(k)
        oy = pl[pl.class_id == 0]
        H.append((oy.y2 - oy.y1).to_numpy())
        nd = nd_tablosu(pl, bt, (0, 1))
        ey = en_yakin(nd, (0, 1))
        det = ey[ey["detected"].astype(bool)]           # yalniz topun GERCEK tespit edildigi kareler
        ND.append(det["nd"].to_numpy())
        sm = sabit_maske(bt, en_yakin(nd_tablosu(pl, bt, (0, 1, 2)), (0, 1, 2)))
        NSABIT += int(sm.sum())
        mb = det[(det["nd"] >= PD) & (det["nd"] < 1.0)]
        DY.append(((mb["by"] - mb["fy"]) / mb["h"]).to_numpy())   # <0: top ayak hizasinin ustunde
        ND_SH.append(det[~sm.reindex(det.index).fillna(False).to_numpy()]["nd"].to_numpy())
        NKARE += len(bt); NTESPIT += int(bt["detected"].astype(bool).sum()); NBIL += int(bt["bx"].notna().sum())
        POSS_ALL += int((ey["nd"] < PD).sum())
        # belirsizlik: sahiplik karesinde (nd<PD, tespitli top) karsi takimin en yakin oyuncusunun nd'si
        nd["team"] = nd["track_id"].map(team)
        sahip = det[det["nd"] < PD]
        g = nd.set_index("frame")
        for f, row in sahip.iterrows():
            t = team.get(int(row.track_id))
            if t is None:
                continue
            x = g.loc[[f]]
            x = x[(x["team"].notna()) & (x["team"] != t)]
            AMB.append(float(x["nd"].min()) if len(x) else np.nan)
    DY = np.concatenate(DY)
    H = np.concatenate(H); ND = np.concatenate(ND); AMB = np.array(AMB); ND_SH = np.concatenate(ND_SH)
    o = dict(set=ad, klasorler=";".join(os.path.relpath(k, KOK) for k in klasorler), kare=NKARE,
             top_tespit_orani=round(NTESPIT / NKARE, 3), top_bilinen_orani=round(NBIL / NKARE, 3),
             sahiplik_kare_orani=round(POSS_ALL / NKARE, 3),
             kutu_n=len(H), kutu_medyan_px=q(H, 50), kutu_q1_px=q(H, 25), kutu_q3_px=q(H, 75),
             kutu_p10_px=q(H, 10), kutu_p90_px=q(H, 90),
             kutu_medyan_px_1080=round(q(H, 50) * 1080 / yuk, 1),
             nd_n=len(ND), nd_medyan=q(ND, 50), nd_q1=q(ND, 25), nd_q3=q(ND, 75),
             nd_lt_045=round(float((ND < PD).mean()), 3), nd_lt_070=round(float((ND < 0.70).mean()), 3),
             nd_lt_100=round(float((ND < 1.0).mean()), 3),
             sabit_kilit_kare=NSABIT, sabit_kilit_orani=round(NSABIT / NKARE, 3),
             nd_sabit_haric_medyan=q(ND_SH, 50), nd_sabit_haric_lt_045=round(float((ND_SH < PD).mean()), 3),
             nd_sabit_haric_045_100=round(float(((ND_SH >= PD) & (ND_SH < 1.0)).mean()), 3),
             nd_045_100=round(float(((ND >= PD) & (ND < 1.0)).mean()), 3),
             orta_bant_n=len(DY), orta_bant_dy_medyan=round(float(np.median(DY)), 3),
             orta_bant_top_ayak_ustu_orani=round(float((DY < -0.3).mean()), 3),
             nd_px_medyan=None,
             belirsiz_n=len(AMB), karsi_nd_lt_045=round(float(np.nanmean(AMB < PD)), 3),
             karsi_nd_lt_100=round(float(np.nanmean(AMB < 1.0)), 3))
    return o, H, ND, yuk, ND_SH


def main():
    rows, data = [], {}
    for ad, (kl, yuk) in SETLER.items():
        o, H, ND, yuk, ND_SH = olc(ad, kl, yuk)
        rows.append(o); data[ad] = (H, ND, yuk, ND_SH)
        print(ad, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items()})
    df = pd.DataFrame(rows).drop(columns=["nd_px_medyan"])
    df = df.round(3)
    df.to_csv(os.path.join(CIKTI, "dagilim_ozet.csv"), index=False)

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(1, 3, figsize=(16, 5))
    b1 = np.arange(0, 161, 4)
    b2 = np.arange(0, 163, 6)
    b3 = np.arange(0, 3.0001, 0.05)
    ymax = 0
    for ad, (H, ND, yuk, ND_SH) in data.items():
        kw = dict(histtype="step", linewidth=2, density=False, color=RENK[ad])
        ax[0].hist(H, bins=b1, weights=np.full(len(H), 100 / len(H)), label=f"{ad} (medyan {np.median(H):.0f} px)", **kw)
        H2 = H * 1080 / yuk
        ax[1].hist(H2, bins=b2, weights=np.full(len(H2), 100 / len(H2)), label=f"{ad} (medyan {np.median(H2):.0f})", **kw)
        v = ND[ND <= 3.0]
        n_, _, _ = ax[2].hist(v, bins=b3, weights=np.full(len(v), 100 / len(ND)),
                              label=f"{ad}: medyan {np.median(ND):.2f}, <0,45 %{100 * (ND < PD).mean():.0f}, >3 %{100 * (ND > 3).mean():.0f}", **kw)
        ymax = max(ymax, n_.max())
        if ad == "Ing-Jap v3":
            v = ND_SH[ND_SH <= 3.0]
            ax[2].hist(v, bins=b3, weights=np.full(len(v), 100 / len(ND_SH)), histtype="step", linewidth=1.5,
                       linestyle="--", color=RENK[ad],
                       label=f"Ing-Jap v3, sabit kilit hariç: medyan {np.median(ND_SH):.2f}, <0,45 %{100 * (ND_SH < PD).mean():.0f}")
    ax[0].set(title="Oyuncu kutu yüksekliği (videonun pikseli)", xlabel="px", ylabel="kutuların yüzdesi (%)")
    ax[1].set(title="Kutu yüksekliği, 1080p ölçeğinde (Barcelona x1,5)", xlabel="px @1080p")
    ax[2].axvline(PD, color="#555555", linestyle="--", linewidth=1)
    ax[2].set_ylim(0, ymax * 1.8)
    ax[2].text(PD + 0.03, ymax * 1.2, f"POSS_DIST = {PD}", color="#555555", fontsize=9)
    ax[2].set(title="Top-ayak nd, en yakın oyuncu (top tespitli kareler)", xlabel="nd = mesafe / kutu boyu (0-3 gösterildi)",
              ylabel="karelerin yüzdesi (%)")
    for a in ax:
        a.legend(frameon=False, fontsize=8 if a is ax[2] else 8.5, loc="upper right")
        a.grid(axis="y", color="#e6e6e6", linewidth=0.6)
    fig.text(0.01, 0.005, "Barcelona: veri_360_540 + veri_540_720 (v2.1 hattı, 1280x720). İng-Jap: kilitli test T1+T2 (1920x1080). "
             "Not: v3 ve v2.1 farklı top izleri kullanır; nd dağılımı top izinin doğruluğuna da bağlıdır.", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    os.makedirs(GORSEL, exist_ok=True)
    fig.savefig(os.path.join(GORSEL, "dagilim_karsilastirma.png"), dpi=130)
    print(df.T.to_string())


if __name__ == "__main__":
    main()
