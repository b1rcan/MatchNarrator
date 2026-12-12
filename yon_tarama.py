"""yon_tarama.py - mevcut uc Piper demosunun cumlelerini YON/HUCUM yasagina (olgu_kontrol.yon_eslesmeleri, g_yon) gore tarar.
Ek bilgi: olay kelimesi ilk 3 kelimede mi (olgu_kontrol.olay_basta) - eski (v2) sablonlar icin beklenen sonuc cogunlukla HAYIR.
Cikti: yon_tarama_sonuc.json
"""
import json
import os

import olgu_kontrol as OK

HERE = os.path.dirname(os.path.abspath(__file__))
DEMOLAR = {
    "demo_piper_1_00_3_00_v2.mp4": "anlatim_zaman_cizelgesi_piper_v2.json",
    "demo_piper_korumali_1_00_3_00.mp4": "anlatim_zaman_cizelgesi_piper_korumali.json",
    "demo_piper_hizali_1_00_3_00.mp4": "anlatim_zaman_cizelgesi_piper_hizali.json",
}


def main():
    ihlaller, ozet = [], {}
    for demo, cz in DEMOLAR.items():
        c = json.load(open(os.path.join(HERE, cz), encoding="utf-8"))
        n_yon = n_bas = n_olay = 0
        for x in c:
            es = OK.yon_eslesmeleri(x["metin"])
            if es:
                n_yon += 1
                ihlaller.append(dict(demo=demo, cizelge=cz, id=x["id"], kaynak=x.get("kaynak"), metin=x["metin"], eslesen=es))
            if x.get("tur") in ("olay", "olay_grup"):
                n_olay += 1
                n_bas += OK.olay_basta(x["metin"], x["tur"])
        ozet[demo] = dict(cumle=len(c), yon_ihlali=n_yon, olay_cumlesi=n_olay, olay_kelimesi_ilk3=n_bas)
    sonuc = dict(kural="olgu_kontrol.YON_GENIS (g_yon); yalin 'kanat' bolge adi serbest, 'sol/sağ kanat' yasak", ozet=ozet, ihlaller=ihlaller)
    json.dump(sonuc, open(os.path.join(HERE, "yon_tarama_sonuc.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
