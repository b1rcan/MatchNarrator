"""
spiker_akis.py - Uctan uca hattin 1. adimi: olaylar -> anlatim zaman cizelgesi.
Girdiler : olaylar_zengin.json, pencere_ozet.json (spiker_ortak_v2 uzerinden), spiker_sablon_v2.json (tutarlilik/kaynak etiketi)
Takvim   : spiker_ortak_v2.takvim_v2 (4 sn kovalari, birlesik pas, >= MIN_ARA sn cumle araligi). Dosyadaki sabitler DEGISTIRILMEZ;
           --gecikme yalnizca calisma aninda spiker_ortak_v2.GECIKME niteligine atanir (cumle zamani = olay + gecikme).
Metin    : --mod sablon   -> spiker_sablon_v2.cumle (spiker_sablon_v2.main ile ayni sayac mantigi)
           --mod korumali -> sablon cumlesi LLM ile yeniden ifade edilir, dogrulanir, en fazla 2 yeniden deneme, olmazsa sablona geri donulur
                             (spiker_llm_v2 ile ayni istem/few-shot/sicakliklar/dogrulama). Is bitince `ollama stop <model>`.
Cikti    : --cikti (liste: t_sn, metin, kaynak, olay_tipi, id, tur, kaynak_olay_ids, olay_t_sn) ve <cikti>_ozet.json
Test seti (180+ sn, ana_60_360) icin ENGEL YOK ama uyari yazilir.
"""
import argparse
import json
import os
import subprocess
import sys
import time

import spiker_ortak_v2 as so

HERE = so.HERE


def SISTEM_KORUMALI_V3(L):
    """v2 korumali sistem istemi + olay-once ve yon yasagi kurallari (spiker_llm_v2 DEGISTIRILMEDI)."""
    return (L.SISTEM_KORUMALI + "\n"
            "7) Olay kelimesini (Pas / Top kaybı / '3 pas' gibi) cümlenin BAŞINDA tut: ilk üç kelime içinde olmalı. "
            "Temkinli ifade ('gibi görünüyor', 'gibi duruyor') cümlenin sonunda kalsın.\n"
            "8) Yön, hücum, savunma, atak, ileri/geri, ilerletmek, sol/sağ kanat gibi ifadeler EKLEME; hücum yönü bilinmiyor.")


FEWSHOT_V3 = [                                     # v3 (olay-once) sablon ornekleri ve olay-once yeniden ifadeleri
    ("Pas, Barcelona topu arkadaşına aktarmış gibi görünüyor.", "Pas, Barcelona topu takım arkadaşına ulaştırmış gibi görünüyor."),
    ("Top kaybı, Espanyol topu kaybetmiş, Barcelona almış gibi görünüyor.", "Top kaybı, Espanyol topu kaptırmış, Barcelona almış gibi görünüyor."),
    ("5 pas art arda, Barcelona yapmış gibi görünüyor.", "5 pas arka arkaya, Barcelona oyunu sürdürmüş gibi görünüyor."),
    ("Son on saniyede topa daha çok Espanyol sahip olmuş gibi görünüyor.", "Bu on saniyede top çoğunlukla Espanyol'da kalmış gibi görünüyor."),
    ("Pas, Barcelona sahanın ortasında topu yaklaşık 9 metre taşımış gibi duruyor.", "Pas, Barcelona sahanın ortasında topu yaklaşık 9 metre götürmüş gibi duruyor."),
]
import takim_config  # noqa: E402  (MN_TAKIM_CONFIG verilmezse ornekler degismez)
FEWSHOT_V3 = [(takim_config.uyarla(a), takim_config.uyarla(b)) for a, b in FEWSHOT_V3]


V3_GECIKME = 0.2          # --sablon v3 varsayilan gecikme: OLCUM_19 taramasi, YALNIZ gelistirmede secildi (zamanlama_v4_sonuc.json; 'son' izgarasinda en iyi)
V3_GRUP_ZAMAN = "son"     # --sablon v3 varsayilan: canli uyumlu 'son'. 'ilk' gelistirmede daha iyi ama cumle kovadaki sonraki paslardan ONCE
                          # soylenir (canli yayinda 'N pas' henuz bilinemez) -> yalniz sonradan uretim icin: --grup-zaman ilk (ana ajan karari, OLCUM_19)
                          # (kova kapanmadan 'N pas' bilinemez); canli kullanim icin --grup-zaman son verin.
KAYNAK_ARALIK = {"ana_60_360": (60.0, 360.0), "veri_360_540": (360.0, 540.0), "veri_540_720": (540.0, 720.0)}


def kaynak_sec(bas):
    if bas >= 540:
        return "veri_540_720"
    return "veri_360_540" if bas >= 360 else "ana_60_360"


def olay_tipi(it):
    o = it["olgu"]
    if it["tur"] == "olay":
        return o.get("tip")
    if it["tur"] == "olay_grup":
        return "PAS_GRUP"
    return "PENCERE_OZETI"


def main():
    ap = argparse.ArgumentParser(description="Olaylar -> anlatim zaman cizelgesi (sablon / korumali LLM)")
    ap.add_argument("--bas", type=float, default=60.0, help="baslangic (video sn)")
    ap.add_argument("--bit", type=float, default=180.0, help="bitis (video sn)")
    ap.add_argument("--mod", choices=["sablon", "korumali"], default="sablon")
    ap.add_argument("--model", default="gemma3:4b", help="korumali modda Ollama modeli")
    ap.add_argument("--gecikme", type=float, default=None,
                    help=f"cumle zamani = olay zamani + gecikme (sn); verilmezse v2 -> 0.8, v3 -> {V3_GECIKME}")
    ap.add_argument("--cikti", default="anlatim_zaman_cizelgesi.json")
    ap.add_argument("--sablon", choices=["v2", "v3"], default="v2",
                    help="v2: eski sablonlar (davranis AYNEN); v3: olay-once sablonlar (spiker_sablon_v3) + v3 LLM istemi/dogrulamasi")
    ap.add_argument("--grup-zaman", choices=["ilk", "son"], default=None,
                    help=f"v3: birlesik pas cumlesi kovadaki ilk ya da son olaya gore (vars. {V3_GRUP_ZAMAN}); v2 her zaman 'son'")
    ap.add_argument("--olaylar", default="olaylar_zengin.json", help="zengin olay JSON'u (yeni segment icin ayri dosya)")
    ap.add_argument("--pencere", default="pencere_ozet.json", help="10 sn pencere ozetleri JSON'u (yoksa/bos ise ozet cumlesi uretilmez)")
    ap.add_argument("--kaynak", default=None, help="olay kaynagi (vars. bas'a gore: <360 ana_60_360, <540 veri_360_540, aksi veri_540_720)")
    a = ap.parse_args()

    gecikme = a.gecikme if a.gecikme is not None else (V3_GECIKME if a.sablon == "v3" else 0.8)
    grup_zaman = "son" if a.sablon == "v2" else (a.grup_zaman or V3_GRUP_ZAMAN)
    if a.sablon == "v2" and a.grup_zaman == "ilk":
        print("UYARI: --grup-zaman ilk yalniz --sablon v3 ile kullanilir; v2 eski davranisla (son) calisiyor.", flush=True)

    def yol(p):
        return p if os.path.isabs(p) else os.path.join(HERE, p)

    varsayilan_veri = (os.path.normcase(yol(a.olaylar)) == os.path.normcase(yol("olaylar_zengin.json"))
                       and os.path.normcase(yol(a.pencere)) == os.path.normcase(yol("pencere_ozet.json")))
    rec_liste = so.REC if varsayilan_veri else json.load(open(yol(a.olaylar), encoding="utf-8"))
    if varsayilan_veri:
        win_liste = so.WIN
    elif os.path.isfile(yol(a.pencere)):
        win_liste = json.load(open(yol(a.pencere), encoding="utf-8"))
    else:
        print(f"UYARI: pencere ozeti dosyasi yok ({a.pencere}); 10 sn ozet cumlesi uretilmeyecek.", flush=True)
        win_liste = []

    kaynak = a.kaynak or kaynak_sec(a.bas)
    if kaynak == "ana_60_360" and a.bit > 180:
        print(f"UYARI: --bit {a.bit} > 180: TEST SETINE (180+ sn) girildi; sonuclar gelistirme olcumu sayilmamali.", flush=True)
    if kaynak in KAYNAK_ARALIK and a.bit > KAYNAK_ARALIK[kaynak][1]:
        print(f"UYARI: --bit {a.bit} kaynagin ({kaynak}) olay araligini asiyor; o kisimda olay yok.", flush=True)

    if a.sablon == "v2":
        so.GECIKME = gecikme                    # yalniz calisma aninda; dosyadaki sabit (0.5) degismez
        if not varsayilan_veri:
            so.REC, so.WIN = rec_liste, win_liste
        items, ev, _ = so.takvim_v2([(kaynak, a.bas, a.bit)])
    else:
        import spiker_ortak_v3 as so3
        items, ev, _ = so3.takvim_v3([(kaynak, a.bas, a.bit)], gecikme, grup_zaman, rec_liste, win_liste)

    if a.sablon == "v3":
        import spiker_sablon_v3 as sv
    else:
        import spiker_sablon_v2 as sv
    v2json = json.load(open(os.path.join(HERE, "spiker_sablon_v2.json"), encoding="utf-8"))
    v2_by_ids = {tuple(x["kaynak_olay_ids"]): x["metin"] for x in v2json}

    sayac = {"olay": 0, "olay_grup": 0, "pencere": 0}
    sablonlar = []
    for it in items:
        k = sayac[it["tur"]]
        sayac[it["tur"]] += 1
        sablonlar.append(sv.cumle(it, k))

    llm_meta = None
    metinler, kaynaklar = [], []
    if a.mod == "sablon":
        for it, s in zip(items, sablonlar):
            metinler.append(s)
            if a.sablon == "v3":
                kaynaklar.append("sablon_v3")
            else:
                kaynaklar.append("sablon_v2_json" if v2_by_ids.get(tuple(it["kaynak_olay_ids"])) == s else "sablon_uretildi")
    else:
        import spiker_llm_v2 as L
        from spiker_llm import temizle
        import olgu_kontrol as OK

        if a.sablon == "v3":
            sistem, fewshot = SISTEM_KORUMALI_V3(L), FEWSHOT_V3
        else:
            sistem, fewshot = L.SISTEM_KORUMALI, L.FEWSHOT

        def dogrula(m, sablon, olgu, tur):
            v = L.dogrula(m, sablon, olgu)
            if a.sablon == "v3":
                if not OK.olay_basta(m, tur):
                    v.append("f_olay_basta")
                if OK.yon_eslesmeleri(m):
                    v.append("g_yon")
            return v

        msgs0 = [{"role": "system", "content": sistem}]
        for x, y in fewshot:
            msgs0 += [{"role": "user", "content": f"Cümle: {x}"}, {"role": "assistant", "content": y}]

        def korumali(sablon, olgu, tur):
            msgs = msgs0 + [{"role": "user", "content": f"Cümle: {sablon}"}]
            for n, temp in enumerate(L.TEMPS, 1):
                m = temizle(L.sor(a.model, msgs, temp)["message"]["content"])
                if not dogrula(m, sablon, olgu, tur):
                    return m, False, n
            return sablon, True, len(L.TEMPS)

        t = time.time()
        L.sor(a.model, [{"role": "user", "content": "Merhaba"}], 0.3)     # yukleme
        yukleme = round(time.time() - t, 2)
        t = time.time()                                                     # GERCEK istemle isinma (sistem + few-shot + ornek cumle); olcume dahil degil
        L.sor(a.model, msgs0 + [{"role": "user", "content": f"Cümle: {fewshot[0][0]}"}], L.TEMPS[0])
        isinma = round(time.time() - t, 2)
        print(f"LLM yukleme {yukleme} sn, isinma (gercek istem) {isinma} sn", flush=True)
        llm_meta = {"model": a.model, "yukleme_sn": yukleme, "isinma_sn": isinma, "cumle_sn": [], "geri_donus": 0, "deneme_sayisi": [],
                    "yeniden_deneme_toplam": 0, "sablon_surumu": a.sablon}
        try:
            for it, s in zip(items, sablonlar):
                t = time.time()
                m, geri, n = korumali(s, it["olgu"], it["tur"])
                llm_meta["cumle_sn"].append(round(time.time() - t, 2))
                llm_meta["geri_donus"] += geri
                llm_meta["deneme_sayisi"].append(n)
                llm_meta["yeniden_deneme_toplam"] += n - 1
                metinler.append(m)
                if a.sablon == "v3":
                    kaynaklar.append("sablon_v3_geri_donus" if geri else f"llm_{a.model}_v3")
                else:
                    kaynaklar.append("sablon_geri_donus" if geri else f"llm_{a.model}")
        finally:
            subprocess.run(["ollama", "stop", a.model], capture_output=True)
            print(f"ollama stop {a.model} calistirildi", flush=True)

    rec = {r["id"]: r for r in rec_liste}
    cikti = []
    for it, m, kay in zip(items, metinler, kaynaklar):
        olay_ici = it["tur"] in ("olay", "olay_grup")
        olay_t = max(rec[i]["zaman_sn"] for i in it["kaynak_olay_ids"]) if olay_ici else None
        olay_ilk_t = min(rec[i]["zaman_sn"] for i in it["kaynak_olay_ids"]) if olay_ici else None
        ref = it.get("zaman_referansi") or ("son_olay" if it["tur"] == "olay_grup" else ("olay" if olay_ici else "pencere"))
        cikti.append(dict(t_sn=it["zaman_sn"], metin=m, kaynak=kay, olay_tipi=olay_tipi(it), id=it["id"], tur=it["tur"],
                          kaynak_olay_ids=it["kaynak_olay_ids"], olay_t_sn=olay_t, olay_ilk_t_sn=olay_ilk_t, zaman_referansi=ref,
                          sablon_surumu=a.sablon, gecikme=gecikme, grup_zaman=grup_zaman))

    # >= MIN_ARA kurali dogrulamasi
    aralar = [round(b["t_sn"] - x["t_sn"], 3) for x, b in zip(cikti, cikti[1:])]
    ihlal = [(cikti[i]["id"], cikti[i + 1]["id"], d) for i, d in enumerate(aralar) if d < so.MIN_ARA - 1e-6]
    if ihlal:
        print("UYARI: MIN_ARA ihlali:", ihlal, flush=True)

    gec = [c["t_sn"] - c["olay_t_sn"] for c in cikti if c["olay_t_sn"] is not None]
    kap = so.kapsama(items, ev)
    ozet = dict(bas=a.bas, bit=a.bit, kaynak_segment=kaynak, mod=a.mod, sablon_surumu=a.sablon, gecikme=gecikme, grup_zaman=grup_zaman,
                olaylar=os.path.relpath(yol(a.olaylar), HERE).replace("\\", "/"), pencere_ozeti_sayisi=len(win_liste), min_ara=so.MIN_ARA,
                cumle_sayisi=len(cikti), tur_dagilimi={t: sum(c["tur"] == t for c in cikti) for t in ("olay", "olay_grup", "pencere")},
                olay_sayisi=kap["olay"], temsil_edilen_olay=kap["temsil_edilen_olay"], kapsama=round(kap["kapsama"], 3),
                olay_basina_cumle=round((kap["olay_slot"]) / max(kap["olay"], 1), 3),
                cumle_olay_farki_ort_sn=round(sum(gec) / len(gec), 2) if gec else None, cumle_olay_farki_maks_sn=round(max(gec), 2) if gec else None,
                min_aralik_sn=min(aralar) if aralar else None, min_ara_ihlali=len(ihlal),
                kaynak_dagilimi={k: kaynaklar.count(k) for k in dict.fromkeys(kaynaklar)}, llm=llm_meta)

    out = a.cikti if os.path.isabs(a.cikti) else os.path.join(HERE, a.cikti)
    json.dump(cikti, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ozet_yol = os.path.splitext(out)[0] + "_ozet.json"
    json.dump(ozet, open(ozet_yol, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for c in cikti:
        print(f"{c['t_sn']:7.2f}  {c['olay_tipi']:<14} {c['kaynak']:<16} {c['metin']}")
    print(json.dumps({k: v for k, v in ozet.items() if k != "llm"}, ensure_ascii=False))
    print("yazildi:", out, "|", ozet_yol)
    return 0


if __name__ == "__main__":
    sys.exit(main())
