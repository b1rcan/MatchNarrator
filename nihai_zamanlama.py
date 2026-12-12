"""
nihai_zamanlama.py - OLCUM_20 / madde 5: nihai taze segmentte (540-720) anlatim zamanlama hatasi. Etiketler SADECE OKUNUR.
Girdi: olay-once demo cizelgesi anlatim_zaman_cizelgesi_piper_olayonce_9_00.json (v3, gecikme 0.2, grup son; wav + sure_sn + konusma_metni),
       olaylar_zengin_540_720_kod_genel.json (olay zamanlari), gercek_olaylar_final.csv.
Yontem zamanlama_olc.py / zamanlama_v3.py ile ayni: hata = anahtar kelimenin ses zamani - etiket zamani;
anahtar kelime zamani KARAKTER ORANIYLA kestirilir (Piper kelime zamani vermiyor); esleme ayni tip, |olay - etiket| <= 1 sn, bire bir.
Cikti: nihai_test/anlatim_zamanlama.json
"""
import json
import os
import statistics as st

import hizala as hz
import zamanlama_olc as zo

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    cz = json.load(open(os.path.join(HERE, "anlatim_zaman_cizelgesi_piper_olayonce_9_00.json"), encoding="utf-8"))
    olaylar = {r["id"]: r for r in json.load(open(os.path.join(HERE, "olaylar_zengin_540_720_kod_genel.json"), encoding="utf-8"))}
    lab = [l for l in zo.etiketler(os.path.join(HERE, "gercek_olaylar_final.csv")) if 540 <= l["t"] <= 720 + zo.ESLEME_TOL]
    h, _ = hz.hizala(cz, "baslangic", 0.0, bas=540.0, olaylar=olaylar, girdi_dizini=HERE)
    o, es = zo.hata_olc(h, lab, olaylar)
    tur = {}
    for t in ("olay", "olay_grup"):
        v = [e["hata_sn"] for e in es if e["tur"] == t]
        tur[t] = dict(n=len(v), medyan=round(st.median(v), 3) if v else None,
                      le_05=round(sum(abs(x) <= 0.5 for x in v) / len(v), 3) if v else None, le_10=round(sum(abs(x) <= 1 for x in v) / len(v), 3) if v else None)
    out = dict(cizelge="anlatim_zaman_cizelgesi_piper_olayonce_9_00.json", sablon="v3", gecikme=0.2, grup_zaman="son", etiket=len(lab),
               cumle=len(h), not_="Kelime zamani karakter oraniyla kestirildi; sesler dinlenmedi.", ozet=o, tur_bazinda=tur, eslesmeler=es)
    os.makedirs(os.path.join(HERE, "nihai_test"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "nihai_test", "anlatim_zamanlama.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(dict(ozet=o, tur_bazinda=tur, etiket=len(lab), cumle=len(h)), ensure_ascii=False))


if __name__ == "__main__":
    main()
