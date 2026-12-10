"""
takim_degerlendir.py - Takim/rol atamasi yontemlerinin (M0-M4) takim_gt.csv uzerinde degerlendirmesi.

ON KOSUL: olcum_setleri/takim_gt.csv (takim_etiket.py) ve olcum_setleri/kurulum_<mac>.json (takim_kurulum.py).
  python takim_degerlendir.py                # iki mac, eksik GT varsa durur
  python takim_degerlendir.py --kismi        # eksik GT ile (yalniz etiketlenenler)

Akis (her mac ayri):
  1) Butunluk: ornek_takim.csv SHA-256 (etiket_ortak.ornek_oku); GT satirlari ornek listesindeki kutularla ayni;
     kurulum ornekleri her GT karesinden >= 5 sn uzak (sizinti yok); kilitli araliklar kodla reddedilir.
  2) Kurulum ozellikleri: renk histogrami, SigLIP gommesi, forma rengi (Lab); kalecilerin kale tarafi (homografi).
  3) Her GT karesi k icin [k-W, k+W] penceresinde mevcut izleyici (best.pt + BoT-SORT, extract_v2 ayarlari,
     her pencerede sifirdan) calistirilir; GT kutusu k karesindeki ize IoU >= 0.5 ile eslenir.
     1. gecis: tum kutular + forma rengi (M0 icin); 2. gecis: eslesen izlerin kesitleri + k karesinin homografisi.
  4) Yontemler: M0, M1_knn, M1_lr, M2_knn, M2_lr, M3 (taban = kurulum LOO en iyisi), M4.
  5) Metrikler: tam sinif dogrulugu (+%95 Wilson), sinif bazli dogruluk (GT sinifi basina), karisiklik matrisi,
     rol dogrulugu (A / B / kaleci / hakem / yanlis_tespit). 'belirsiz' GT degerlendirmeye girmez.
Ciktilar: olcum_setleri/takim_degerlendirme.json, olcum_setleri/takim_degerlendirme.md
Onbellek: takim_onbellek/<mac>_W<pencere>.pkl (git'e girmez)

ON KAYIT (TAKIM_YONTEM_KILIDI.md): nihai yontem = M3 (taban = kurulum uzerinde birini-disarida-birak en iyisi,
esitlikte VARYANTLAR sirasindaki ilk). M0-M2 ve M4 yalniz karsilastirma icin raporlanir; M4 degerlendirme disi
(gerekce: M4_NOTU). Dondurulmus etiketler (takim_gt.csv, kurulum_<mac>.json) etiket_hash.txt ile eslesmezse durur.
--mac ile calistirilinca diger maclarin onceki sonuclari (ayni GT ve kurulum sayimiyla) raporda korunur.
"""
import argparse
import datetime
import json
import os
import pickle
import time

import cv2
import numpy as np
import pandas as pd

import takim_siniflandirici as ts
from etiket_ortak import HERE, MACLAR, SET_DIR, KareOkuyucu, csv_oku, ornek_oku, video_yolu
from takim_etiket import field_mask, inside_field
from test_kilidi import kare_kilitli, kilit_kontrol

AYRIM_SN = 5.0
IOU_ESIK = 0.5
VARYANTLAR = [("M1", "knn"), ("M1", "lr"), ("M2", "knn"), ("M2", "lr")]
GT_YOL = os.path.join(SET_DIR, "takim_gt.csv")
ONB = os.path.join(HERE, "takim_onbellek")
ETIKET_HASH = os.path.join(SET_DIR, "etiket_hash.txt")
NIHAI_YONTEM = "M3"      # on kayit: TAKIM_YONTEM_KILIDI.md; sonuca gore degistirilmez
M4_NOTU = ("M4 degerlendirme disi: M4 yalniz kaleci kararlarini ceza sahasi tarafi on bilgisiyle duzeltir; "
           "M3 ilk degerlendirmede GT kalecilerinin tamamini dogru buldu (Barcelona A kaleci 2/2, B kaleci 6/6; "
           "Ing-Jap B kaleci 5/5) ve M4 hicbir ornekte M3'ten farkli karar vermedi. Tablo ve karisiklik "
           "matrisinde bilgi icin durur; nihai yontem secimine girmez. Degerlendirme akisi degistirilmedi.")
KURULUM_NOTU = {   # kurulum araci (takim_kurulum.py --ara) ile daha fazla ornek bulunamadi; kurulum bu haliyle son
    "barcelona": "Barca kalecisi icin yalnizca 1, Espanyol oyuncusu icin 4 ornek bulundu.",
}


def dondurulmus_kontrol(ad):
    """etiket_hash.txt'deki (commit 975e2a9) SHA-256 ile eslesmeyen dondurulmus etiket dosyasinda durur."""
    from etiket_ortak import sha256
    beklenen = {s.split()[1]: s.split()[0] for s in open(ETIKET_HASH, encoding="utf-8") if s.strip()}
    if ad not in beklenen or sha256(os.path.join(SET_DIR, ad)) != beklenen[ad]:
        raise SystemExit(f"HATA: {ad} etiket_hash.txt ile eslesmiyor - dondurulmus etiket degistirilmis olabilir.")


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


# ----------------------------------------------------------------------------------------------
def gt_yukle(kismi):
    ornek = {r["ornek_id"]: r for r in ornek_oku("ornek_takim.csv")}
    dondurulmus_kontrol("takim_gt.csv")
    gt = csv_oku(GT_YOL)
    if not gt:
        raise SystemExit(f"HATA: {GT_YOL} yok veya bos (once takim_etiket.py ile etiketleyin).")
    for r in gt:
        o = ornek.get(r["ornek_id"])
        if o is None or any(str(o[k]) != str(r[k]) for k in ("mac", "kare", "x1", "y1", "x2", "y2")):
            raise SystemExit(f"HATA: GT satiri ornek listesiyle uyusmuyor: {r['ornek_id']}")
    if len(gt) < len(ornek) and not kismi:
        raise SystemExit(f"HATA: GT eksik ({len(gt)}/{len(ornek)}). Bilerek yapiliyorsa --kismi.")
    for r in gt:
        r["sinif"] = ts.KOD[int(r["etiket"])]
    return gt, ornek


def kurulum_yukle(mac, ornek, eksik_izin=False):
    yol = os.path.join(SET_DIR, f"kurulum_{mac}.json")
    if not os.path.exists(yol):
        raise SystemExit(f"HATA: {yol} yok (once takim_kurulum.py --mac {mac}).")
    dondurulmus_kontrol(f"kurulum_{mac}.json")
    d = json.load(open(yol, encoding="utf-8"))
    say = {s: sum(1 for o in d["ornekler"] if o["sinif"] == s) for s in ts.SINIFLAR}
    eksik = [s for s in ("A_takimi", "B_takimi", "A_kaleci", "B_kaleci", "hakem") if say[s] < 5]
    if eksik and not eksik_izin:
        raise SystemExit(f"HATA: kurulum_{mac}: eksik sinif {eksik} {say} (bilerek: --eksik-kurulum {mac})")
    if eksik:
        print(f"UYARI: kurulum_{mac} eksik siniflarla kullaniliyor: {eksik} {say}")
    if any(say[s] == 0 for s in ("A_takimi", "B_takimi")):
        raise SystemExit(f"HATA: kurulum_{mac}: A/B takimi ornegi yok {say}")
    fps = KareOkuyucu(mac).fps
    gk = np.array(sorted({int(o["kare"]) for o in ornek.values() if o["mac"] == mac}))
    for o in d["ornekler"]:
        if np.min(np.abs(gk - int(o["kare"]))) < AYRIM_SN * fps:
            raise SystemExit(f"HATA: kurulum ornegi bir GT karesine {AYRIM_SN} sn'den yakin: {o}")
        if kare_kilitli(video_yolu(mac), int(o["kare"]), fps):
            raise SystemExit("TEST KILIDI: kurulum orneklerinde kilitli kare var")
    return d, say


# ----------------------------------------------------------------------------------------------
def kurulum_ozellik(mac, kur, saha_model):
    ok_ = KareOkuyucu(mac)
    hist, sigk, renk, siniflar, taraf = [], [], [], [], {}
    for o in kur["ornekler"]:
        img = ok_.oku(int(o["kare"]))
        b = (o["x1"], o["y1"], o["x2"], o["y2"])
        hist.append(ts.renk_hist(ts.ust_govde(img, *b)))
        sigk.append(ts.siglip_kesit(img, *b))
        renk.append(ts.jersey_color(img, *b))
        siniflar.append(o["sinif"])
        if o["sinif"] in ("A_kaleci", "B_kaleci"):
            H, kap = ts.tek_kare_homografi(saha_model, img)
            if H is not None and kap >= ts.KAPSAMA_GUVEN:
                taraf.setdefault(o["sinif"], []).append(ts.saha_yari(H, (o["x1"] + o["x2"]) / 2, o["y2"]))
    kaleci_tarafi = {}
    for s, v in taraf.items():
        vals, cnt = np.unique(v, return_counts=True)
        kaleci_tarafi[s] = str(vals[cnt.argmax()])
    return dict(hist=np.array(hist), sigk=sigk, renk=np.array(renk, float), sinif=np.array(siniflar),
                kaleci_tarafi=kaleci_tarafi, kaleci_taraf_ham={k: list(v) for k, v in taraf.items()})


def pencereler(mac, gt_mac, W_sn, saha_model):
    """Her GT karesi icin iz penceresi: 1. gecis (tum kutular), 2. gecis (eslesen izlerin kesitleri)."""
    from ultralytics import YOLO
    yol = video_yolu(mac)
    cap = cv2.VideoCapture(yol)
    fps = cap.get(cv2.CAP_PROP_FPS)
    a, b = MACLAR[mac]["aralik"]
    fa, fb = int(np.ceil(a * fps)), int(np.floor(b * fps)) - 1
    W = int(round(W_sn * fps))
    tum_kutular, gt_bilgi = [], {}
    kareler = sorted({int(r["kare"]) for r in gt_mac})
    t0 = time.time()
    for n, k in enumerate(kareler):
        s, e = max(k - W, fa), min(k + W, fb)
        kilit_kontrol(yol, s / fps, (e + 1) / fps, "takim_degerlendir pencere")
        model = YOLO(os.path.join(HERE, "best.pt"))          # her pencerede sifirdan izleyici
        satir = []
        cap.set(cv2.CAP_PROP_POS_FRAMES, s)
        for f in range(s, e + 1):
            assert not kare_kilitli(yol, f, fps)
            ok, img = cap.read()
            if not ok:
                break
            field = field_mask(img)
            r = model.track(img, persist=True, classes=[0, 1, 2], conf=0.30, imgsz=960,
                            tracker="botsort.yaml", device=0, verbose=False)[0]
            if r.boxes.id is None:
                continue
            for tid, cls, conf, xyxy in zip(r.boxes.id.int().tolist(), r.boxes.cls.int().tolist(),
                                            r.boxes.conf.tolist(), r.boxes.xyxy.tolist()):
                x1, y1, x2, y2 = map(int, xyxy)
                if not inside_field(field, (x1 + x2) / 2, y2):
                    continue
                L_, A_, B_ = ts.jersey_color(img, x1, y1, x2, y2)
                satir.append(dict(pencere=k, kare=f, tid=tid, class_id=cls, x1=x1, y1=y1, x2=x2, y2=y2,
                                  conf=round(conf, 3), L=L_, A=A_, B=B_))
        pdf = pd.DataFrame(satir)
        tum_kutular += satir
        # GT kutularini k karesindeki izlere esle
        hedefler = [r for r in gt_mac if int(r["kare"]) == k]
        kk = pdf[pdf["kare"] == k] if len(pdf) else pdf
        eslesme = {}
        for r in hedefler:
            gb = (int(r["x1"]), int(r["y1"]), int(r["x2"]), int(r["y2"]))
            best, bt = 0.0, None
            for q in kk.itertuples():
                v = iou(gb, (q.x1, q.y1, q.x2, q.y2))
                if v > best:
                    best, bt = v, q.tid
            eslesme[r["ornek_id"]] = (bt if best >= IOU_ESIK else None, round(best, 3))
        # 2. gecis: eslesen izlerin kesitleri + GT kutularinin kendi kesitleri + k karesinin homografisi
        izler = {t for t, _ in eslesme.values() if t is not None}
        iz_kutu = {t: pdf[pdf["tid"] == t].sort_values("kare") for t in izler}
        iz_hist = {t: [] for t in izler}
        iz_sigk = {t: [] for t in izler}
        H, kap = None, 0.0
        gt_ozel = {}
        cap.set(cv2.CAP_PROP_POS_FRAMES, s)
        for f in range(s, e + 1):
            ok, img = cap.read()
            if not ok:
                break
            for t in izler:
                q = iz_kutu[t][iz_kutu[t]["kare"] == f]
                for row in q.itertuples():
                    bx = (row.x1, row.y1, row.x2, row.y2)
                    iz_hist[t].append(ts.renk_hist(ts.ust_govde(img, *bx)))
                    iz_sigk[t].append(ts.siglip_kesit(img, *bx))
            if f == k:
                H, kap = ts.tek_kare_homografi(saha_model, img)
                for r in hedefler:
                    bx = (int(r["x1"]), int(r["y1"]), int(r["x2"]), int(r["y2"]))
                    gt_ozel[r["ornek_id"]] = dict(hist=ts.renk_hist(ts.ust_govde(img, *bx)),
                                                  sigk=ts.siglip_kesit(img, *bx), renk=ts.jersey_color(img, *bx))
        for r in hedefler:
            t, v = eslesme[r["ornek_id"]]
            g = dict(gt_ozel[r["ornek_id"]], H=H, kapsama=kap, iou=v, tid=t)
            if t is not None:
                fr = iz_kutu[t]["kare"].to_list()
                g.update(iz_kareler=fr, iz_hedef=fr.index(k), iz_hist=np.array(iz_hist[t]), iz_sigk=iz_sigk[t])
            gt_bilgi[r["ornek_id"]] = g
        el = time.time() - t0
        print(f"  {mac}: pencere {n + 1}/{len(kareler)} (kare {k}) | {el / 60:.1f} dk, "
              f"kalan ~{el / (n + 1) * (len(kareler) - n - 1) / 60:.1f} dk", flush=True)
    cap.release()
    return pd.DataFrame(tum_kutular), gt_bilgi


# ----------------------------------------------------------------------------------------------
def degerlendir_mac(mac, gt_all, ornek, W_sn, yeniden, eksik_izin=False):
    from ultralytics import YOLO
    gt_mac = [r for r in gt_all if r["mac"] == mac]
    if not gt_mac:
        return None
    kur, say = kurulum_yukle(mac, ornek, eksik_izin)
    os.makedirs(ONB, exist_ok=True)
    onb = os.path.join(ONB, f"{mac}_W{W_sn:g}.pkl")
    saha_model = YOLO(os.path.join(HERE, "football-pitch-detection.pt"))
    imza = (sorted(r["ornek_id"] for r in gt_mac), json.dumps(kur["ornekler"], sort_keys=True))
    if os.path.exists(onb) and not yeniden:
        d = pickle.load(open(onb, "rb"))
        if d.get("imza") != imza:
            d = None
    else:
        d = None
    if d is None:
        kf = kurulum_ozellik(mac, kur, saha_model)
        kutular, gtb = pencereler(mac, gt_mac, W_sn, saha_model)
        d = dict(imza=imza, kf=kf, kutular=kutular, gtb=gtb)
        pickle.dump(d, open(onb, "wb"))
    kf, kutular, gtb = d["kf"], d["kutular"], d["gtb"]

    # ---- SigLIP gommeleri (kurulum + GT + iz kesitleri) ----
    gom = ts.SiglipGomucu()
    kf_sig = gom(kf["sigk"])
    gt_ids = [r["ornek_id"] for r in gt_mac]
    gt_sig = dict(zip(gt_ids, gom([gtb[i]["sigk"] for i in gt_ids])))
    iz_sig = {i: gom(gtb[i]["iz_sigk"]) for i in gt_ids if gtb[i]["tid"] is not None}

    # ---- M1/M2 varyantlari ----
    X_kur = {"M1": kf["hist"], "M2": np.hstack([kf_sig, kf["hist"]])}
    y_kur = kf["sinif"]
    modeller, loo = {}, {}
    for tur, algo in VARYANTLAR:
        modeller[f"{tur}_{algo}"] = ts.GozetimliSiniflandirici(tur, algo).egit(X_kur[tur], y_kur)
        loo[f"{tur}_{algo}"] = round(ts.loo_dogruluk(tur, algo, X_kur[tur], y_kur), 3)
    taban = max(VARYANTLAR, key=lambda v: loo[f"{v[0]}_{v[1]}"])        # esitlikte listedeki ilk
    taban_ad = f"{taban[0]}_{taban[1]}"

    def ozl(tur, hist, sig):
        return hist if tur == "M1" else np.hstack([sig, hist])

    # ---- M0 ----
    m0_renk = {s: np.nanmean(kf["renk"][kf["sinif"] == s], axis=0) for s in ("A_takimi", "B_takimi")}
    pl = kutular.copy()
    pl["iz"] = pl["pencere"].astype(str) + "_" + pl["tid"].astype(str)
    pl["kare_anahtari"] = pl["pencere"].astype(str) + "_" + pl["kare"].astype(str)
    m0_karar, m0_bilgi = ts.m0_iz_kararlari(pl, m0_renk)

    tahmin = {m: {} for m in ["M0"] + [f"{t}_{a}" for t, a in VARYANTLAR] + ["M3", "M4"]}
    ek = {}
    for r in gt_mac:
        i = r["ornek_id"]
        g = gtb[i]
        iz_anahtar = f"{r['kare']}_{g['tid']}" if g["tid"] is not None else None
        tahmin["M0"][i] = (m0_karar.get(iz_anahtar) if iz_anahtar in m0_karar
                           else ts.m0_tek_kutu(int(r["det_sinif"]), g["renk"], m0_bilgi))
        for tur, algo in VARYANTLAR:
            ad = f"{tur}_{algo}"
            tahmin[ad][i] = modeller[ad].tahmin(ozl(tur, g["hist"], gt_sig[i])[None, :])[0]
        # M3 / M4
        tm = modeller[taban_ad]
        carpan = np.ones(len(ts.SINIFLAR), np.float32)
        taraf = None
        if g["H"] is not None and g["kapsama"] >= ts.KAPSAMA_GUVEN:
            taraf = ts.ceza_sahasi_tarafi(g["H"], (int(r["x1"]) + int(r["x2"])) / 2, int(r["y2"]))
            carpan = ts.m4_carpan(taraf, kf["kaleci_tarafi"])
        if g["tid"] is not None:
            P = tm.olasilik(ozl(taban[0], g["iz_hist"], iz_sig[i]) if taban[0] == "M2" else g["iz_hist"])
            lab3, oran3, parca, nbol = ts.m3_karar(P, g["iz_hedef"])
            lab4, oran4 = ts.m4_karar(P, parca, carpan)
            ek[i] = dict(iz_uzunluk=len(P), oy_orani=round(oran3, 3), bolme=nbol, parca=list(parca), taraf=taraf)
        else:
            p = tm.olasilik(ozl(taban[0], g["hist"], gt_sig[i])[None, :])[0]
            lab3 = ts.SINIFLAR[int(p.argmax())]
            lab4 = ts.SINIFLAR[int((p * carpan).argmax())]
            ek[i] = dict(iz_uzunluk=0, taraf=taraf)
        tahmin["M3"][i], tahmin["M4"][i] = lab3, lab4

    # ---- metrikler ----
    deg = [r for r in gt_mac if r["sinif"] != "belirsiz"]
    sonuc = {}
    for m, t in tahmin.items():
        y = [r["sinif"] for r in deg]
        p = [t[r["ornek_id"]] for r in deg]
        n, k = len(y), sum(a == b for a, b in zip(y, p))
        rk = sum(ts.ROL.get(a) == ts.ROL.get(b) for a, b in zip(y, p))
        sinif_dog = {}
        for s in ts.SINIFLAR:
            idx = [j for j, a in enumerate(y) if a == s]
            if idx:
                sinif_dog[s] = dict(n=len(idx), dogru=sum(p[j] == s for j in idx),
                                    dogruluk=round(sum(p[j] == s for j in idx) / len(idx), 3))
        pred_s = ts.SINIFLAR + sorted({x for x in p if x not in ts.SINIFLAR})
        km = pd.crosstab(pd.Categorical(y, categories=ts.SINIFLAR), pd.Categorical(p, categories=pred_s),
                         rownames=["GT"], colnames=["tahmin"], dropna=False)
        sonuc[m] = dict(n=n, dogru=k, dogruluk=round(k / n, 3) if n else None, ci95=wilson(k, n),
                        rol_dogruluk=round(rk / n, 3) if n else None, sinif_bazli=sinif_dog,
                        karisiklik={str(a): {str(b): int(km.loc[a, b]) for b in km.columns} for a in km.index})
    bilgi = dict(gt_n=len(gt_mac), belirsiz=len(gt_mac) - len(deg),
                 gt_sinif={s: sum(r["sinif"] == s for r in gt_mac) for s in ts.SINIFLAR + ["belirsiz"]},
                 kurulum_sayim=say, kurulum_eksik_izinli=eksik_izin, kurulum_notu=KURULUM_NOTU.get(mac), loo=loo, m3_taban=taban_ad, kaleci_tarafi=kf["kaleci_tarafi"],
                 kaleci_taraf_ham=kf["kaleci_taraf_ham"],
                 iz_eslesme_orani=round(np.mean([gtb[r["ornek_id"]]["tid"] is not None for r in gt_mac]), 3),
                 homografi_guvenilir_orani=round(np.mean([gtb[r["ornek_id"]]["H"] is not None and
                                                          gtb[r["ornek_id"]]["kapsama"] >= ts.KAPSAMA_GUVEN
                                                          for r in gt_mac]), 3),
                 m0={k: v for k, v in m0_bilgi.items() if not k.startswith("_")}, pencere_sn=W_sn)
    ornek_tahmin = [dict(ornek_id=r["ornek_id"], gt=r["sinif"], **{m: tahmin[m][r["ornek_id"]] for m in tahmin},
                         **ek.get(r["ornek_id"], {})) for r in gt_mac]
    return dict(bilgi=bilgi, sonuc=sonuc, ornek_tahmin=ornek_tahmin,
                tarih=datetime.datetime.now().isoformat(timespec="seconds"))


def onceki_sonuc(mac, gt_all, ornek, W_sn):
    """--mac ile calisilinca diger macin onceki sonucu: yalniz ayni pencere, ayni GT etiketleri ve ayni kurulum
    sayimiyla uretilmisse korunur (aksi halde durur; o mac da yeniden calistirilmali)."""
    yol = os.path.join(SET_DIR, "takim_degerlendirme.json")
    eski = json.load(open(yol, encoding="utf-8")) if os.path.exists(yol) else {}
    d = eski.get("maclar", {}).get(mac)
    if d is None:
        return None
    gt = {r["ornek_id"]: r["sinif"] for r in gt_all if r["mac"] == mac}
    _, say = kurulum_yukle(mac, ornek, eksik_izin=True)
    sorun = []
    if float(d["bilgi"].get("pencere_sn", -1)) != float(W_sn):
        sorun.append("pencere")
    if {o["ornek_id"]: o["gt"] for o in d["ornek_tahmin"]} != gt:
        sorun.append("GT")
    if d["bilgi"]["kurulum_sayim"] != say:
        sorun.append("kurulum sayimi")
    if sorun:
        raise SystemExit(f"HATA: {mac} onceki sonucu korunamaz ({', '.join(sorun)} farkli); --mac {mac} ile yeniden calistirin.")
    d.setdefault("tarih", eski.get("tarih"))
    d["bilgi"].setdefault("kurulum_notu", KURULUM_NOTU.get(mac))
    d["onceki_calismadan"] = True
    return d


def md_yaz(rapor):
    out = [f"# Takim atamasi degerlendirmesi (M0-M4)", "",
           f"Tarih: {rapor['tarih']} · pencere +-{rapor['pencere_sn']} sn · takim_gt satiri: {rapor['gt_n']}", "",
           f"Nihai yontem (on kayit, TAKIM_YONTEM_KILIDI.md): **{NIHAI_YONTEM}** — taban, kurulum uzerinde "
           "birini-disarida-birak dogrulugu en yuksek M1/M2 varyanti (esitlikte listedeki ilk).", "",
           f"Not: {M4_NOTU}", ""]
    for mac, d in rapor["maclar"].items():
        b = d["bilgi"]
        kaynak = " (onceki calismadan korundu)" if d.get("onceki_calismadan") else ""
        out += [f"## {mac}", "", f"Calisma tarihi: {d.get('tarih')}{kaynak} · kurulum sayimi: {b['kurulum_sayim']}"
                + (" · EKSIK KURULUM (--eksik-kurulum)" if b.get("kurulum_eksik_izinli") else ""), ""]
        if b.get("kurulum_notu"):
            out += [f"Kurulum notu: {b['kurulum_notu']}", ""]
        out += [
                f"GT: {b['gt_sinif']} · iz eslesme {b['iz_eslesme_orani']} · guvenilir homografi "
                f"{b['homografi_guvenilir_orani']} · M3 tabani: {b['m3_taban']} (LOO {b['loo']}) · "
                f"kaleci tarafi {b['kaleci_tarafi']}", "",
                "| Yontem | n | Dogruluk | %95 GA | Rol dogrulugu | " + " | ".join(ts.SINIFLAR) + " |",
                "|---|---|---|---|---|" + "---|" * len(ts.SINIFLAR)]
        for m, s in d["sonuc"].items():
            sb = [f"{s['sinif_bazli'][c]['dogru']}/{s['sinif_bazli'][c]['n']}" if c in s["sinif_bazli"] else "-"
                  for c in ts.SINIFLAR]
            ad = f"{m} (nihai)" if m == NIHAI_YONTEM else (f"{m} (degerlendirme disi)" if m == "M4" else m)
            out.append(f"| {ad} | {s['n']} | {s['dogruluk']} | {s['ci95'][0]}-{s['ci95'][1]} | {s['rol_dogruluk']} | "
                       + " | ".join(sb) + " |")
        out.append("")
        for m, s in d["sonuc"].items():
            km = s["karisiklik"]
            cols = list(next(iter(km.values())).keys())
            out += [f"Karisiklik matrisi — {mac} {m} (satir GT, sutun tahmin)", "",
                    "| GT \\ tahmin | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
            out += [f"| {g} | " + " | ".join(str(km[g][c]) for c in cols) + " |" for g in km]
            out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--kismi", action="store_true", help="GT tamamlanmadan (yalniz etiketlenenler)")
    ap.add_argument("--pencere-sn", type=float, default=2.0, help="iz penceresi yari genisligi (sn)")
    ap.add_argument("--mac", choices=list(MACLAR), action="append", help="yalniz bu mac(lar)")
    ap.add_argument("--yeniden", action="store_true", help="onbellegi yok say")
    ap.add_argument("--eksik-kurulum", choices=list(MACLAR), action="append", default=[],
                    help="bu macta 5'ten az kurulum ornegine izin ver (raporda isaretlenir)")
    a = ap.parse_args()
    gt, ornek = gt_yukle(a.kismi)
    rapor = dict(tarih=datetime.datetime.now().isoformat(timespec="seconds"), pencere_sn=a.pencere_sn,
                 gt_n=len(gt), kismi=a.kismi, maclar={})
    for mac in list(MACLAR):
        if a.mac and mac not in a.mac:
            r = onceki_sonuc(mac, gt, ornek, a.pencere_sn)
            if r:
                print(f"== {mac}: onceki sonuc korunuyor ({r['tarih']}) ==", flush=True)
                rapor["maclar"][mac] = r
            continue
        print(f"== {mac} ==", flush=True)
        r = degerlendir_mac(mac, gt, ornek, a.pencere_sn, a.yeniden, mac in a.eksik_kurulum)
        if r:
            rapor["maclar"][mac] = r
    json.dump(rapor, open(os.path.join(SET_DIR, "takim_degerlendirme.json"), "w", encoding="utf-8"),
              indent=1, ensure_ascii=False, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    md = md_yaz(rapor)
    open(os.path.join(SET_DIR, "takim_degerlendirme.md"), "w", encoding="utf-8").write(md)
    print(md)
