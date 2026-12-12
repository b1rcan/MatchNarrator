"""
olcum24/ozellik.py - Her FN etiketi ve FP tahmini icin olcumleri (ozellikleri) cikarir.
Kategori karari kategori.py'de; bu dosya yalniz olcer. Cikti: olcum24/ozellikler.csv
"""
import numpy as np
import pandas as pd

from ortak import CIKTI, FPS, P, aralik_of, en_yakin, eslesme, kosu, nd_tablosu, zfmt

PD = P["POSS_DIST"]
W = 25  # +-1 sn (puanlama toleransi)


def hazirla(ar):
    r = kosu("v3", ar)
    nd = nd_tablosu(r["pl"], r["bt"])
    r["nd"] = nd
    r["ey_uygun"] = en_yakin(nd, (0, 1))
    r["ey_tum"] = en_yakin(nd, (0, 1, 2))
    # aday toplar: merkez, conf
    c = r["cand"]
    c = c.assign(cx=(c.x1 + c.x2) / 2, cy=(c.y1 + c.y2) / 2)
    r["cand"] = c
    # her sahiplik karesinin takimi
    pos = r["pos"].copy()
    pos["team"] = pos["track_id"].map(r["team"])
    r["pos"] = pos
    return r


def takim_harf(r, tid):
    t = r["team"].get(int(tid))
    return "?" if t is None else "AB"[int(t)]


def sahip_dizisi(r, f0, f1):
    ps = r["pos"][(r["pos"].frame >= f0) & (r["pos"].frame <= f1)]
    if ps.empty:
        return [], ""
    g = ps.groupby((ps.track_id != ps.track_id.shift()).cumsum())
    seq = [(int(x.track_id.iloc[0]), takim_harf(r, x.track_id.iloc[0]), len(x), int(x.frame.iloc[0])) for _, x in g]
    return seq, " > ".join(f"{a}{t}x{n}" for a, t, n, _ in seq)


def bolunmus_takim(r, tid):
    """M3 iz bolmesi: ayni ham izin parcalari farkli takim/rol aldiysa True."""
    iz = r["iz"]
    if int(tid) not in iz.index:
        return False
    ham = iz.at[int(tid), "iz_ham"]
    parcalar = iz[iz["iz_ham"] == ham]["m3"].unique()
    return len(parcalar) > 1


def ham_takim_karisik(r, tid):
    """M3 iz bolmesi: ayni ham izin parcalari hem A hem B takimina (kaleci dahil) atandiysa True."""
    iz = r["iz"]
    if int(tid) not in iz.index:
        return False
    ham = iz.at[int(tid), "iz_ham"]
    m = set(iz[iz["iz_ham"] == ham]["m3"])
    return bool(m & {"A_takimi", "A_kaleci"}) and bool(m & {"B_takimi", "B_kaleci"})


def pencere_olc(r, lf, w=W):
    f0, f1 = lf - w, lf + w
    bt = r["bt"].loc[f0:f1]
    o = {}
    o["top_bilinen"] = round(float(bt["bx"].notna().mean()), 3)
    o["top_tespit"] = round(float(r["ti"].index.to_series().between(f0, f1).sum() / (f1 - f0 + 1)), 3)
    eu = r["ey_uygun"].loc[f0:f1] if len(r["ey_uygun"].loc[f0:f1]) else None
    et = r["ey_tum"].loc[f0:f1]
    o["nd_min_uygun"] = round(float(eu["nd"].min()), 3) if eu is not None else np.nan
    o["nd_min_tum"] = round(float(et["nd"].min()), 3) if len(et) else np.nan
    # etiket karesindeki (ya da en yakin bilinen karedeki) en yakin uygun oyuncu
    if eu is not None:
        k = eu.index[np.argmin(np.abs(eu.index - lf))]
        o["nd_an"] = round(float(eu.at[k, "nd"]), 3)
        o["an_kare"] = int(k)
        o["an_iz"] = int(eu.at[k, "track_id"])
        o["an_h"] = float(eu.at[k, "h"])
    else:
        o["nd_an"], o["an_kare"], o["an_iz"], o["an_h"] = np.nan, np.nan, np.nan, np.nan
    # hakem (M3 rol 2) topa en yakin ve esik icinde, uygun oyuncu esik disinda
    if len(et):
        hk = et[(et["class_id"] == 2) & (et["nd"] < PD)]
        hk = [f for f in hk.index if not (eu is not None and f in eu.index and eu.at[f, "nd"] < PD)]
        o["hakem_sahip_kare"] = len(hk)
    else:
        o["hakem_sahip_kare"] = 0
    o["poss_kare"] = int(((r["pos"].frame >= f0) & (r["pos"].frame <= f1)).sum())
    seq, s = sahip_dizisi(r, f0, f1)
    o["sahipler"] = s
    o["sahip_iz_sayisi"] = len({a for a, *_ in seq})
    o["sahip_takimlar"] = "".join(sorted({t for _, t, *_ in seq}))
    # top izinin saha uzerindeki hareketi (sabit nesneye kilit belirtisi)
    sm = bt[["saha_x_m", "saha_y_m"]].dropna()
    o["top_hareket_m"] = round(float(np.hypot(*(sm.max() - sm.min()).to_numpy())), 2) if len(sm) >= 5 else np.nan
    # alternatif aday: secilen izden uzak, bir oyuncunun ayaginda (nd<POSS_DIST) duran aday olan kare sayisi
    c = r["cand"][(r["cand"].frame >= f0) & (r["cand"].frame <= f1)]
    alt = 0
    alt_conf = 0.0
    if len(c):
        pl = r["nd"][(r["nd"].frame >= f0) & (r["nd"].frame <= f1)]
        for f, g in c.groupby("frame"):
            pf = pl[pl.frame == f]
            if pf.empty:
                continue
            bx, by = (r["bt"].at[f, "bx"], r["bt"].at[f, "by"]) if f in r["bt"].index else (np.nan, np.nan)
            for cx, cy, cf in zip(g.cx, g.cy, g.conf):
                ndc = np.hypot(pf.fx - cx, pf.fy - cy) / pf.h
                j = int(np.argmin(ndc.to_numpy()))
                hj = float(pf.h.iloc[j])
                uzak = np.isnan(bx) or np.hypot(cx - bx, cy - by) > hj
                if ndc.iloc[j] < PD and uzak and cf >= 0.3:
                    alt += 1
                    alt_conf = max(alt_conf, float(cf))
                    break
    o["alt_aday_kare"] = alt
    o["alt_aday_maxconf"] = round(alt_conf, 3)
    # aday (sahiplik degisimi) kaydi
    ea = r["ea"][(r["ea"].frame >= f0) & (r["ea"].frame <= f1)]
    o["adaylar"] = "; ".join(f"{zfmt(x.sec)} {x.kimden}{takim_harf(r, x.kimden)}->{x.kime}{takim_harf(r, x.kime)} "
                            f"{x.tip if isinstance(x.tip, str) else '-'} {x.neden} n{x.alici_kare}"
                            for x in ea.itertuples())
    o["red_nedenler"] = ",".join(sorted(set(ea["neden"].dropna())))
    return o


def main():
    res = {a: eslesme(a) for a in ("T1", "T2", "BIRLESIK")}
    B = res["BIRLESIK"]
    # tutarlilik: birlesik = T1 + T2
    for k in ("fn", "fp"):
        assert len(B[k]) == len(res["T1"][k]) + len(res["T2"][k]), k
    print("BIRLESIK FN", len(B["fn"]), "FP", len(B["fp"]), "TP", len(B["m"]), "tip karisikligi", len(B["cm"]))
    gt, ev = B["gt"], B["ev"]
    cmg = {i: j for i, j in B["cm"]}
    cme = {j: i for i, j in B["cm"]}
    import degerlendir as dg
    tm = dg.match(gt.loc[B["fn"]], ev.loc[B["fp"]], 3.0)      # ayni tip, <=3 sn (1-3 sn kayma)
    tmg = {i: j for i, j in tm}
    tme = {j: i for i, j in tm}
    matched_ev = {j: i for i, j in B["m"]}
    matched_gt = {i: j for i, j in B["m"]}
    K = {a: hazirla(a) for a in ("T1", "T2")}
    rows = []
    for i in B["fn"]:
        t = float(gt.sec[i]); a = aralik_of(t); r = K[a]
        lf = int(round(t * FPS))
        o = dict(tur="FN", aralik=a, zaman=zfmt(t), sec=t, kare=lf, etiket_tip=gt.tip[i], sistem_tip="",
                 kimden="", kime="")
        # en yakin sistem olayi (herhangi tip)
        d = (ev.sec - t).abs()
        j = int(d.idxmin())
        o["en_yakin_olay"] = f"{ev.tip[j]} {zfmt(ev.sec[j])} ({ev.sec[j] - t:+.2f} sn{', eslesmis' if j in matched_ev else ''})"
        o["tip_karisik_ile"] = zfmt(ev.sec[cmg[i]]) if i in cmg else ""
        o["kayma_ile"] = f"{zfmt(ev.sec[tmg[i]])} ({ev.sec[tmg[i]] - t:+.2f})" if i in tmg else ""
        o.update(pencere_olc(r, lf))
        rows.append(o)
    for j in B["fp"]:
        t = float(ev.sec[j]); a = aralik_of(t); r = K[a]
        lf = int(ev.frame[j])
        kd, km = int(ev.kimden[j]), int(ev.kime[j])
        o = dict(tur="FP", aralik=a, zaman=zfmt(t), sec=t, kare=lf, etiket_tip="", sistem_tip=ev.tip[j],
                 kimden=f"{kd}{takim_harf(r, kd)}", kime=f"{km}{takim_harf(r, km)}")
        d = (gt.sec - t).abs()
        i = int(d.idxmin())
        o["en_yakin_olay"] = f"etiket {gt.tip[i]} {zfmt(gt.sec[i])} ({t - gt.sec[i]:+.2f} sn{', eslesmis' if i in matched_gt else ''})"
        o["tip_karisik_ile"] = zfmt(gt.sec[cme[j]]) if j in cme else ""
        o["kayma_ile"] = f"{zfmt(gt.sec[tme[j]])} ({t - gt.sec[tme[j]]:+.2f})" if j in tme else ""
        # ayni tipte +-1 sn icinde (eslesmis) etiket -> cift sayim
        near = gt[((gt.sec - t).abs() <= 1.0) & (gt.tip == ev.tip[j])]
        o["ayni_tip_yakin_etiket"] = len(near)
        o["etiket_2sn"] = int(((gt.sec - t).abs() <= 2.0).sum())
        o.update(pencere_olc(r, lf))
        # olayin kendisine ozel olcumler
        o["ayni_ham_iz"] = (kd // 1000 == km // 1000)
        o["kimden_bolunmus"] = bolunmus_takim(r, kd)
        o["kime_bolunmus"] = bolunmus_takim(r, km)
        o["kimden_ham_AB"] = ham_takim_karisik(r, kd)
        o["kime_ham_AB"] = ham_takim_karisik(r, km)
        o["kimden_m3"] = r["m3"].get(kd, "")
        o["kime_m3"] = r["m3"].get(km, "")
        ea = r["ea"]
        row = ea[(ea.frame == lf) & (ea.kimden == kd) & (ea.kime == km) & (ea.karar == "kabul")]
        o["alici_kare"] = int(row.alici_kare.iloc[0]) if len(row) else np.nan
        o["bosluk_sn"] = float(row.bosluk_sn.iloc[0]) if len(row) else np.nan
        o["mesafe_m"] = ev.mesafe_m[j]
        o["hiz_ms"] = ev.hiz_ms[j]
        # alici serisinde topun gercek tespit (top_izi) orani
        nrec = int(o["alici_kare"]) if not np.isnan(o["alici_kare"]) else 5
        o["alici_top_tespit"] = round(float(r["ti"].index.to_series().between(lf, lf + nrec - 1).sum() / nrec), 2)
        o["eski_son_kare"] = int(lf - round(o["bosluk_sn"] * FPS)) if not np.isnan(o["bosluk_sn"]) else np.nan
        # olay karesinde top gercek tespit mi interpolasyon mu
        o["olay_top_tespit"] = bool(r["bt"].at[lf, "detected"]) if lf in r["bt"].index else False
        # alicidan sonra 1 sn icinde top eski takima donuyor mu (seken / kisa sahiplik)
        ta = r["team"].get(kd)
        seq, _ = sahip_dizisi(r, lf, lf + 50)
        sonra = [(x, tt, n, f0) for x, tt, n, f0 in seq if x != km]
        o["sonraki_sahip"] = f"{sonra[0][0]}{sonra[0][1]} (+{(sonra[0][3] - lf) / FPS:.2f} sn)" if sonra else ""
        o["eski_takima_donus_1sn"] = bool(sonra and ta is not None and sonra[0][1] == "AB"[int(ta)]
                                          and (sonra[0][3] - lf) <= 25)
        rows.append(o)
    df = pd.DataFrame(rows)
    df.to_csv(f"{CIKTI}/ozellikler.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_colwidth", 60)
    print(df.drop(columns=["adaylar", "sahipler"]).to_string())


if __name__ == "__main__":
    main()
