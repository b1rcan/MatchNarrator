"""
analiz.py - Tek komutluk analiz hatti: video araligi -> olaylar.csv

    python analiz.py <video> --kurulum <kurulum_json> --aralik <bas_sn> <bit_sn> --cikti <klasor>

Adimlar (hepsi mevcut, ON KAYITLI parcalar; v2.1 olay motoru parametrelerine DOKUNULMAZ):
  1) Kare dongusu (tek okuma):
     - Oyuncu/kaleci/hakem: best.pt + BoT-SORT, extract_v2.py ayarlari (conf, imgsz 960, saha ici ayak) ve forma rengi.
     - Top adaylari: TOP_MODEL_SECIM_KURALI.md (8505f6e) - video yuksekligi >= 1000 px -> B2
       (runs/top_b/egitim_b2/weights/best.pt, sinif 0), aksi halde best.pt (sinif 3). Dilimleme extract_v2 ile ayni.
     - Homografi: saha_kalibrasyon.py mantigi (olcum22_top.Homografi kopyasi).
  2) Takim/rol: M3 (TAKIM_YONTEM_KILIDI.md). Kurulum orneklerinden M1/M2 varyantlari egitilir, taban LOO ile secilir
     (esitlikte liste sirasi). Her kutu icin karar: ayni izin +-2 sn penceresinde olasilik oylamasi + ts.oy_bol
     (degisim noktasindan bolme). Iz, M3 etiketinin degistigi yerlerden alt izlere bolunur; rol -> class_id
     (takim 0, kaleci 1, hakem 2; yanlis_tespit atilir), takim -> teams_m3.csv (--teams).
  3) Top izi: olcum23_iz.top_izi_k + Aday A (olcum23_top.A_PARAM, 471fdd8) -> top_izi.csv (--top-izi).
  4) events_v2.py --in-dir/--out-dir <klasor> --teams teams_m3.csv --top-izi top_izi.csv --m3-roller -> events.csv
     -> olaylar.csv (events.csv + takim harfleri). --m3-roller (tutarlilik duzeltmesi, ayar degil): A_kaleci -> A,
     B_kaleci -> B takimi olarak sahiplige girer; M3 hakemi sahiplik disi; K-means ve v2.1 hakem->oyuncu kurali kapali.

TEST KILIDI: aralik kilitli araliga degerse hicbir sey okunmadan durur (test_kilidi.kilit_kontrol); her kare ayrica
kare_kilitli ile denetlenir. Kurulum ornek kareleri de ayni denetimden gecer.

--anlatim: olaylar.csv'den sonra anlatim_hatti.uret (korumali spiker -> telaffuz -> Piper -> altyazili mp4) ->
<cikti>/anlatim/anlatimli.mp4. Algilama/olay adimlari --anlatim'dan ETKILENMEZ (anlatim yalniz bitmis ciktilari okur).
"""
import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cv2                                                   # noqa: E402
import numpy as np                                           # noqa: E402
import pandas as pd                                          # noqa: E402

from test_kilidi import kare_kilitli, kilit_kontrol          # noqa: E402

B2_YOL = os.path.join(HERE, "runs", "top_b", "egitim_b2", "weights", "best.pt")
B2_SHA = "a314d4a642ceeffe37adc34ebb6084ddc23a5f215dc5f8e39ae14dd257c4812e"
BEST_YOL = os.path.join(HERE, "best.pt")
BEST_SHA = "e0593b8c24434336677bcb5ce46d86974adad991749afb48546f180f8e43fa90"
YUKSEKLIK_ESIK = 1000          # TOP_MODEL_SECIM_KURALI.md
M3_PENCERE_SN = 2.0            # TAKIM_YONTEM_KILIDI.md: iz penceresi +-2 sn
ROL_SINIF = {"A_takimi": 0, "B_takimi": 0, "A_kaleci": 1, "B_kaleci": 1, "hakem": 2}
TAKIM_NO = {"A_takimi": 0, "B_takimi": 1, "A_kaleci": 0, "B_kaleci": 1}


def dosya_sha(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def top_modeli_sec(yukseklik):
    """TOP_MODEL_SECIM_KURALI.md: >= 1000 px -> B2 (sinif 0), aksi halde best.pt (sinif 3)."""
    if yukseklik >= YUKSEKLIK_ESIK:
        return dict(ad="B2", yol=B2_YOL, sinif=0, sha=B2_SHA)
    return dict(ad="best.pt", yol=BEST_YOL, sinif=3, sha=BEST_SHA)


def ayristir():
    ap = argparse.ArgumentParser(description="Video araligindan olaylar.csv (M3 takim + kurala gore top modeli + Aday A)")
    ap.add_argument("video")
    ap.add_argument("--kurulum", required=True, help="kurulum_<mac>.json (takim_kurulum.py)")
    ap.add_argument("--aralik", nargs=2, type=float, required=True, metavar=("BAS", "BIT"), help="video saniyesi [bas, bit)")
    ap.add_argument("--cikti", required=True, help="cikti klasoru (bos ya da yok olmali)")
    ap.add_argument("--uzerine", action="store_true", help="dolu cikti klasorunun ustune yaz")
    ap.add_argument("--anlatim", action="store_true", help="olaylardan sonra anlatimli altyazili mp4 uret (<cikti>/anlatim/anlatimli.mp4)")
    ap.add_argument("--anlatim-mod", choices=["korumali", "sablon"], default="korumali", help="spiker metni: korumali LLM (Ollama) ya da sablon")
    ap.add_argument("--anlatim-model", default="gemma3:4b", help="korumali modda Ollama modeli")
    ap.add_argument("--takim-adlari", default=None, help='anlatim icin "A_adi,B_adi" (vars. kurulum json takim_A/takim_B)')
    ap.add_argument("--eksik-kurulum", action="store_true",
                    help="5'ten az ornekli kurulum sinifina izin ver (takim_degerlendir.py ile ayni kural; kayda gecer)")
    a = ap.parse_args()
    if a.aralik[0] < 0 or a.aralik[1] <= a.aralik[0]:
        ap.error("--aralik: 0 <= bas < bit olmali")
    return a


# ------------------------------------------------------------------ M3
def m3_kurulum(kurulum, video):
    """Kurulum ornekleri -> ozellikler, varyant modelleri, LOO ve taban (takim_degerlendir.py ile ayni kural)."""
    import takim_siniflandirici as ts
    from takim_degerlendir import VARYANTLAR
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    hist, sigk, sinif = [], [], []
    for o in kurulum["ornekler"]:
        k = int(o["kare"])
        if kare_kilitli(video, k, fps):
            raise SystemExit(f"TEST KILIDI: kurulum ornegi kare {k} kilitli aralikta")
        cap.set(cv2.CAP_PROP_POS_FRAMES, k)
        ok, img = cap.read()
        if not ok:
            raise SystemExit(f"HATA: kurulum karesi {k} okunamadi")
        b = (o["x1"], o["y1"], o["x2"], o["y2"])
        hist.append(ts.renk_hist(ts.ust_govde(img, *b)))
        sigk.append(ts.siglip_kesit(img, *b))
        sinif.append(o["sinif"])
    cap.release()
    gom = ts.SiglipGomucu()
    X = {"M1": np.array(hist), "M2": np.hstack([gom(sigk), np.array(hist)])}
    y = np.array(sinif)
    loo = {f"{t}_{al}": round(ts.loo_dogruluk(t, al, X[t], y), 3) for t, al in VARYANTLAR}
    taban = max(VARYANTLAR, key=lambda v: loo[f"{v[0]}_{v[1]}"])          # esitlikte listedeki ilk
    model = ts.GozetimliSiniflandirici(*taban).egit(X[taban[0]], y)
    if taban[0] == "M1":
        del gom
        gom = None
        try:
            import torch
            torch.cuda.empty_cache()
        except Exception:
            pass
    say = {s: int((y == s).sum()) for s in ts.SINIFLAR}
    return dict(model=model, taban=taban, loo=loo, gom=gom, sayim=say)


def m3_kararlari(pl, P, fps):
    """pl: kutular (frame, track_id; P ile ayni sira). Her kutu icin +-2 sn iz penceresinde ts.oy_bol kararI."""
    import takim_siniflandirici as ts
    W = int(round(M3_PENCERE_SN * fps))
    etiket = np.array([ts.SINIFLAR[i] for i in P.argmax(axis=1)], dtype=object)
    karar = np.empty(len(pl), dtype=object)
    oran = np.zeros(len(pl))
    for _, idx in pl.groupby("track_id").indices.items():
        idx = idx[np.argsort(pl["frame"].to_numpy()[idx], kind="stable")]
        fr = pl["frame"].to_numpy()[idx]
        for j, i in enumerate(idx):
            lo, hi = np.searchsorted(fr, fr[j] - W, "left"), np.searchsorted(fr, fr[j] + W, "right")
            lab, o, _, _ = ts.oy_bol(etiket[idx[lo:hi]], j - lo)
            karar[i], oran[i] = lab, o
    return karar, oran


def izleri_bol(pl):
    """M3 karari degisen yerlerden izi alt izlere bol: yeni kimlik = eski*1000 + parca no."""
    pl = pl.sort_values(["track_id", "frame"]).copy()
    degisti = (pl["m3"] != pl.groupby("track_id")["m3"].shift()).astype(int)
    parca = degisti.groupby(pl["track_id"]).cumsum() - 1
    if int(parca.max()) >= 1000:
        raise SystemExit("HATA: bir izde 1000'den fazla M3 parcasi")
    pl["iz_ham"] = pl["track_id"]
    pl["track_id"] = pl["track_id"].astype(np.int64) * 1000 + parca
    return pl.sort_values(["frame", "track_id"])


# ------------------------------------------------------------------ ana akis
def main():
    a = ayristir()
    video = os.path.abspath(a.video)
    a.kurulum = os.path.abspath(a.kurulum)                  # ice aktarilan moduller chdir yapiyor
    cikti = os.path.abspath(a.cikti)
    t_bas = time.time()

    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        raise SystemExit(f"HATA: video acilamadi: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    gen, yuk = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    start_f, end_f = int(round(a.aralik[0] * fps)), min(int(round(a.aralik[1] * fps)), toplam)
    if end_f <= start_f:
        raise SystemExit("HATA: aralik video disinda")
    kilit_kontrol(video, start_f / fps, end_f / fps, "analiz.py")          # kilitliyse hicbir sey okunmadan durur
    if a.anlatim and (abs(fps - 25.0) > 1e-6 or start_f % 25 or end_f % 25):   # anlatim kosullari GPU isinden ONCE
        raise SystemExit("HATA: --anlatim 25 fps video ve tam saniye aralik ister (olay_zenginlestir/spiker_ozet sabitleri)")
    if a.anlatim and a.takim_adlari and len(a.takim_adlari.split(",")) != 2:
        raise SystemExit('HATA: --takim-adlari "A_adi,B_adi" biciminde olmali')

    if os.path.isdir(cikti) and os.listdir(cikti) and not a.uzerine:
        raise SystemExit(f"HATA: {cikti} bos degil (--uzerine ile ustune yazilir)")
    os.makedirs(cikti, exist_ok=True)

    kurulum = json.load(open(a.kurulum, encoding="utf-8"))
    from etiket_ortak import sha256 as sha_lf                               # satir sonu normalize (etiket_hash.txt)
    hash_dosya = os.path.join(HERE, "olcum_setleri", "etiket_hash.txt")
    donmus = {s.split()[1]: s.split()[0] for s in open(hash_dosya, encoding="utf-8") if s.strip()}
    kurulum_sha = sha_lf(a.kurulum)
    if os.path.basename(a.kurulum) in donmus and donmus[os.path.basename(a.kurulum)] != kurulum_sha:
        raise SystemExit(f"HATA: {os.path.basename(a.kurulum)} etiket_hash.txt ile eslesmiyor (dondurulmus kurulum degismis)")
    kv = os.path.basename(str(kurulum.get("video", ""))).lower()
    if kv != os.path.basename(video).lower():
        raise SystemExit(f"HATA: kurulum videosu ({kv}) bu video degil ({os.path.basename(video)})")

    top = top_modeli_sec(yuk)
    if dosya_sha(top["yol"]) != top["sha"]:
        raise SystemExit(f"HATA: top modeli SHA-256 tutmuyor: {top['yol']}")
    if dosya_sha(BEST_YOL) != BEST_SHA:
        raise SystemExit("HATA: best.pt SHA-256 tutmuyor")
    print(f"Video {os.path.basename(video)} {gen}x{yuk} {fps:.2f} fps | kareler [{start_f}, {end_f}) "
          f"({(end_f - start_f) / fps:.1f} sn) | top modeli: {top['ad']} (sinif {top['sinif']})", flush=True)

    # ---- 2a) M3 kurulumu (kare dongusunden once: SigLIP gerekip gerekmedigi belli olsun)
    import takim_siniflandirici as ts
    m3 = m3_kurulum(kurulum, video)
    print(f"M3 tabani {m3['taban'][0]}_{m3['taban'][1]} | LOO {m3['loo']} | kurulum {m3['sayim']}", flush=True)
    eksik = [s for s in ("A_takimi", "B_takimi", "A_kaleci", "B_kaleci", "hakem") if m3["sayim"].get(s, 0) < 5]
    if m3["sayim"].get("A_takimi", 0) == 0 or m3["sayim"].get("B_takimi", 0) == 0:
        raise SystemExit("HATA: kurulumda A/B takimi ornegi yok")
    if eksik and not a.eksik_kurulum:
        raise SystemExit(f"HATA: kurulumda 5'ten az ornekli siniflar {eksik} (bilerek: --eksik-kurulum)")
    if eksik:
        print(f"UYARI: eksik kurulumla calisiliyor: {eksik}", flush=True)
    # K3: taban yeniden hesaplaniyor (kilit kurali); degerlendirmedeki tabanla karsilastir (karar degistirmez)
    deg_taban = None
    try:
        dj = json.load(open(os.path.join(HERE, "olcum_setleri", "takim_degerlendirme.json"), encoding="utf-8"))
        deg_taban = dj["maclar"][kurulum.get("mac")]["bilgi"]["m3_taban"]
    except Exception:
        pass
    if deg_taban and deg_taban != "_".join(m3["taban"]):
        print(f"UYARI: M3 tabani degerlendirmedekinden farkli: {'_'.join(m3['taban'])} != {deg_taban} "
              f"(LOO esitlik/SigLIP sayisal farki olabilir)", flush=True)

    # ---- 1) kare dongusu
    from ultralytics import YOLO
    import olcum22_top as T
    from olcum23_aday_b_tara import slicer_kur
    EXT = T._sabitler("extract_v2.py", ["MODEL", "DEVICE", "PLAYER_CONF", "TRACKER"])
    oyuncu_model = YOLO(os.path.join(HERE, EXT["MODEL"]))
    slicer = slicer_kur(top["yol"], top["sinif"])
    hom = T.Homografi()

    pl_satir, ozl, sig_kesit, top_satir, hrows, oyuncu = [], [], [], [], [], {}
    bos_kutu = 0                                   # izleyicinin hic kutu dondurmedigi kare (Aday A: "oyuncusuz")
    sig_vek = []
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_f)
    t0 = time.time()
    for f in range(start_f, end_f):
        if kare_kilitli(video, f, fps):
            raise SystemExit(f"TEST KILIDI: kare {f}")
        ok, img = cap.read()
        if not ok:
            end_f = f
            break
        field = T.field_mask(img)
        r = oyuncu_model.track(img, persist=True, classes=[0, 1, 2], conf=EXT["PLAYER_CONF"], imgsz=960,
                               tracker=EXT["TRACKER"], device=EXT["DEVICE"], verbose=False)[0]
        kutu = []
        if r.boxes.id is not None:
            for tid, cls, conf, xyxy in zip(r.boxes.id.int().tolist(), r.boxes.cls.int().tolist(),
                                            r.boxes.conf.tolist(), r.boxes.xyxy.tolist()):
                x1, y1, x2, y2 = map(int, xyxy)
                kutu.append([x1, y1, x2, y2, conf, cls])
                if not T.inside_field(field, (x1 + x2) / 2, y2):
                    continue
                pl_satir.append([f, tid, cls, x1, y1, x2, y2, round(conf, 3), *ts.jersey_color(img, x1, y1, x2, y2)])
                ozl.append(ts.renk_hist(ts.ust_govde(img, x1, y1, x2, y2)))
                if m3["taban"][0] == "M2":
                    sig_kesit.append(ts.siglip_kesit(img, x1, y1, x2, y2))
        oyuncu[f] = np.array(kutu, np.float64).reshape(-1, 6)
        bos_kutu += int(not kutu)
        if len(sig_kesit) >= 512:
            sig_vek.append(m3["gom"](sig_kesit))
            sig_kesit = []
        balls = slicer(img)
        for xyxy, conf in zip(balls.xyxy, balls.confidence):
            bx, by = (xyxy[0] + xyxy[2]) / 2, (xyxy[1] + xyxy[3]) / 2
            if T.inside_field(field, bx, by):
                top_satir.append([f, *[round(float(v), 1) for v in xyxy], round(float(conf), 3)])
        durum, H = hom.kare(f, img)
        hrows.append((f, durum, H.ravel().tolist() if H is not None else [np.nan] * 9))
        n = f - start_f + 1
        if n % 250 == 0:
            hz = n / (time.time() - t0)
            print(f"  {n}/{end_f - start_f} kare | {hz:.1f} kare/sn | kalan ~{(end_f - start_f - n) / hz / 60:.1f} dk",
                  flush=True)
    cap.release()
    if sig_kesit:
        sig_vek.append(m3["gom"](sig_kesit))
    sure_kare = time.time() - t0

    pl_ham = pd.DataFrame(pl_satir, columns=["frame", "track_id", "class_id", "x1", "y1", "x2", "y2", "conf", "L", "A", "B"])
    pl_ham.to_csv(os.path.join(cikti, "players_ham.csv"), index=False)
    cands = pd.DataFrame(top_satir, columns=["frame", "x1", "y1", "x2", "y2", "conf"])
    cands.to_csv(os.path.join(cikti, "ball_candidates.csv"), index=False)
    hdf = pd.DataFrame([[f, d, *h] for f, d, h in hrows], columns=["frame", "durum"] + [f"h{i}" for i in range(9)])
    hdf.to_csv(os.path.join(cikti, "homography.csv"), index=False)
    json.dump({"video": video, "tracker": EXT["TRACKER"], "fps": fps, "start_frame": start_f, "end_frame": end_f,
               "width": gen, "height": yuk}, open(os.path.join(cikti, "meta.json"), "w"), indent=2)

    # ---- 2b) M3 kararlari -> players.csv (bolunmus izler, rol sinifi) + teams_m3.csv
    if not ozl:
        raise SystemExit("HATA: aralikta saha ici oyuncu kutusu yok; olay uretilemez")
    X = np.array(ozl)
    if m3["taban"][0] == "M2":
        X = np.hstack([np.vstack(sig_vek), X])
    P = m3["model"].olasilik(X)
    karar, oran = m3_kararlari(pl_ham, P, fps)
    pl = pl_ham.copy()
    pl["m3"], pl["m3_oy"] = karar, np.round(oran, 3)
    pl = izleri_bol(pl)
    atilan = int((pl["m3"] == "yanlis_tespit").sum())
    pl = pl[pl["m3"] != "yanlis_tespit"].copy()
    pl["class_id"] = pl["m3"].map(ROL_SINIF).astype(int)
    pl[["frame", "track_id", "class_id", "x1", "y1", "x2", "y2", "conf", "L", "A", "B"]].to_csv(
        os.path.join(cikti, "players.csv"), index=False)
    izler = pl.groupby("track_id").agg(iz_ham=("iz_ham", "first"), m3=("m3", "first"), n=("frame", "size"),
                                       ilk=("frame", "min"), son=("frame", "max")).reset_index()
    izler.to_csv(os.path.join(cikti, "izler_m3.csv"), index=False)
    tk = izler[izler["m3"].isin(TAKIM_NO)].copy()
    tk["team"] = tk["m3"].map(TAKIM_NO)
    tk["rol"] = np.where(tk["m3"].str.endswith("kaleci"), "gk", "oyuncu")
    tk[["track_id", "team", "rol", "m3"]].to_csv(os.path.join(cikti, "teams_m3.csv"), index=False)

    # ---- 3) top izi + Aday A
    from olcum23_iz import top_izi_k
    from olcum23_top import a_param
    A = a_param(yuk)
    frames = np.arange(start_f, end_f)
    ball, _, _ = top_izi_k(cands, T.homo_dict(hrows), frames, fps, A=A, oyuncu=oyuncu)
    ti = ball[ball["detected"].astype(bool)][["bx", "by"]].reset_index()
    ti.to_csv(os.path.join(cikti, "top_izi.csv"), index=False, float_format="%.17g")

    # ---- 4) olay motoru (v2.1, parametreler degismez)
    komut = [sys.executable, os.path.join(HERE, "events_v2.py"), "--in-dir", cikti, "--out-dir", cikti,
             "--teams", os.path.join(cikti, "teams_m3.csv"), "--top-izi", os.path.join(cikti, "top_izi.csv"), "--m3-roller"]
    log = subprocess.run(komut, capture_output=True, text=True, encoding="utf-8", errors="replace")
    open(os.path.join(cikti, "events_v2_log.txt"), "w", encoding="utf-8").write(log.stdout + log.stderr)
    if log.returncode != 0:
        raise SystemExit(f"HATA: events_v2.py cikis kodu {log.returncode} (bkz. events_v2_log.txt)")
    # --m3-roller denetimi: M3'un hakem dedigi hicbir iz oyuncuya donmemeli; teams.csv yalniz M3 takimlarini tasimali
    # (kaleciler dahil, A=0/B=1).
    fx = pd.read_csv(os.path.join(cikti, "players_fixed.csv"), usecols=["track_id", "class_id"]).groupby("track_id")["class_id"].first()
    m3_hakem = set(izler.loc[izler["m3"] == "hakem", "track_id"])
    hakem_oyuncu = sorted(int(t) for t in m3_hakem if fx.get(t) in (0, 1))
    if hakem_oyuncu:
        raise SystemExit(f"HATA: --m3-roller altinda M3 hakemi {len(hakem_oyuncu)} iz oyuncu sinifinda: {hakem_oyuncu[:10]}")
    tcsv = pd.read_csv(os.path.join(cikti, "teams.csv")).set_index("track_id")["team"]
    m3_takim = tk.set_index("track_id")["team"]
    uyumsuz = [int(t) for t, v in tcsv.items() if m3_takim.get(t) != v]
    if uyumsuz:
        raise SystemExit(f"HATA: teams.csv M3 takimlariyla uyusmuyor: {uyumsuz[:10]}")
    ev = pd.read_csv(os.path.join(cikti, "events.csv"))
    takim = pd.read_csv(os.path.join(cikti, "teams.csv")).set_index("track_id")["team"].to_dict()
    harf = lambda t: {0: "A", 1: "B"}.get(takim.get(t), "")                          # noqa: E731
    ev["kimden_takim"] = ev["kimden"].map(harf)
    ev["kime_takim"] = ev["kime"].map(harf)
    ev.to_csv(os.path.join(cikti, "olaylar.csv"), index=False)

    bilgi = dict(
        tarih=datetime.datetime.now().isoformat(timespec="seconds"), video=video, video_boyut=os.path.getsize(video),
        cozunurluk=[gen, yuk], fps=fps, aralik_sn=[start_f / fps, end_f / fps], kareler=[start_f, end_f],
        top_modeli=dict(top, kural="TOP_MODEL_SECIM_KURALI.md", esik_px=YUKSEKLIK_ESIK), A=A,
        m3=dict(taban="_".join(m3["taban"]), loo=m3["loo"], kurulum=os.path.abspath(a.kurulum),
                kurulum_sha256_lf=kurulum_sha, kurulum_donmus=os.path.basename(a.kurulum) in donmus, kurulum_sayim=m3["sayim"], eksik_sinif=eksik,
                pencere_sn=M3_PENCERE_SN, ham_iz=int(pl_ham["track_id"].nunique()), bolunmus_iz=int(len(izler)),
                yanlis_tespit_atilan_kutu=atilan),
        top_aday=int(len(cands)), top_secilen_kare=int(len(ti)), olay=int(len(ev)),
        olay_tip={k: int(v) for k, v in ev["tip"].value_counts().items()},
        sure_sn=dict(kare_dongusu=round(sure_kare, 1), toplam=round(time.time() - t_bas, 1)),
        bos_kutu_kare=bos_kutu, m3_taban_degerlendirme=deg_taban, eksik_kurulum_izinli=bool(a.eksik_kurulum),
        m3_hakem_oyuncuya_cevrilen_iz=hakem_oyuncu, events_v2_m3_roller=True,
        takimli_kaleci_iz=int((tk["rol"] == "gk").sum()),
        kod_sha256={ad: dosya_sha(os.path.join(HERE, ad)) for ad in ("analiz.py", "events_v2.py", "olcum23_iz.py",
                                                                    "olcum23_top.py", "takim_siniflandirici.py")},
        git=subprocess.run(["git", "-C", HERE, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
        git_kirli=subprocess.run(["git", "-C", HERE, "status", "--porcelain", "--untracked-files=no"],
                                 capture_output=True, text=True).stdout.splitlines())
    json.dump(bilgi, open(os.path.join(cikti, "analiz_bilgi.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"BITTI: {os.path.join(cikti, 'olaylar.csv')} | {len(ev)} olay {bilgi['olay_tip']} | "
          f"{bilgi['sure_sn']['toplam'] / 60:.1f} dk", flush=True)
    if a.anlatim:
        import anlatim_hatti
        anlatim_hatti.uret(cikti, a.anlatim_mod, a.anlatim_model, a.takim_adlari, uzerine=a.uzerine)


if __name__ == "__main__":
    main()
