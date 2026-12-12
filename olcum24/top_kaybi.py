"""
olcum24/top_kaybi.py - TOP KAYBI teshisi: 16 etiketin her biri icin sistemin o anda ne yaptigi ve 14 TOP KAYBI FP'si.
Girdi: olcum24/hata_kategorileri.csv (kategori.py), kilitli_test/v3_*/events_adaylar.csv.
Cikti: olcum24/top_kaybi.csv, olcum24/top_kaybi_ozet.json
'gorsel_not' sutunu otomatik DEGILDIR: olcum24 kontrol karelerine bakilarak elle yazilmis gozlemdir (belgede belirtildi).
"""
import json

import numpy as np
import pandas as pd

from ortak import CIKTI, FPS, eslesme, kosu, zfmt
from kategori import BELIRSIZ_ND, karsi_takim_nd
from ozellik import hazirla, takim_harf

GORSEL_NOT = {
    # FN (etiket) - etiket karesi ve +-0,5 sn kirpimlari
    ("FN", "60:55.80"): "Etiket karesinde 11000A (A) kutusu bir beyaz ve bir lacivert oyuncuyu birlikte kapsiyor (kutu birlesmesi); sistem 1,16 sn sonra 1000B->543000A TOP KAYBI veriyor (tolerans disi).",
    ("FN", "61:14.80"): "Top izi tac cizgisine yakin bos zeminde sabit; oyuncular uzakta (yanlis nesne).",
    ("FN", "61:18.84"): "Top beyaz 17001A'nin ayaginda; ham iz 17 M3'te A (17001) ve B (17002) parcalarina bolunmus; sistem 11001B->1000B PAS dedi.",
    ("FN", "61:37.80"): "Top beyaz/lacivert kumede (10000A, 987000A); sistem 1,76 sn sonra TOP KAYBI veriyor.",
    ("FN", "61:56.24"): "Etiket aninda top izi yok ve kamera hizla kayiyor; sistem 1 sn sonra 10001B->820002B (B->B) PAS verdi.",
    ("FN", "62:19.40"): "Ikili mucadele: lacivert 1642000B ile beyaz 10002A kutulari ust uste; sistem iki B oyuncusu arasinda 3 karelik alim gordu.",
    ("FN", "62:20.52"): "Top lacivert 883000B'de; rakip beyaz 5001A az once yakindaydi; sistem 883000B->1607000B (B->B) 2 kare.",
    ("FN", "80:38.20"): "Uzun top A kalecisine (562000A, sari) gidiyor; onceki sahiplikle bosluk > 3 sn -> aday reddedildi.",
    ("FN", "80:46.64"): "Beyaz 674000A ile lacivert 654002B ikili mucadele; rakip 2 kare tutuyor (esik 5).",
    ("FN", "81:51.16"): "Top bos alanda serbest; temas eden oyuncu topa nd < 0,45 yaklasmadan (ya da kare disinda) gecis oluyor.",
    ("FN", "82:15.36"): "Top lacivert 487000B ile beyaz 11000A arasinda (nd 0,59); sistem 2,7 sn once TOP KAYBI verdi.",
    ("FN", "82:20.08"): "Beyaz ve lacivert kutular ust uste (674000A, 487000B); top izi o karede yok.",
    # FP (TOP KAYBI tahmini) - eski sahibin son karesi, olay karesi, +0,5 sn
    ("FP", "60:50.92"): "Oyun disi kesit icinde (60:04.68-60:53.16); 425003A kutusundaki oyuncu koyu formali gorunuyor (iz icinde A/B karisik).",
    ("FP", "60:56.96"): "Lacivert 1000B'den beyaz 543000A'ya gecis gercek gorunuyor; etiket 60:55.80, sistem 1,16 sn gec.",
    ("FP", "61:05.48"): "Ayni lacivert oyuncu: iz 437 M3 tarafindan A (437003) ve B (437004) parcalarina bolunmus.",
    ("FP", "61:08.48"): "Eski 'sahip' 437004B'nin kutusu beyaz 684000A ile ust uste; top beyaz 492000A'ya gidiyor (etiket PAS).",
    ("FP", "61:22.08"): "Lacivert 17002B ile beyaz arasinda mucadele, top interpolasyonla 5001A'ya; etiketle eslesmiyor.",
    ("FP", "61:39.56"): "Eski sahip 10001B'nin kutusu beyaz 502001A ile ust uste; top beyaz 9001A'ya (etiket PAS 61:39.56).",
    ("FP", "61:54.08"): "Alici 10001B'nin kutusu beyaz 9001A ile ust uste (etiket PAS 61:53.76).",
    ("FP", "62:49.68"): "Alici 2019000B'nin kutusu beyaz 1554000A ile ust uste (etiket PAS 62:49.56).",
    ("FP", "82:10.80"): "Eski sahip bolgesinde beyaz ve lacivert yakin; olaydan sonra kamera kayiyor, top izi kayboluyor.",
    ("FP", "82:12.68"): "Lacivert 1453000B ile beyaz yan yana; top interpolasyonla (alici serisinde tespit %17).",
    ("FP", "82:23.48"): "Top interpolasyonla; alici 1647000B kutusu beyaz 1534001A ile ust uste.",
    ("FP", "82:24.52"): "Beyaz 1534001A topu lacivert kumeden alip suruyor: gercek top kaybi gibi gorunuyor, +-1 sn'de etiket yok.",
    ("FP", "82:43.84"): "Beyaz 1725000A ile lacivert 1705000B ust uste; 1 sn sonra top yine 1725000A'da.",
    ("FP", "82:47.32"): "Eski sahip 1705000B, beyaz 1725000A'nin yaninda; top beyaz 1872000A'ya gidiyor (etiket PAS).",
}


def sistem_ne(o):
    if o.tur == "FN":
        if o.kategori == "tip karisikligi":
            return f"PAS dedi ({o.tip_karisik_ile})"
        if o.kategori.startswith("zaman kaymasi"):
            return f"TOP KAYBI dedi ama zamani kaydi: {o.kayma_ile}"
        return f"olay yok ({o.kategori})"
    if o.kategori == "tip karisikligi":
        return f"etiket PAS ({o.tip_karisik_ile}); sistem TOP KAYBI dedi"
    if o.kategori.startswith("zaman kaymasi"):
        return f"ayni tip etiket zamani kaymis: {o.kayma_ile}"
    return o.kategori


def main():
    d = pd.read_csv(f"{CIKTI}/hata_kategorileri.csv")
    tk = d[((d.tur == "FN") & (d.etiket_tip == "TOP KAYBI")) | ((d.tur == "FP") & (d.sistem_tip == "TOP KAYBI"))].copy()
    tk["sistem_ne_yapti"] = [sistem_ne(o) for o in tk.itertuples()]
    tk["gorsel_not"] = [GORSEL_NOT.get((o.tur, o.zaman), "") for o in tk.itertuples()]
    kol = ["tur", "aralik", "zaman", "kategori", "sistem_ne_yapti", "kimden", "kime", "kural_aciklama", "sahipler",
           "adaylar", "karsi_nd_eski", "karsi_nd_olay", "alici_kare", "alici_top_tespit", "kimden_ham_AB", "kime_ham_AB",
           "gorsel_not"]
    tk[kol].to_csv(f"{CIKTI}/top_kaybi.csv", index=False)

    # Karsilastirma tabani: dogru eslesen (TP) olaylarda karsi takim yakinligi
    B = eslesme("BIRLESIK")
    K = {a: hazirla(a) for a in ("T1", "T2")}
    tp_kn = []
    for i, j in B["m"]:
        e = B["ev"].loc[j]
        a = "T1" if e.sec < 4000 else "T2"
        r = K[a]
        ea = r["ea"]
        row = ea[(ea.frame == int(e.frame)) & (ea.kimden == int(e.kimden)) & (ea.kime == int(e.kime)) & (ea.karar == "kabul")]
        eski = int(e.frame - round(float(row.bosluk_sn.iloc[0]) * FPS))
        tp_kn.append(min(karsi_takim_nd(r, eski, int(e.kimden)), karsi_takim_nd(r, int(e.frame), int(e.kime))))
    tp_kn = np.array(tp_kn)
    fp = tk[tk.tur == "FP"]
    fp_kn = np.minimum(fp.karsi_nd_eski.to_numpy(), fp.karsi_nd_olay.to_numpy())
    # aday dokumu: TOP KAYBI adaylari ve kararlari
    adaylar = {}
    for a in ("T1", "T2"):
        ea = kosu("v3", a)["ea"]
        x = ea[ea.tip == "TOP KAYBI"]
        adaylar[a] = x.groupby(["karar", x.neden.fillna("")]).size().to_dict()
    # reddedilen (kisa_kayip) TK adaylarinin +-1 sn'sinde hangi tip etiket var?
    gt = B["gt"]
    yakin = {"TOP KAYBI": 0, "PAS": 0, "yok": 0}
    for a in ("T1", "T2"):
        ea = kosu("v3", a)["ea"]
        for x in ea[(ea.tip == "TOP KAYBI") & (ea.neden == "kisa_kayip")].itertuples():
            dd = (gt.sec - x.sec).abs()
            yakin[gt.tip[dd.idxmin()] if dd.min() <= 1.0 else "yok"] += 1
    oz = dict(
        kisa_kayip_red_adaylarinin_1sn_icindeki_etiket=yakin,
        etiket_TK=int((tk.tur == "FN").sum()), fp_TK=int((tk.tur == "FP").sum()),
        fn_kategori=tk[tk.tur == "FN"].kategori.value_counts().to_dict(),
        fp_kategori=tk[tk.tur == "FP"].kategori.value_counts().to_dict(),
        karsi_takim_yakin_esik=BELIRSIZ_ND,
        tk_fp_karsi_yakin=int((fp_kn < BELIRSIZ_ND).sum()),
        tp_olay_sayisi=len(tp_kn), tp_karsi_yakin=int((tp_kn < BELIRSIZ_ND).sum()),
        tk_aday_kararlari={a: {f"{k[0]}:{k[1]}": int(v) for k, v in dd.items()} for a, dd in adaylar.items()},
    )
    json.dump(oz, open(f"{CIKTI}/top_kaybi_ozet.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps(oz, indent=1, ensure_ascii=False))
    pd.set_option("display.width", 250, "display.max_colwidth", 90)
    print(tk[["tur", "zaman", "kategori", "sistem_ne_yapti"]].to_string())


if __name__ == "__main__":
    main()
