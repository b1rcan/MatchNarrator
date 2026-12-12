"""
hizala.py - Anlatim zaman cizelgesinde cumle baslangicini OLAY KELIMESINE gore hizalar (OLCUM_17 / 7b-7c).

Kullanim:
  .venv\\Scripts\\python.exe hizala.py --girdi anlatim_zaman_cizelgesi_piper.json --cikti anlatim_hizali_piper.json --hizalama anahtar --pay 0.3

Girdi : tts_uret.py ciktisi (her ogede t_sn, metin, tur, kaynak_olay_ids, olay_t_sn, sure_sn; varsa konusma_metni, wav).
Cikti : ayni liste; t_sn guncellenir. Ek alanlar:
  t_sn_orijinal, anahtar_kelime, anahtar_ofset_sn, hizalama_yontemi, hizalama_referansi, olay_ref_t_sn, itildi_sn
Modlar:
  baslangic : t_sn DEGISMEZ (yalniz alanlar eklenir; olcum icin)
  anahtar   : t_sn = olay_ref_t - anahtar_ofset + pay
              olay_ref_t: tekil olayda o olayin zaman_sn'i ('olay'); birlesik pasta (tur=='olay_grup') ILK olayin zaman_sn'i ('ilk_olay');
              pencere ozetinde degisiklik yok ('yok').
  Sonra >= --min-ara (4 sn) kurali: sira korunur; bir cumle oncekine < min_ara kalirsa ILERI itilir; t_sn >= --bas (verilirse) ve >= 0.
Anahtar ofset (kelimenin ses icindeki zamani):
  Piper 1.8 + tr_TR-dfki-medium kelime/fonem zaman bilgisi VERMIYOR (synthesize_wav(include_alignments=True) bos liste,
  AudioChunk.phoneme_id_samples None; OLCUM_17). Bu yuzden 'karakter_orani' kullanilir:
    konusma araligi [bas_sessizlik, sure - son_sessizlik] (wav okunabiliyorsa olculur, yoksa tum sure),
    ofset = bas_sessizlik + konusma_suresi * (anahtar kelimenin ilk karakter indeksi / metin uzunlugu).
  Metin olarak varsa konusma_metni (telaffuz sozlugu uygulanmis), yoksa metin kullanilir.
"""
import argparse
import json
import os
import re
import struct

HERE = os.path.dirname(os.path.abspath(__file__))

# Olayi anlatan kelimeler (sablon cumlelerinden; en ERKEN gecen eslesme secilir). Cok kelimeli olanlar once.
ANAHTAR = ["top kaybı", "kaybetmiş", "kaybetti", "kaptı", "kazanmış", "kazandı", "aldı", "aktarmış", "aktardı",
           "geçmiş", "geçti", "gitmiş", "ulaştırmış", "pasla", "paslar", "pası", "pas", "dolaştırıyor", "sürdürüyor", "taşımış", "taşıyor"]


def tr_kucuk(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def anahtar_bul(metin):
    """(kelime, baslangic_karakteri) ya da (None, None). Kelime siniri: harf olmayan karakter ya da metin ucu."""
    m = tr_kucuk(metin)
    en = None
    for k in ANAHTAR:
        for r in re.finditer(r"(?<![\wçğıöşü])" + re.escape(k) + r"(?![\wçğıöşü])", m):
            if en is None or r.start() < en[1]:
                en = (k, r.start())
            break
    return en if en else (None, None)


def wav_ornekleri(yol):
    """Basit RIFF okuyucu (PCM16 ve float32). (ornekler[list of float], sr) ya da None."""
    try:
        with open(yol, "rb") as f:
            veri = f.read()
        if veri[:4] != b"RIFF" or veri[8:12] != b"WAVE":
            return None
        i, fmt, sr, kanal, bit, data = 12, None, None, None, None, None
        while i + 8 <= len(veri):
            cid, boy = veri[i:i + 4], struct.unpack("<I", veri[i + 4:i + 8])[0]
            govde = veri[i + 8:i + 8 + boy]
            if cid == b"fmt ":
                fmt, kanal, sr = struct.unpack("<HHI", govde[:8])
                bit = struct.unpack("<H", govde[14:16])[0]
                if fmt == 0xFFFE:                                   # WAVE_FORMAT_EXTENSIBLE: alt bicim GUID'in ilk 2 baytinda
                    fmt = struct.unpack("<H", govde[24:26])[0]
            elif cid == b"data":
                data = govde
            i += 8 + boy + (boy & 1)
        if data is None:
            return None
        if fmt == 1 and bit == 16:
            n = len(data) // 2
            x = [v / 32768.0 for v in struct.unpack(f"<{n}h", data[:n * 2])]
        elif fmt == 3 and bit == 32:
            n = len(data) // 4
            x = list(struct.unpack(f"<{n}f", data[:n * 4]))
        else:
            return None
        if kanal and kanal > 1:
            x = x[::kanal]
        return x, sr
    except OSError:
        return None


def sessizlik(yol, esik=0.01, pencere_sn=0.01):
    """(bas_sessizlik_sn, son_sessizlik_sn, toplam_sn) ya da None. Esik: |genlik| tepe degeri 10 ms pencerede (-40 dBFS)."""
    w = wav_ornekleri(yol)
    if not w:
        return None
    x, sr = w
    p = max(int(sr * pencere_sn), 1)
    tepe = [max(abs(v) for v in x[j:j + p]) for j in range(0, len(x), p)]
    ses = [k for k, t in enumerate(tepe) if t >= esik]
    if not ses:
        return None
    return round(ses[0] * p / sr, 3), round(max(len(x) - (ses[-1] + 1) * p, 0) / sr, 3), round(len(x) / sr, 3)


def wav_yolu(x, girdi_dizini):
    w = x.get("wav")
    if not w:
        return None
    for aday in (w, os.path.join(girdi_dizini, w), os.path.join(HERE, w)):
        if os.path.isfile(aday):
            return aday
    return None


def hizala(cizelge, hizalama="baslangic", pay=0.0, min_ara=4.0, bas=None, girdi_dizini=HERE, olaylar=None):
    if olaylar is None:
        olaylar = {r["id"]: r for r in json.load(open(os.path.join(HERE, "olaylar_zengin.json"), encoding="utf-8"))}
    out = []
    for x in cizelge:
        y = dict(x)
        y["t_sn_orijinal"] = x["t_sn"]
        metin = x.get("konusma_metni") or x["metin"]
        kelime, kar = anahtar_bul(metin)
        sure = x.get("sure_sn")
        ses = None
        wy = wav_yolu(x, girdi_dizini)
        if wy:
            ses = sessizlik(wy)
        if kelime is not None and sure:
            b, s = (ses[0], ses[1]) if ses else (0.0, 0.0)
            konusma = max(sure - b - s, 0.0)
            ofset = b + konusma * kar / max(len(metin), 1)
        else:
            ofset = None
        y.update(anahtar_kelime=kelime, anahtar_ofset_sn=None if ofset is None else round(ofset, 3), hizalama_yontemi="karakter_orani",
                 bas_sessizlik_sn=ses[0] if ses else None, son_sessizlik_sn=ses[1] if ses else None)
        ids = [i for i in (x.get("kaynak_olay_ids") or []) if i in olaylar]
        if x.get("tur") == "olay_grup" and ids:
            ref, refad = min(olaylar[i]["zaman_sn"] for i in ids), "ilk_olay"
        elif x.get("tur") == "olay" and ids:
            ref, refad = olaylar[ids[0]]["zaman_sn"], "olay"
        else:
            ref, refad = None, "yok"
        y["hizalama_referansi"], y["olay_ref_t_sn"] = refad, ref
        if hizalama == "anahtar" and ref is not None and ofset is not None:
            y["t_sn"] = round(ref - ofset + pay, 3)
        out.append(y)
    # >= min_ara kurali (sira korunur, gerekirse ileri itilir)
    itilen, onceki = 0, None
    for y in out:
        t = y["t_sn"]
        alt = max(bas if bas is not None else 0.0, 0.0)
        if onceki is not None:
            alt = max(alt, onceki + min_ara)
        if t < alt - 1e-9:
            y["itildi_sn"] = round(alt - t, 3)
            y["t_sn"] = round(alt, 3)
            itilen += 1
        else:
            y["itildi_sn"] = 0.0
        onceki = y["t_sn"]
    return out, itilen


def main():
    ap = argparse.ArgumentParser(description="Cumle baslangicini olay kelimesine gore hizala")
    ap.add_argument("--girdi", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--hizalama", choices=["baslangic", "anahtar"], default="baslangic")
    ap.add_argument("--pay", type=float, default=0.0, help="anahtar kelimenin olaydan kac sn sonra duyulacagi")
    ap.add_argument("--min-ara", type=float, default=4.0)
    ap.add_argument("--bas", type=float, default=None, help="t_sn bunun altina inmez (klip baslangici)")
    a = ap.parse_args()
    cz = json.load(open(a.girdi, encoding="utf-8"))
    out, itilen = hizala(cz, a.hizalama, a.pay, a.min_ara, a.bas, os.path.dirname(os.path.abspath(a.girdi)))
    json.dump(out, open(a.cikti, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    anahtarsiz = [y["id"] for y in out if y.get("anahtar_kelime") is None and y.get("tur") != "pencere"]
    print(json.dumps(dict(hizalama=a.hizalama, pay=a.pay, cumle=len(out), itilen=itilen,
                          degisen=sum(abs(y["t_sn"] - y["t_sn_orijinal"]) > 1e-6 for y in out),
                          anahtarsiz_olay_cumlesi=anahtarsiz, cikti=os.path.relpath(os.path.abspath(a.cikti), HERE)), ensure_ascii=False))


if __name__ == "__main__":
    main()
