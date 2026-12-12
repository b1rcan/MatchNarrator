"""
zamanlama_v3.py - OLCUM_18 / madde 4: olay-once (v3) sablonlarin zamanlama hatasi ve genisletilmis dogrulama seti.

Yontemler (hepsi sablon modu, gecikme 0.8, Piper noise_w_scale=0):
  eski_hizalamasiz : spiker_sablon v2, hizalama yok (cumle olay + 0.8 sn'de baslar)
  hizali           : spiker_sablon v2, anahtar kelime hizalamasi, pay 0.1 (OLCUM_17'de gelistirmede secildi; burada YENIDEN SECILMEZ)
  olayonce         : spiker_sablon v3 (olay kelimesi cumle basinda), hizalama yok
Setler: gelistirme 60-180 sn (gercek_olaylar.csv), dogrulama 360-530 sn (gercek_olaylar_val.csv). Etiketler SADECE OKUNUR.
Test seti (ana segmentte 180-360) KULLANILMAZ.
hata = anahtar kelimenin ses zamani - etiket zamani; anahtar kelimenin ses zamani KARAKTER ORANIYLA KESTIRILIR
(Piper tr_TR-dfki-medium kelime/fonem zaman bilgisi vermiyor): t_sn + bas_sessizligi + konusma_suresi * (kelime_karakteri / toplam_karakter).
Esleme: anlatilan her olay (birlesik pasta her pas ayri) -> ayni tip etiket, |olay - etiket| <= 1 sn, bire bir.
Cikti: zamanlama_v3_sonuc.json ; ara dosyalar zamanlama/v3_*.
"""
import json
import os
import subprocess
import sys

import hizala as hz
import zamanlama_olc as zo

HERE = os.path.dirname(os.path.abspath(__file__))
Z = os.path.join(HERE, "zamanlama")
PY = sys.executable
SETLER = {"gelistirme": (60.0, 180.0, "gercek_olaylar.csv"), "dogrulama": (360.0, 530.0, "gercek_olaylar_val.csv")}
PAY_HIZALI = 0.1


def takvim(surum, ad, bas, bit):
    """spiker_akis ile sablon takvimi; demolarla ayni seslendirme icin telaffuz sozlugu uygulanir (konusma_metni)."""
    import telaffuz
    yol = os.path.join(Z, f"v3olc_{surum}_{ad}.json")
    subprocess.run([PY, os.path.join(HERE, "spiker_akis.py"), "--bas", str(bas), "--bit", str(bit), "--sablon", surum, "--cikti", yol],
                   check=True, stdout=subprocess.DEVNULL)
    cz = json.load(open(yol, encoding="utf-8"))
    sozluk = telaffuz.sozluk_yukle(os.path.join(HERE, "telaffuz_sozlugu.json"))
    for x in cz:
        x["konusma_metni"] = telaffuz.uygula(x["metin"], sozluk)
    json.dump(cz, open(yol, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return yol


def main():
    olaylar = {r["id"]: r for r in json.load(open(os.path.join(HERE, "olaylar_zengin.json"), encoding="utf-8"))}
    sonuc = {"not": "Sesler DINLENMEDI. Test seti kullanilmadi. Kelime zamani KARAKTER ORANIYLA kestirildi (Piper hizalama vermiyor).",
             "pay_hizali": PAY_HIZALI, "setler": {k: dict(bas=v[0], bit=v[1], etiket=v[2]) for k, v in SETLER.items()}, "tablo": {}, "ayrinti": {}}
    for ad, (bas, bit, ety) in SETLER.items():
        lab = [l for l in zo.etiketler(os.path.join(HERE, ety)) if bas <= l["t"] <= bit + zo.ESLEME_TOL]
        for surum in ("v2", "v3"):
            cz = zo.sentez(takvim(surum, ad, bas, bit), f"v3olc_{surum}_{ad}")
            kosullar = [("eski_hizalamasiz", "baslangic", 0.0)] if surum == "v2" else [("olayonce", "baslangic", 0.0)]
            if surum == "v2":
                kosullar.append(("hizali", "anahtar", PAY_HIZALI))
            for yontem, mod, pay in kosullar:
                h, itilen = hz.hizala(cz, mod, pay, bas=bas, olaylar=olaylar, girdi_dizini=HERE)
                o, es = zo.hata_olc(h, lab, olaylar)
                anahtar_yok = sum(1 for x in h if x.get("tur") in ("olay", "olay_grup") and x.get("anahtar_ofset_sn") is None)
                ofs = [x["anahtar_ofset_sn"] for x in h if x.get("tur") in ("olay", "olay_grup") and x.get("anahtar_ofset_sn") is not None]
                sonuc["tablo"][f"{yontem}|{ad}"] = dict(o, etiket=len(lab), cumle=len(h), itilen=itilen, anahtar_bulunamayan_cumle=anahtar_yok,
                                                        anahtar_ofset_ort_sn=round(sum(ofs) / len(ofs), 3) if ofs else None)
                sonuc["ayrinti"][f"{yontem}|{ad}"] = es
                print(f"{yontem:18s} {ad:11s} n={o.get('n')} medyan={o.get('medyan')} ort={o.get('ort')} std={o.get('std')} "
                      f"<=0.5={o.get('abs_le_05')} <=1={o.get('abs_le_10')} eslesen={o.get('eslesen')}/{len(lab)} etiket, ofset_ort={sonuc['tablo'][f'{yontem}|{ad}']['anahtar_ofset_ort_sn']}",
                      flush=True)
    json.dump(sonuc, open(os.path.join(HERE, "zamanlama_v3_sonuc.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
