"""
nihai_tablo.py - OLCUM_20 / madde 3 ve 6: birlesik F1 tablosu ve olcum_ozet.json'a nihai test satirlari.
Girdi: olcum_ozet.json (gelistirme / test / dogrulama genel satirlari, OLCUM_09/11), nihai_test/A_kati.json, nihai_test/B_oyun_ici.json
       (degerlendir.py --json ciktilari). Sayilar elle YAZILMAZ; JSON'lardan okunur.
Birlesik satirlar: TP/FP/FN toplanir (mikro), F1 = 2TP/(2TP+FP+FN); %95 GA degerlendir.bootstrap_f1 (1000x, seed 0, ayni yontem).
Cikti: nihai_test/birlesik_tablo.json ; olcum_ozet.json'a "Nihai taze test" satirlari eklenir (yoksa; varsa guncellenir).
"""
import json
import os

import degerlendir as d

HERE = os.path.dirname(os.path.abspath(__file__))


def satir(ad, etiket, tp, fp, fn, kaynak, ga=None):
    p, r, f1 = d.prf(tp, fp, fn)
    alt, ust = ga if ga else d.bootstrap_f1(tp, fp, fn, 1000)
    return dict(set=ad, etiket=etiket, TP=tp, FP=fp, FN=fn, precision=round(p, 3), recall=round(r, 3), F1=round(f1, 3),
                ga_alt=round(alt, 3), ga_ust=round(ust, 3), kaynak=kaynak)


def main():
    oz_yol = os.path.join(HERE, "olcum_ozet.json")
    oz = json.load(open(oz_yol, encoding="utf-8"))
    gen = {r["set"]: r for r in oz["kayitlar"] if r.get("kapsam") == "genel" and r["set"].split(" ")[0] in ("Gelistirme", "Test", "Dogrulama")
           and "taban" in (r.get("surum_ayar") or "")}
    A = json.load(open(os.path.join(HERE, "nihai_test", "A_kati.json"), encoding="utf-8"))
    B = json.load(open(os.path.join(HERE, "nihai_test", "B_oyun_ici.json"), encoding="utf-8"))
    g = lambda j, k="GENEL": next(r for r in j["tablo"] if r["grup"] == k)  # noqa: E731
    rows = []
    for ad in ("Gelistirme (60-180 sn)", "Test (180-300 sn)", "Dogrulama (360-540 sn)"):
        r = gen[ad]
        # tek setlerde rapordaki GA korunur; ayni yontemle yeniden hesap da yazilir (tutarlilik kontrolu)
        s = satir(ad, r["etiket"], r["TP"], r["FP"], r["FN"], r["kaynak"])
        s["ga_rapor"] = [r.get("ga_alt"), r.get("ga_ust")]
        rows.append(s)
    for ad, j, k in (("Nihai taze 540-720 (A, kati/birincil)", A, "OLCUM_20 A: nihai_test/A_kati.json"),
                     ("Nihai taze 540-720 (B, oyun ici/yardimci)", B, "OLCUM_20 B: nihai_test/B_oyun_ici.json (543.24-617.28 tahminleri haric)")):
        r = g(j)
        rows.append(satir(ad, j["etiket"], r["TP"], r["FP"], r["FN"], k, (r["F1_CI95_alt"], r["F1_CI95_ust"])))

    def topla(ad, adlar, kaynak):
        sec = [x for x in rows if x["set"] in adlar]
        return satir(ad, sum(x["etiket"] for x in sec), sum(x["TP"] for x in sec), sum(x["FP"] for x in sec), sum(x["FN"] for x in sec), kaynak)

    rows.append(topla("Yalniz bagimsiz setler (test + nihai taze A)", ("Test (180-300 sn)", "Nihai taze 540-720 (A, kati/birincil)"),
                      "mikro toplam; GA bootstrap 1000x seed 0"))
    rows.append(topla("Hepsi (gelistirme + test + dogrulama + nihai taze A)",
                      ("Gelistirme (60-180 sn)", "Test (180-300 sn)", "Dogrulama (360-540 sn)", "Nihai taze 540-720 (A, kati/birincil)"),
                      "mikro toplam; GA bootstrap 1000x seed 0"))
    json.dump(rows, open(os.path.join(HERE, "nihai_test", "birlesik_tablo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # olcum_ozet.json: nihai test satirlari (genel + PAS + TOP KAYBI, A ve B) ve birlesik satirlar
    yeni = []
    for etk, j, ayar in (("A", A, "v2.1 taban (degisiklik yok); KATI/BIRINCIL, hicbir aralik haric degil"),
                         ("B", B, "v2.1 taban; OYUN ICI/YARDIMCI, 543.24-617.28 sn tahminleri haric (sonuc gorulmeden belirlendi)")):
        for k, kap in (("GENEL", "genel"), ("PAS", "PAS"), ("TOP KAYBI", "TOP KAYBI")):
            r = g(j, k)
            yeni.append(dict(set=f"Nihai taze test 540-720 sn ({etk})", kapsam=kap, surum_ayar=ayar, etiket=j["etiket"] if k == "GENEL" else None,
                             tahmin=j["tahmin"] if k == "GENEL" else None, TP=r["TP"], FP=r["FP"], FN=r["FN"], precision=r["P"], recall=r["R"],
                             F1=r["F1"], ga_alt=r["F1_CI95_alt"], ga_ust=r["F1_CI95_ust"], kaynak=f"OLCUM_20 {etk} (degerlendir.py --json)"))
    for x in rows[-2:]:
        yeni.append(dict(set=x["set"], kapsam="genel", surum_ayar="v2.1 taban; mikro toplam", etiket=x["etiket"], tahmin=None, TP=x["TP"], FP=x["FP"],
                         FN=x["FN"], precision=x["precision"], recall=x["recall"], F1=x["F1"], ga_alt=x["ga_alt"], ga_ust=x["ga_ust"], kaynak="OLCUM_20 birlesik tablo"))
    adlar = {y["set"] + "|" + y["kapsam"] for y in yeni}
    oz["kayitlar"] = [r for r in oz["kayitlar"] if r["set"] + "|" + r.get("kapsam", "") not in adlar] + yeni
    if not any("OLCUM_20" in n for n in oz["notlar"]):
        oz["notlar"].append("OLCUM_20: nihai taze test (540-720 sn, gercek_olaylar_final.csv, dondurulmus) tek sefer degerlendirildi; birincil sonuc A (kati). "
                            "B yalniz yardimci (543.24-617.28 sn: gol/sevinc/santra hazirligi tahminleri haric, kural sonuc gorulmeden belirlendi).")
    json.dump(oz, open(oz_yol, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for x in rows:
        print(json.dumps(x, ensure_ascii=False))


if __name__ == "__main__":
    main()
