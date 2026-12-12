"""
olcum24/kategori.py - FN ve FP'leri kurallarla kategorilere ayirir (BETIMLEYICI; ayar yapilmaz).
Girdi: olcum24/ozellikler.csv (ozellik.py). Cikti: olcum24/hata_kategorileri.csv, olcum24/kategori_ozet.csv
Kurallar (oncelik sirasiyla) OLCUM_24_NIHAI_ANALIZ.md 3. bolumde yazili; burada kod esastir.
"""
import numpy as np
import pandas as pd

from ortak import CIKTI, FPS, P
from ozellik import hazirla

PD = P["POSS_DIST"]
BELIRSIZ_ND = 1.0     # karsi takimdan bir oyuncu topa bu kadar (oyuncu boyu) yakinsa sahip "belirsiz"
SABIT_M = 3.0         # +-1 sn'de top izinin saha uzerindeki en buyuk yayilimi bundan kucukse "sabit"
UZAK_ND = 1.0         # ... ve hicbir uygun oyuncuya bundan yakin degilse -> yanlis nesneye kilit
TOP_YOK = 0.5         # +-1 sn'de top izinin bilindigi kare orani bundan kucukse -> top yok
FILTRE_NEDEN = {"kisa_alim": "MIN_RECEIVE_FRAMES (kisa alim)", "kisa_kayip": "MIN_RECEIVE_FRAMES_LOSS (kisa kayip)",
                "ayni_kisi_id_degisimi": "ayni kisi/ID degisimi birlestirmesi", "bosluk_buyuk": "MAX_PASS_GAP_SEC (>3 sn bosluk)",
                "min_mesafe": "MIN_PASS_DIST_M (<3 m)", "imkansiz_hiz": "MAX_BALL_SPEED_MS (imkansiz hiz)"}


def karsi_takim_nd(r, f, tid):
    """f karesinde, tid'nin takimi disindaki (uygun: oyuncu/kaleci) en yakin oyuncunun nd'si."""
    t = r["team"].get(int(tid))
    q = r["nd"][(r["nd"].frame == f) & (r["nd"].class_id.isin([0, 1]))]
    if t is None or q.empty:
        return np.nan
    q = q[q.track_id.map(r["team"]) != t]
    return float(q.nd.min()) if len(q) else np.nan


def aday_sec(r, lf):
    ea = r["ea"][(r["ea"].frame >= lf - 25) & (r["ea"].frame <= lf + 25)]
    if ea.empty:
        return None
    return ea.loc[(ea.frame - lf).abs().idxmin()]


def fn_kategori(o, r):
    if isinstance(o.tip_karisik_ile, str):
        return "tip karisikligi", f"sistem {o.tip_karisik_ile}'de diger tipi verdi"
    if isinstance(o.kayma_ile, str):
        return "zaman kaymasi (1-3 sn)", f"ayni tip tahmin {o.kayma_ile}"
    if o.top_bilinen < TOP_YOK:
        return "top yok", f"+-1 sn'de top bilinen kare orani {o.top_bilinen:.2f}"
    if o.top_hareket_m < SABIT_M and o.nd_min_uygun > UZAK_ND:
        return "yanlis topa kilit", f"top izi sabit ({o.top_hareket_m:.1f} m), en yakin oyuncu nd {o.nd_min_uygun:.2f}"
    if o.hakem_sahip_kare >= 3:
        return "takim hatasi", f"topa en yakin kisi M3'te hakem ({o.hakem_sahip_kare} kare)"
    if o.poss_kare == 0:
        return "sahiplik mesafesi disinda", f"+-1 sn'de en yakin oyuncu nd {o.nd_min_uygun:.2f} >= {PD}"
    a = aday_sec(r, int(o.kare))
    if a is None:
        if o.sahip_iz_sayisi <= 1:
            return "sahiplik mesafesi disinda", f"pencerede yalniz {o.sahipler} sahip; diger oyuncu esik disinda"
        return "diger", f"sahiplik var ({o.sahipler}) ama pencerede degisim adayi yok (seri < MIN_POSS_FRAMES ya da disarida)"
    atip = a.tip if isinstance(a.tip, str) else ""
    acik = f"aday {a.zaman} {a.kimden}->{a.kime} tip '{atip}' {a.karar} {a.neden if isinstance(a.neden, str) else ''} alici {a.alici_kare} kare"
    if atip in ("PAS", "TOP KAYBI") and atip != o.etiket_tip:
        kn = karsi_takim_nd(r, int(a.frame), int(a.kime))
        if kn < BELIRSIZ_ND:
            return "belirsiz sahip", f"aday tipi etiketle celisiyor ve alicinin karsi takimindan oyuncu topa yakin (nd {kn:.2f}); " + acik
        return "takim hatasi", "olasi: " + acik
    if a.karar == "red" and a.neden in FILTRE_NEDEN:
        return "kisa sahiplik / olay filtresi", FILTRE_NEDEN[a.neden] + "; " + acik
    if a.karar == "red" and a.neden == "ayni_oyuncu":
        return "diger", "ayni oyuncu yeniden sahip (alicinin sahipligi gorulmedi); " + acik
    return "diger", "kabul edilen aday baska etiketle eslesti / zaman disi; " + acik


def fp_kategori(o, r):
    if isinstance(o.tip_karisik_ile, str):
        return "tip karisikligi", f"etiket {o.tip_karisik_ile} diger tipte"
    if isinstance(o.kayma_ile, str):
        return "zaman kaymasi (1-3 sn)", f"ayni tip etiket {o.kayma_ile}"
    if o.ayni_tip_yakin_etiket >= 1:
        return "diger", "cift sayim (+-1 sn'deki ayni tip etiket baska tahminle eslesmis)"
    if o.alici_top_tespit < TOP_YOK and not o.olay_top_tespit:
        return "top yok", f"alici serisinde top gercek tespit orani {o.alici_top_tespit:.2f} (sahiplik interpolasyonla)"
    if o.top_hareket_m < SABIT_M and o.nd_min_uygun > UZAK_ND:
        return "yanlis topa kilit", f"top izi sabit ({o.top_hareket_m:.1f} m)"
    if o.ayni_ham_iz:
        return "takim hatasi", "kimden ve kime ayni ham iz; M3 iz icinde takimi degistirdi"
    if (o.karsi_nd_eski < BELIRSIZ_ND) or (o.karsi_nd_olay < BELIRSIZ_ND):
        return "belirsiz sahip", (f"karsi takimdan oyuncu topa yakin: eski sahibin son karesinde nd {o.karsi_nd_eski:.2f}, "
                                  f"olay karesinde nd {o.karsi_nd_olay:.2f}")
    if o.alici_kare <= 8 and o.eski_takima_donus_1sn:
        return "kisa sahiplik / olay filtresi", f"alici {int(o.alici_kare)} kare, top 1 sn icinde eski takima dondu (filtre gecirdi)"
    return "diger", "karsiliksiz tespit (gercek degisim olabilir, etiket yok)"


def main():
    d = pd.read_csv(f"{CIKTI}/ozellikler.csv")
    K = {a: hazirla(a) for a in ("T1", "T2")}
    kn_e, kn_o = [], []
    for o in d.itertuples():
        if o.tur == "FP":
            r = K[o.aralik]
            kd, km = int(o.kimden[:-1]), int(o.kime[:-1])
            kn_e.append(round(karsi_takim_nd(r, int(o.eski_son_kare), kd), 3))
            kn_o.append(round(karsi_takim_nd(r, int(o.kare), km), 3))
        else:
            kn_e.append(np.nan); kn_o.append(np.nan)
    d["karsi_nd_eski"], d["karsi_nd_olay"] = kn_e, kn_o
    kat, acik = [], []
    for o in d.itertuples():
        k, a = (fn_kategori if o.tur == "FN" else fp_kategori)(o, K[o.aralik])
        kat.append(k); acik.append(a)
    d.insert(5, "kategori", kat)
    d.insert(6, "kural_aciklama", acik)
    d.to_csv(f"{CIKTI}/hata_kategorileri.csv", index=False)
    rows = []
    for tur in ("FN", "FP"):
        x = d[d.tur == tur]
        tab = pd.crosstab(x.kategori, x.aralik)
        tab["BIRLESIK"] = tab.sum(axis=1)
        tab = tab.reset_index(); tab.insert(0, "tur", tur)
        rows.append(tab)
    oz = pd.concat(rows, ignore_index=True).fillna(0)
    oz.to_csv(f"{CIKTI}/kategori_ozet.csv", index=False)
    print(oz.to_string(index=False))
    pd.set_option("display.width", 250, "display.max_colwidth", 140, "display.max_rows", 200)
    print(d[["tur", "aralik", "zaman", "etiket_tip", "sistem_tip", "kategori", "kural_aciklama"]].to_string())


if __name__ == "__main__":
    main()
