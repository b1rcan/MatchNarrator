"""spiker_sablon_v3.py - OLAY-ONCE sablonlar (OLCUM_18). Takvim v2 (spiker_ortak_v2.takvim_v2) ile ayni slotlar ve olgular.

Kural: tekil olay ve birlesik pas cumlesi olay kelimesiyle (Pas / Top kaybı / '<N> pas') BASLAR; olay kelimesi ilk 3 kelime icinde
(olgu_kontrol.olay_basta), temkinli ifade ('gibi görünüyor' / 'gibi duruyor' / 'gibi') cumle SONUNDA. Yon/hucum iddiasi yok
(olgu_kontrol.yon_eslesmeleri bos). Bolge/mesafe bilgisi v1/v2 sablonlarindaki gibi; yeni olgu eklenmez.
Varyantlar v1 (spiker_sablon.py: PAS 5, TK 5) ve v2 (spiker_sablon_v2.py: GRUP 4) ile bire bir karsilik gelir; ayni sayac (k) mantigi.
Pencere (10 sn ozet) cumleleri v1 ile ayni (olay kelimesi kurali uygulanmaz).
Eski spiker_sablon.py / spiker_sablon_v2.py / spiker_ortak*.py DEGISMEDI.
CLI: python spiker_sablon_v3.py --bas 60 --bit 180  -> spiker_sablon_v3_60_180.json
"""
import argparse
import json
import os

import spiker_ortak_v2 as so
import spiker_sablon as v1

HERE = so.HERE

PAS = [                                                     # v1 PAS[0..4] karsiliklari
    "Pas, {t} topu arkadaşına aktarmış gibi görünüyor.",
    "Pas, {t} {b} topu aktarmış gibi görünüyor.",
    "Pas, {t} topu yaklaşık {m} metre taşımış gibi duruyor.",
    "Pas, {t} oyunu {b} sürdürüyor gibi görünüyor.",
    "Pasla top {t} oyuncusunun ayağına gitmiş gibi.",
]
PAS_YOK_M = [PAS[0], PAS[1], PAS[3], PAS[4]]
TK = [                                                      # v1 TK[0..4] karsiliklari
    "Top kaybı, {k} topu kaybetmiş, {a} almış gibi görünüyor.",
    "Top kaybı, top {a} oyuncusuna geçmiş gibi duruyor.",
    "Top kaybı, {a} {b} topu kazanmış gibi görünüyor.",
    "Top kaybı, {k} burada topu rakibe kaptırmış gibi görünüyor.",
    "Top kaybı, top şimdi {a} oyuncularında gibi görünüyor.",
]
GRUP = [                                                    # v2 GRUP[0..3] karsiliklari
    "{n} pas art arda, {t} yapmış gibi görünüyor.",
    "{n} pasla {t} topu dolaştırıyor gibi görünüyor.",
    "{n} pas kısa sürede görüldü, top {t} oyuncularında gibi.",
    "{n} pas, {t} {b} yapmış gibi duruyor.",
]


def cumle(it, k):
    o = it["olgu"]
    if o["tur"] == "olay_grup":
        return GRUP[k % len(GRUP)].format(t=o["takim"], n=o["pas_sayisi"], b=o["bolge"] or "sahada")
    if o["tur"] == "olay":
        b = o["bolge"] or "sahada"
        if o["tip"] == "PAS":
            havuz = PAS if "mesafe_m" in o else PAS_YOK_M
            return havuz[k % len(havuz)].format(t=o["takim"], b=b, m=o.get("mesafe_m"))
        return TK[k % len(TK)].format(k=o["topu_kaybeden_takim"], a=o["topu_alan_takim"], b=b)
    return v1.cumle(it, k)                                  # pencere ozeti: v1 ile ayni


def kaynak_sec(bas):
    return "veri_360_540" if bas >= 360 else "ana_60_360"


def uret(bas, bit):
    items, ev, _ = so.takvim_v2([(kaynak_sec(bas), bas, bit)])
    sayac = {"olay": 0, "olay_grup": 0, "pencere": 0}
    out = []
    for it in items:
        k = sayac[it["tur"]]
        sayac[it["tur"]] += 1
        out.append(dict(id=it["id"], zaman=it["zaman"], tur=it["tur"], metin=cumle(it, k), kaynak_olay_ids=it["kaynak_olay_ids"],
                        sablon_surumu="v3"))
    return items, out


def main():
    ap = argparse.ArgumentParser(description="Olay-once (v3) sablon cumleleri")
    ap.add_argument("--bas", type=float, default=60.0)
    ap.add_argument("--bit", type=float, default=180.0)
    ap.add_argument("--cikti", default=None, help="vars. spiker_sablon_v3_<bas>_<bit>.json")
    a = ap.parse_args()
    if kaynak_sec(a.bas) == "ana_60_360" and a.bit > 180:
        print(f"UYARI: --bit {a.bit} > 180: test setine girildi.")
    _, out = uret(a.bas, a.bit)
    yol = a.cikti or os.path.join(HERE, f"spiker_sablon_v3_{a.bas:g}_{a.bit:g}.json")
    json.dump(out, open(yol, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for o in out:
        print(o["id"], o["zaman"], o["tur"], "|", o["metin"])
    print("yazildi:", os.path.relpath(yol, HERE))


if __name__ == "__main__":
    main()
