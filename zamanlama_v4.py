"""
zamanlama_v4.py - OLCUM_19 / madde 1-2: birlesik pas zamanlamasi (ilk vs son olay) ve olay-once gecikme taramasi.

Yontem: v3 olay-once sablonlar (spiker_sablon_v3), takvim spiker_ortak_v3 (grup_zaman ilk|son, gecikme), sablon modu,
telaffuz sozlugu (konusma_metni), Piper tr_TR-dfki-medium noise_w_scale=0 (zamanlama_olc.sentez).
hata = anahtar kelimenin ses zamani - etiket zamani. Anahtar kelime zamani KARAKTER ORANIYLA kestirilir (Piper kelime/fonem
zaman bilgisi vermiyor): t_sn + bas_sessizligi + konusma_suresi * (kelime_karakteri / toplam_karakter)  [hizala.py, 'baslangic' modu: t_sn degismez].
Esleme (zamanlama_olc.hata_olc): anlatilan her olay (birlesik pasta HER PAS AYRI) -> ayni tip etiket, |olay - etiket| <= 1 sn, bire bir.
Ayrintili istatistik: tekil olay | birlesik pasin ILK olayi | birlesik pasin SONRAKI olaylari | toplam.
Setler: gelistirme 60-180 (gercek_olaylar.csv), dogrulama 360-530 (gercek_olaylar_val.csv) -- etiketler SADECE OKUNUR.
Test seti (ana segmentte 180-360) KULLANILMAZ. Secim YALNIZ gelistirmede yapilir; dogrulama sabit secimle olculur.
Cikti: zamanlama_v4_sonuc.json ; ara dosyalar zamanlama/v4_*.
"""
import json
import os
import statistics as st

import hizala as hz
import spiker_ortak_v3 as so3
import spiker_sablon_v3 as sv3
import telaffuz
import zamanlama_olc as zo

HERE = os.path.dirname(os.path.abspath(__file__))
Z = os.path.join(HERE, "zamanlama")
SETLER = {"gelistirme": ("ana_60_360", 60.0, 180.0, "gercek_olaylar.csv"), "dogrulama": ("veri_360_540", 360.0, 530.0, "gercek_olaylar_val.csv")}
GECIKMELER = [0.2, 0.4, 0.6, 0.8]
GRUP = ["son", "ilk"]


def ist(h):
    if not h:
        return dict(n=0)
    return dict(n=len(h), medyan=round(st.median(h), 3), ort=round(st.mean(h), 3), std=round(st.pstdev(h), 3) if len(h) > 1 else 0.0,
                abs_le_05=round(sum(abs(v) <= 0.5 for v in h) / len(h), 3), abs_le_10=round(sum(abs(v) <= 1.0 for v in h) / len(h), 3),
                medyan_abs=round(st.median(abs(v) for v in h), 3), min=round(min(h), 3), maks=round(max(h), 3))


def cizelge(kaynak, bas, bit, gecikme, grup, sozluk):
    items, ev, _ = so3.takvim_v3([(kaynak, bas, bit)], gecikme, grup)
    sayac = {"olay": 0, "olay_grup": 0, "pencere": 0}
    rec = {r["id"]: r for r in so3.so.REC}
    cz, itilen = [], 0
    for it in items:
        k = sayac[it["tur"]]
        sayac[it["tur"]] += 1
        m = sv3.cumle(it, k)
        ids = it["kaynak_olay_ids"]
        olay_ici = it["tur"] in ("olay", "olay_grup")
        zs = [rec[i]["zaman_sn"] for i in ids] if olay_ici else []
        if olay_ici:
            ref = min(zs) if it["zaman_referansi"] == "ilk_olay" else max(zs)
            if it["zaman_sn"] > ref + gecikme + 0.011:
                itilen += 1
        cz.append(dict(t_sn=it["zaman_sn"], metin=m, konusma_metni=telaffuz.uygula(m, sozluk), id=it["id"], tur=it["tur"],
                       kaynak_olay_ids=ids, olay_t_sn=max(zs) if zs else None, olay_ilk_t_sn=min(zs) if zs else None,
                       zaman_referansi=it["zaman_referansi"]))
    return cz, itilen, so3.kapsama(items, ev)


def olc(cz, lab, olaylar, bas):
    h, _ = hz.hizala(cz, "baslangic", 0.0, bas=bas, olaylar=olaylar, girdi_dizini=HERE)
    o, es = zo.hata_olc(h, lab, olaylar)
    ilk_id = {x["id"]: min(x["kaynak_olay_ids"], key=lambda i: olaylar[i]["zaman_sn"]) for x in h if x["tur"] == "olay_grup"}
    gr = {"tekil": [], "grup_ilk": [], "grup_sonraki": []}
    for e in es:
        if e["tur"] == "olay":
            gr["tekil"].append(e["hata_sn"])
        elif ilk_id.get(e["cumle"]) == e["olay"]:
            gr["grup_ilk"].append(e["hata_sn"])
        else:
            gr["grup_sonraki"].append(e["hata_sn"])
    out = {k: ist(v) for k, v in gr.items()}
    out["toplam"] = ist([e["hata_sn"] for e in es])
    out["toplam"]["anlatilan_olay"] = o.get("anlatilan_olay")
    return out, es


def main():
    os.makedirs(Z, exist_ok=True)
    olaylar = {r["id"]: r for r in json.load(open(os.path.join(HERE, "olaylar_zengin.json"), encoding="utf-8"))}
    sozluk = telaffuz.sozluk_yukle(os.path.join(HERE, "telaffuz_sozlugu.json"))
    sonuc = {"not": "Sesler DINLENMEDI. Test seti kullanilmadi. Kelime zamani KARAKTER ORANIYLA kestirildi (Piper hizalama vermiyor). "
                    "'ilk' grup zamanlamasi tam canli uyumlu DEGIL: kova [s, s+4) kapanmadan 'N pas' bilinemez.",
             "secim_olcutu": "yalniz gelistirme: max |hata|<=0.5 orani; esitlikte min medyan|hata|; sonra buyuk gecikme (canli islem payi)",
             "izgara": {}, "ayrinti": {}}
    lab = {ad: [l for l in zo.etiketler(os.path.join(HERE, ety)) if b <= l["t"] <= e + zo.ESLEME_TOL]
           for ad, (_, b, e, ety) in SETLER.items()}
    for ad, (kaynak, bas, bit, _) in SETLER.items():
        for grup in GRUP:
            for g in GECIKMELER:
                tag = f"v4_{ad}_{grup}_g{g}"
                cz, itilen, kap = cizelge(kaynak, bas, bit, g, grup, sozluk)
                yol = os.path.join(Z, f"{tag}.json")
                json.dump(cz, open(yol, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                cache = os.path.join(Z, f"anlatim_{tag}_piper.json")
                if os.path.isfile(cache):
                    os.remove(cache)
                czs = zo.sentez(yol, tag)
                r, es = olc(czs, lab[ad], olaylar, bas)
                r["itilen_cumle"] = itilen
                r["cumle"] = len(cz)
                r["etiket"] = len(lab[ad])
                r["kapsama"] = round(kap["kapsama"], 3)
                sonuc["izgara"][f"{ad}|{grup}|{g}"] = r
                sonuc["ayrinti"][f"{ad}|{grup}|{g}"] = es
                t = r["toplam"]
                print(f"{ad:10s} {grup:3s} g={g}: n={t.get('n')} med={t.get('medyan')} ort={t.get('ort')} std={t.get('std')} "
                      f"<=.5={t.get('abs_le_05')} <=1={t.get('abs_le_10')} itilen={itilen} | tekil {r['tekil'].get('medyan')} (n{r['tekil'].get('n')}) "
                      f"grup_ilk {r['grup_ilk'].get('medyan')} (n{r['grup_ilk'].get('n')}) grup_sonraki {r['grup_sonraki'].get('medyan')} (n{r['grup_sonraki'].get('n')})",
                      flush=True)
    gel = [(k.split("|")[1], float(k.split("|")[2]), v["toplam"]) for k, v in sonuc["izgara"].items() if k.startswith("gelistirme|")]
    sec = max(gel, key=lambda x: (x[2].get("abs_le_05") or 0, -(x[2].get("medyan_abs") or 9), x[1]))
    sonuc["secilen"] = dict(grup_zaman=sec[0], gecikme=sec[1], gelistirme=sec[2],
                            dogrulama=sonuc["izgara"][f"dogrulama|{sec[0]}|{sec[1]}"]["toplam"])
    json.dump(sonuc, open(os.path.join(HERE, "zamanlama_v4_sonuc.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("SECILEN:", json.dumps(sonuc["secilen"], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
