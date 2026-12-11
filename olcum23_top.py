"""
olcum23_top.py - OLCUM_23 deneyleri: taban / A / B / A+B, top_gt ile (TOP_KABUL_KURALI.md).

Olcum OLCUM_22 ile ayni: ayni +-3 sn parcalari (olcum22_top/onbellek), ayni GT ve olcutler (olcum22_top.olc).
  taban : best.pt adaylari + events_v2 izi (olcum23_iz.top_izi_k, A=None == olcum22_top.top_izi)
  A     : best.pt adaylari + iz + Aday A kurallari (A_PARAM, asagida; teshisten, top_gt'de taranmadi)
  B     : yalniz-top modeli adaylari (olcum23_top/aday_b/<mac>_<f0>_<f1>.pkl; ayni dilimleme) + iz (A=None)
  A+B   : B adaylari + Aday A
  C     : best.pt adaylari + iz + Aday C kurallari (C_PARAM, asagida; teshisten, top_gt'de taranmadi)
  AC    : best.pt adaylari + iz + Aday A + Aday C
  B2/AB2: Aday B2 modeli adaylari (olcum23_top/aday_b2/...) + iz (A=None) / + Aday A
GT: --gt v10 (dondurulmus top_gt.csv, varsayilan) | v11 (top_gt_v11.csv, kullanici gozden gecirmesi); v11 ciktilari
    sonuc_<aday>_v11.json / tahminler_<aday>_v11.csv.
Homografi her durumda onbellekteki (best.pt taramasindaki saha modeli) - B yalniz top dedektorunu degistirir.
Kullanim: python olcum23_top.py [--aday taban A B AB C AC B2 AB2] [--gt v10 v11] ; cikti olcum23_top/sonuc_<aday>.json, tahminler_<aday>_<mac>.csv
"""
import argparse
import json
import os
import pickle
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
import olcum22_top as T                                    # noqa: E402
_GT_OKU_V10 = T.gt_oku                                     # dondurulmus GT okuyucusu (v11 sonrasi geri konur)
from olcum23_iz import top_izi_k                           # noqa: E402

OUT = os.path.join(HERE, "olcum23_top")
OYUNCU = os.path.join(OUT, "oyuncu")
ADAY_B_DIR = {"B": os.path.join(OUT, "aday_b"), "AB": os.path.join(OUT, "aday_b"),
              "B2": os.path.join(OUT, "aday_b2"), "AB2": os.path.join(OUT, "aday_b2")}

# ---- Aday A parametreleri (OLCUM_23 teshisi, olcum23_top/teshis; top_gt'de TARAMA YOK, tek set) ----
# sabit_sn=2.0, sabit_m=1.5 : sahte kilitler (taca yakin duragan nesne, cim logosu) medyan 3.7 / 5.6 sn surer,
#     kilit boyunca konum yayilimi medyan 0.6 m, %75'i 1.6 m; gercek topun 1 m icinde kalma suresi %95'i 1.4 sn
#     (Barcelona) / 2.95 sn (Ing-Jap). 2 sn sahte kilitlerin cogunu yarida keser.
# sabit_oyuncusuz + oyuncu_px=100 @1080p : gercek top duragan kaldiginda (duran top, 2.2-7.8 sn) oyuncu 0-58 px
#     yaninda; gercek topun en yakin oyuncuya uzakligi %95'i 61 px @720p (=92 @1080p) / 100 px @1080p. Sahte
#     duragan kilitlerde en yakin oyuncu medyan 250 px (%25'i 91 px).
# oyuncusuz_sn=4.0 : hareketli de olsa iz 4 sn hicbir oyuncuya 100 px yaklasmazsa birak (uzun pas ~2-3 sn).
# yasak_m=2.0, yasak_sn=60 : birakilan sahte konum (yayilim %75'i 1.6 m) 60 sn yeniden yakalamaya ve iz gecisine
#     kapali; sicak noktalar dakikalarca kaliyor (ayni hucrede 2+ dk aday).
# yakalama_oyuncu : taca yakin sahte kilitlerin 16/35'i dogrudan yeniden yakalamada basladi (duragan nesne
#     DOGRULAMA_KARE'yi kolay doldurur); hazir aday izler arasinda oyuncuya yakin olan once secilir.
A_PARAM = dict(sabit_sn=2.0, sabit_m=1.5, sabit_oyuncusuz=True, oyuncusuz_sn=4.0, oyuncu_px_1080=100.0,
               yasak_sn=60.0, yasak_m=2.0, yakalama_oyuncu=True)


def a_param(yukseklik):
    A = dict(A_PARAM)
    A["oyuncu_px"] = A.pop("oyuncu_px_1080") * yukseklik / 1080.0
    return A


YUKSEKLIK = {"barcelona": 720, "eng_jpn": 1080}

# ---- Aday C parametreleri (OLCUM_23 teshisi; top_gt'de TARAMA YOK, tek set; kullanici tanimi + teshis) ----
# yedek_tac_m=3.5 : teshiste taca yakin duragan sahte nesnelerin homografiye gore taca uzakligi kumesi ~3.0 m
#     (97-99 m, 3.0 m); 35 hatanin 31'i < 3.5 m (2 m ile yalniz 11). Esik kullaniciyla birlikte teshis CSV'sinden
#     secildi (hatalar.csv + hata_sinif.csv), top_gt olcumunden degil. 1 m'den disaridaki adaylar zaten elenir.
# yedek_sabit_sn=2.0 : kullanici tanimi (>= 2 sn hareketsiz); sahte kilitler medyan 3.7 sn.
# yedek_sabit_m=1.5 : sahte konumun kilit boyunca yayilimi %75'i 1.6 m (A ile ayni).
# yedek_bosluk_sn=0.5 : dedektor sahte nesneyi her karede vermez; iz kaybi esigi TOP_KAYIP_SN = 0.5 sn.
# oyuncu_px_1080=100 : koruyucu kosul (kullanici taniminda yok): taca yakin duran GERCEK top (korner, tac atisi,
#     serbest vurus) duragan kaldiginda oyuncu 0-58 px yaninda; sahte taca yakin kilitlerde en yakin oyuncu medyan
#     250 px (%25'i 91 px). Zincirin herhangi bir karesinde oyuncu 100 px @1080p icindeyse aday yedek sayilmaz.
# gecis_sabit_sn=2.0, gecis_sabit_m=1.5 : "iz hareketsiz" tanimi A'nin duraganlik kuraliyla ayni gerekce.
# gecis_kare=3, gecis_sure_sn=0.4 : kullanici tanimi (>= 3 kare); yeniden yakalama dogrulamasiyla ayni
#     (DOGRULAMA_KARE=3, 0.4 sn, hiz tutarliligi PENCERE_TABAN_M + MAX_BALL_SPEED_MS*dt). Teshis: Ing-Jap yanlis yer
#     karelerinin 31/56'sinda gercek top dedektorde var ama izden medyan 37 m uzakta (pencere 3.4 m) reddedilmis.
C_PARAM = dict(yedek_tac_m=3.5, yedek_sabit_sn=2.0, yedek_sabit_m=1.5, yedek_bosluk_sn=0.5, oyuncu_px_1080=100.0,
               gecis_sabit_sn=2.0, gecis_sabit_m=1.5, gecis_kare=3, gecis_sure_sn=0.4)


def c_param(yukseklik):
    C = dict(C_PARAM)
    C["oyuncu_px"] = C.pop("oyuncu_px_1080") * yukseklik / 1080.0
    return C


def calistir(aday, gt_surum="v10"):
    gt_bilgi = {"surum": gt_surum}
    if gt_surum == "v11":                                  # tahmin_df de T.gt_oku kullanir; her cagrida acikca ayarlanir
        from etiket_ortak import sha256
        from top_gt_v11_oku import gt_oku_v11
        T.gt_oku = gt_oku_v11
        v11 = os.path.join(T.SET_DIR, "top_gt_v11.csv")
        gv = pd.read_csv(v11)
        gt_bilgi.update(sha256=sha256(v11), gozden=int(gv["gozden"].sum()),
                        hedef=int((_GT_OKU_V10()["durum"] != "gorunur").sum()))
        gt_bilgi["tam"] = gt_bilgi["gozden"] == gt_bilgi["hedef"]
        if not gt_bilgi["tam"]:
            print(f"UYARI: top_gt_v11.csv yarim: {gt_bilgi['gozden']}/{gt_bilgi['hedef']} kare gozden gecirildi", flush=True)
    else:
        T.gt_oku = _GT_OKU_V10
    gt = T.gt_oku()
    sonuc, tahmin_tum = {}, []
    for mac in ["barcelona", "eng_jpn"]:
        g = gt[gt.mac == mac]
        gtk = set(g.kare)
        A = a_param(YUKSEKLIK[mac]) if aday in ("A", "AB", "AC", "AB2") else None
        C = c_param(YUKSEKLIK[mac]) if aday in ("C", "AC") else None
        tahmin = {}
        iz_sure, iz_kare = 0.0, 0
        for fn in sorted(os.listdir(T.CACHE_DIR)):
            if not (fn.startswith(mac + "_") and fn.endswith(".pkl")):
                continue
            v = pickle.load(open(os.path.join(T.CACHE_DIR, fn), "rb"))
            cands = v["cands"]
            if aday in ADAY_B_DIR:
                b = pickle.load(open(os.path.join(ADAY_B_DIR[aday], fn), "rb"))
                assert (b["f0"], b["f1"]) == (v["f0"], v["f1"])
                cands = b["cands"]
            cdf = pd.DataFrame(cands, columns=["frame", "x1", "y1", "x2", "y2", "conf", "ic"])
            sc = cdf[cdf["ic"]][["frame", "x1", "y1", "x2", "y2", "conf"]].reset_index(drop=True)
            HOMO = T.homo_dict(v["hrows"])
            frames = np.arange(v["f0"], v["f1"] + 1)
            oy = pickle.load(open(os.path.join(OYUNCU, fn), "rb")) if (A is not None or C is not None) else None
            t0 = time.perf_counter()
            ball, _, log = top_izi_k(sc, HOMO, frames, v["fps"], A=A, oyuncu=oy, C=C)
            iz_sure += time.perf_counter() - t0
            iz_kare += len(frames)
            for k in [k for k in gtk if v["f0"] <= k <= v["f1"]]:
                bx, by = ball.at[k, "bx"], ball.at[k, "by"]
                tahmin[k] = None if np.isnan(bx) else (float(bx), float(by), float("nan"))
            # ham seviye (bilgi): GT karesinde en yuksek guvenli aday (saha maskesiz)
            for k in [k for k in gtk if v["f0"] <= k <= v["f1"]]:
                c = cdf[cdf.frame == k]
                tahmin.setdefault(("ham", k), None)
                if len(c):
                    r = c.iloc[int(np.argmax(c.conf.to_numpy()))]
                    tahmin[("ham", k)] = ((r.x1 + r.x2) / 2, (r.y1 + r.y2) / 2, float(r.conf))
        sis = {k: v_ for k, v_ in tahmin.items() if not isinstance(k, tuple)}
        ham = {k[1]: v_ for k, v_ in tahmin.items() if isinstance(k, tuple)}
        assert len(sis) == 150 and len(ham) == 150
        sonuc[mac] = {}
        for sev, tah in (("sistem", sis), ("ham", ham)):
            df = T.tahmin_df(mac, sev, tah)
            df["aday"] = aday
            df["gt"] = gt_surum
            df["seviye"] = sev
            tahmin_tum.append(df)
            sonuc[mac][sev] = {k: T.olc(dd, 10.0) for k, dd in T.kirilimlar(df).items()}
        sonuc[mac]["iz_ms_kare"] = 1000 * iz_sure / max(iz_kare, 1)
        sonuc[mac]["A"] = A
        sonuc[mac]["C"] = C
        sonuc[mac]["gt"] = gt_bilgi
    ek = "" if gt_surum == "v10" else "_" + gt_surum
    pd.concat(tahmin_tum).to_csv(os.path.join(OUT, f"tahminler_{aday}{ek}.csv"), index=False)
    json.dump(sonuc, open(os.path.join(OUT, f"sonuc_{aday}{ek}.json"), "w"), indent=1, default=float)
    T.gt_oku = _GT_OKU_V10
    return sonuc


def ozet(sonuc, aday):
    for mac in ["barcelona", "eng_jpn"]:
        s = sonuc[mac]["sistem"]["tum"]
        h = sonuc[mac]["ham"]["tum"]
        print(f"{aday:5s} {mac:9s} sistem isabet {s['isabet']['pay']}/{s['isabet']['payda']} yanlis_yer {s['yanlis_yer']['pay']} "
              f"kacirma {s['kacirma']['pay']} gorunmeyende {s['gorunmuyor_yanlis_top']['pay']}/{s['gorunmuyor_yanlis_top']['payda']} | "
              f"ham isabet {h['isabet']['pay']} | iz {sonuc[mac]['iz_ms_kare']:.2f} ms/kare")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--aday", nargs="+", default=["taban", "A"], choices=["taban", "A", "B", "AB", "C", "AC", "B2", "AB2"])
    ap.add_argument("--gt", nargs="+", default=["v10"], choices=["v10", "v11"])
    a = ap.parse_args()
    for g in a.gt:
        for ad in a.aday:
            print(f"[GT {g}]", end=" ")
            ozet(calistir(ad, g), ad)
