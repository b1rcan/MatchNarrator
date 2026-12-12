"""
puanla_test.py - Kilitli olay testinin puanlamasi (on kayit: TEST_KILIDI_PUANLAMA.md). Tek olcum kaynagi
degerlendir.py'dir; bu betik yalniz onun fonksiyonlarini on kayitli kapsamlarla cagirir.

    python puanla_test.py            # dort kosu bitip commit'lendikten sonra; kilitli_test/puanlama.json + .md yazar
    python puanla_test.py --sina     # sentetik veriyle oz-sinama (gercek etiket/kosu okumaz, dosya yazmaz)

Kural (degerlendir.run): +-1.0 sn, birebir, en yakin cift once, TIP AYNI. 'DEGISIM (takim belirsiz)' hicbir
etiketle eslesmez -> her zaman FP (GENEL grupta). Gruplar: GENEL, PAS, TOP KAYBI.
Kapsamlar: T1 [3600, 3780), T2 [4800, 4980), BIRLESIK (T1 + T2).
Analizler: A (birincil) = araliktaki butun tahminler; B (yardimci) = oyun disi kesitlerinin [bas, bit] icindeki
tahminler cikarilir (etiketler degismez).
Karsilastirma: v3 - v2.1 F1 farki, etiket duzeyinde ESLESTIRILMIS bootstrap (degerlendir.paired_bootstrap),
1000 ornek, sabit tohum 0; %95 yuzdelik araligi ve P(fark > 0).
BIRINCIL SONUC: BIRLESIK, A, GENEL F1 farki (v3 - v2.1). Yorum, degerlendir.paired_bootstrap'in raporladigi
(3 basamaga yuvarlanmis) aralik sinirlariyla yapilir (TEST_KILIDI_PUANLAMA.md §4).
On kosullar: nihai_test.kosullar() (K1-K5: kod/belge P'den beri ayni, agac temiz, etiketler donmus ve kosularla
ayni, puanlama daha once yapilmamis); dort kosu "bitti", durum.json ve olaylar.csv izli ve degismemis,
olaylar.csv SHA'si (LF normalize) durum.json'dakiyle ayni.
"""
import argparse
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pandas as pd                                                  # noqa: E402

import degerlendir as dg                                             # noqa: E402

TOL = 1.0
N_BOOT = 1000
TOHUM = 0
ARALIKLAR = {"T1": (3600.0, 3780.0), "T2": (4800.0, 4980.0)}
KAPSAMLAR = {"T1": ["T1"], "T2": ["T2"], "BIRLESIK": ["T1", "T2"]}
SISTEMLER = ("v21", "v3")
ANALIZLER = ("A", "B")


def kapsam_sinir(adlar):
    return min(ARALIKLAR[a][0] for a in adlar), max(ARALIKLAR[a][1] for a in adlar)


def tahmin_sec(ev, aralik_adlari, kesit, analiz):
    """Aralik(lar)daki tahminler; B'de oyun disi kesit [bas, bit] icindekiler cikar."""
    m = pd.Series(False, index=ev.index)
    for a in aralik_adlari:
        lo, hi = ARALIKLAR[a]
        m |= (ev["sec"] >= lo) & (ev["sec"] < hi)
    if analiz == "B":
        for bas, bit, _ in kesit:
            m &= ~((ev["sec"] >= bas) & (ev["sec"] <= bit))
    return ev[m]


def etiket_sec(gt, aralik_adlari):
    return gt[gt["aralik"].isin(aralik_adlari)]


def puanla(gt, olaylar, kesit, klasor):
    """gt: zaman,tip,aralik,sec; olaylar: {sistem: DataFrame (birlesik T1+T2 tahminleri)}; kesit: [(bas, bit, ar)].
    Gecici CSV'leri klasor'e yazip degerlendir.run'i cagirir. Sonuc sozlugu doner."""
    sonuc = {"kural": dict(tol=TOL, n_boot=N_BOOT, tohum=TOHUM, eslesme="birebir, en yakin cift once, tip ayni",
                           degisim="her zaman FP"), "kapsam": {}}
    for kapsam, adlar in KAPSAMLAR.items():
        lo, hi = kapsam_sinir(adlar)
        g = etiket_sec(gt, adlar)
        gyol = os.path.join(klasor, f"gt_{kapsam}.csv")
        g[["zaman", "tip", "aralik", "sec"]].to_csv(gyol, index=False)
        for analiz in ANALIZLER:
            res = {}
            for s in SISTEMLER:
                ev = tahmin_sec(olaylar[s], adlar, kesit, analiz)
                eyol = os.path.join(klasor, f"ev_{s}_{kapsam}_{analiz}.csv")
                ev.to_csv(eyol, index=False)
                # hi dahil: degerlendir kapali aralik kullanir; araliklarin bit aninda etiket/tahmin olamaz
                res[s] = dg.run(eyol, gyol, lo, hi, TOL, quiet=True, n_boot=N_BOOT)
            fark = dg.paired_bootstrap(res["v21"], res["v3"], N_BOOT, seed=TOHUM) if len(g) else None
            k = sonuc["kapsam"].setdefault(kapsam, {})
            k[analiz] = {
                "etiket": int(len(g)),
                "etiket_oyun_disi_icinde": int(sum(((g["sec"] >= b) & (g["sec"] <= e)).sum() for b, e, _ in kesit)),
                "sistem": {s: {
                    "tahmin": int(r["n_ev"]),
                    "degisim": int((r["ev"]["tip"] == "DEGISIM (TAKIM BELIRSIZ)").sum()),
                    "tablo": r["table"].to_dict("records"),
                    "zaman_farki": r.get("fark"),
                    "tip_karisikligi": r["karisiklik"],
                } for s, r in res.items()},
                "fark_v3_eksi_v21": None if fark is None else fark.to_dict("records"),
            }
    b = sonuc["kapsam"]["BIRLESIK"]["A"]
    genel = next(x for x in b["fark_v3_eksi_v21"] if x["grup"] == "GENEL") if b["fark_v3_eksi_v21"] else None
    sonuc["birincil"] = genel
    if genel:
        if genel["CI_alt"] > 0:
            sonuc["birincil_yorum"] = "v3 > v2.1 (%95 araligi tamamen 0'in ustunde)"
        elif genel["CI_ust"] < 0:
            sonuc["birincil_yorum"] = "v3 < v2.1 (%95 araligi tamamen 0'in altinda)"
        else:
            sonuc["birincil_yorum"] = "fark gosterilemedi (%95 araligi 0'i iceriyor)"
    return sonuc


def md_yaz(sonuc):
    s = ["# Kilitli olay testi: puanlama (puanla_test.py)", ""]
    g = sonuc.get("birincil")
    if g:
        s += [f"**Birincil sonuc (BIRLESIK, A, GENEL):** F1 v2.1 {g['F1_taban']} | v3 {g['F1_ayar']} | fark "
              f"{g['fark']:+.3f} (%95 {g['CI_alt']:+.3f} .. {g['CI_ust']:+.3f}, P(fark>0) {g['P_fark_pozitif']}) "
              f"-> {sonuc['birincil_yorum']}", ""]
    for kapsam, k in sonuc["kapsam"].items():
        for analiz, v in k.items():
            s += [f"## {kapsam} / {analiz}  (etiket {v['etiket']}, oyun disi icinde {v['etiket_oyun_disi_icinde']})", "",
                  "| Sistem | Grup | TP | FP | FN | P | R | F1 | F1 %95 |", "|---|---|---|---|---|---|---|---|---|"]
            for sis, d in v["sistem"].items():
                for r in d["tablo"]:
                    s.append(f"| {sis} | {r['grup']} | {r['TP']} | {r['FP']} | {r['FN']} | {r['P']} | {r['R']} | "
                             f"{r['F1']} | {r['F1_CI95_alt']}-{r['F1_CI95_ust']} |")
            s.append("")
            s += [f"- {sis}: tahmin {d['tahmin']}, DEGISIM {d['degisim']}, tip karisikligi {len(d['tip_karisikligi'])}"
                  for sis, d in v["sistem"].items()]
            if v["fark_v3_eksi_v21"]:
                s += ["", "| Grup | F1 v2.1 | F1 v3 | fark | %95 | P(fark>0) |", "|---|---|---|---|---|---|"]
                s += [f"| {r['grup']} | {r['F1_taban']} | {r['F1_ayar']} | {r['fark']:+.3f} | "
                      f"{r['CI_alt']:+.3f}..{r['CI_ust']:+.3f} | {r['P_fark_pozitif']} |" for r in v["fark_v3_eksi_v21"]]
            s.append("")
    return "\n".join(s)


def gercek():
    import nihai_test as nt
    h, bilgi = nt.kosullar()                         # K1-K5 (K5: puanlama.json yok ve gecmiste hic olmamis)
    if h:
        raise SystemExit("PUANLAMA YAPILAMAZ:\n  - " + "\n  - ".join(h))
    for s in SISTEMLER:
        for a in ARALIKLAR:
            d = nt.durum_oku(s, a)
            if not d or d.get("durum") != "bitti":
                raise SystemExit(f"HATA: {s} {a} kosusu 'bitti' degil ({(d or {}).get('durum', 'yok')}); "
                                 f"puanlama yapilamaz (python nihai_test.py --durum)")
    for s in SISTEMLER:
        for a in ARALIKLAR:
            d = nt.durum_oku(s, a)
            yol = os.path.join(nt.KLASOR, f"{s}_{a}", "olaylar.csv")
            for y in (yol, nt.durum_yolu(s, a)):
                if not nt.izli_ve_temiz(nt.goreli(y)):
                    raise SystemExit(f"HATA: {nt.goreli(y)} commit'li degil ya da degismis (once kosulari commit'le)")
            if nt.sha_lf(yol) != d.get("olaylar_sha256_lf"):
                raise SystemExit(f"HATA: {yol} kosudan sonra degismis")
    kayit = bilgi["etiket_sha256_lf"]
    olay, kesit = nt.etiketleri_yukle()
    gt = pd.DataFrame([dict(zaman=nt_fmt(sec), tip=t, aralik=a, sec=sec) for sec, t, a in olay])
    olaylar = {s: pd.concat([pd.read_csv(os.path.join(nt.KLASOR, f"{s}_{a}", "olaylar.csv")) for a in ARALIKLAR],
                            ignore_index=True) for s in SISTEMLER}
    klasor = os.path.join(nt.KLASOR, "puanlama_girdi")
    os.makedirs(klasor, exist_ok=True)
    sonuc = puanla(gt, olaylar, kesit, klasor)
    sonuc.update(etiket_sha256_lf=kayit, head=bilgi["head"], on_kayit_commit=bilgi["on_kayit_commit"],
                 etiket_commit=bilgi["etiket_commit"],
                 kosular={f"{s}_{a}": nt.durum_oku(s, a) for s in SISTEMLER for a in ARALIKLAR})
    json.dump(sonuc, open(nt.PUANLAMA, "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=str)
    md = md_yaz(sonuc)
    open(os.path.join(nt.KLASOR, "puanlama.md"), "w", encoding="utf-8").write(md + "\n")
    print(md)


def nt_fmt(sec):
    cs = int(round(float(sec) * 100))
    return f"{cs // 6000}:{(cs % 6000) / 100:05.2f}"


def sina():
    """Sentetik veri: bilinen TP/FP/FN, DEGISIM'in FP sayilmasi, B'nin kesit ici tahmini cikarmasi."""
    gt = pd.DataFrame([dict(zaman=nt_fmt(t), tip=p, aralik=a, sec=t) for t, p, a in [
        (3610.0, "PAS", "T1"), (3620.0, "PAS", "T1"), (3630.0, "TOP KAYBI", "T1"), (4810.0, "PAS", "T2")]])
    ev = lambda rows: pd.DataFrame([dict(frame=int(t * 25), sec=t, zaman="", tip=p, kimden=1, kime=2) for t, p in rows])  # noqa: E731
    olaylar = {"v21": ev([(3610.5, "PAS"), (3631.0, "PAS"), (3700.0, "PAS")]),                     # 1 TP, 2 FP
               "v3": ev([(3610.2, "PAS"), (3620.9, "PAS"), (3630.3, "TOP KAYBI"), (3650.0, "DEGISIM (takim belirsiz)"),
                         (4810.4, "PAS"), (4900.0, "PAS")])}                                        # 4 TP, 2 FP
    kesit = [(4890.0, 4910.0, "T2")]
    with tempfile.TemporaryDirectory() as d:
        s = puanla(gt, olaylar, kesit, d)
    t = {x["grup"]: x for x in s["kapsam"]["BIRLESIK"]["A"]["sistem"]["v3"]["tablo"]}
    assert (t["GENEL"]["TP"], t["GENEL"]["FP"], t["GENEL"]["FN"]) == (4, 2, 0), t["GENEL"]
    assert s["kapsam"]["BIRLESIK"]["A"]["sistem"]["v3"]["degisim"] == 1
    tb = {x["grup"]: x for x in s["kapsam"]["BIRLESIK"]["B"]["sistem"]["v3"]["tablo"]}
    assert (tb["GENEL"]["TP"], tb["GENEL"]["FP"]) == (4, 1), tb["GENEL"]                    # 4900 kesit icinde
    t2 = {x["grup"]: x for x in s["kapsam"]["BIRLESIK"]["A"]["sistem"]["v21"]["tablo"]}
    assert (t2["GENEL"]["TP"], t2["GENEL"]["FP"], t2["GENEL"]["FN"]) == (1, 2, 3), t2["GENEL"]  # 3631 PAS != TOP KAYBI
    assert s["kapsam"]["T2"]["A"]["etiket"] == 1 and s["kapsam"]["T1"]["A"]["sistem"]["v3"]["tahmin"] == 4
    assert s["birincil"]["fark"] > 0
    print("puanla_test oz-sinama OK:", s["birincil"], s["birincil_yorum"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Kilitli olay testi puanlamasi (TEST_KILIDI_PUANLAMA.md)")
    ap.add_argument("--sina", action="store_true", help="sentetik oz-sinama")
    a = ap.parse_args()
    sina() if a.sina else gercek()
