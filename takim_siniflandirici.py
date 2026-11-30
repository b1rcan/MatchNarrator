"""
takim_siniflandirici.py - Takim/rol atamasi icin aday siniflandiricilar (M0-M4).

Siniflar (takim_etiket.py ile ayni kodlar):
  A_takimi, B_takimi, A_kaleci, B_kaleci, hakem, yanlis_tespit   (belirsiz degerlendirmeye girmez)

  M0 = mevcut sistem: forma rengi (Lab, extract_v2.jersey_color) + iz duzeyi K-means(2) + events_v2 hakem kurali.
       Kaleci ve hakem takimsizdir: M0 cikisi {A_takimi, B_takimi, kaleci_takimsiz, hakem}.
       Kume -> A/B adlandirmasi kurulum orneklerinin ortalama rengine gore yapilir (yalniz isimlendirme).
  M1 = gozetimli: ust govde kesitinin cim maskeli Lab renk histogrami (8x8x8, Hellinger/karekok)
       + kNN (k=3, uzaklik agirlikli) veya lojistik regresyon; egitim = kurulum ornekleri.
  M2 = M1, ozellik = [SigLIP gommesi (L2) , renk histogrami (L2)] birlikte.
  M3 = M1/M2 varyantlarindan kurulum uzerinde birini-disarida-birak (LOO) dogrulugu en yuksek olan
       + iz boyunca cogunluk oyu; oy orani < 0.8 ise iz degisim noktasindan (ozyinelemeli) bolunur ve
       hedef karenin bulundugu parcanin cogunlugu alinir.
  M4 = M3 + kaleci konum ipucu: hedef karede homografi guvenilirse (cizgi kapsamasi >= 0.6) ve ayak
       noktasi ceza sahasi (+2 m pay) disindaysa kaleci olasiliklari 0.1 ile carpilir; ceza sahasi
       icindeyse yalniz o kaleye ait takimin kalecisine izin verilir (kale tarafi kurulumdaki kalecilerden).
       Oy, M3'un bulduğu ayni iz parcasi uzerinde yeniden yapilir.

Bu modul yalnizca fonksiyon icerir; veri okumaz ve kendi basina calistirilmaz.
"""
import numpy as np
import cv2

SINIFLAR = ["A_takimi", "B_takimi", "A_kaleci", "B_kaleci", "hakem", "yanlis_tespit"]
KOD = {1: "A_takimi", 2: "B_takimi", 3: "A_kaleci", 4: "B_kaleci", 5: "hakem", 6: "yanlis_tespit", 7: "belirsiz"}
ROL = {"A_takimi": "A", "B_takimi": "B", "A_kaleci": "kaleci", "B_kaleci": "kaleci", "kaleci_takimsiz": "kaleci",
       "hakem": "hakem", "yanlis_tespit": "yanlis_tespit"}

# ---- M3 / M4 parametreleri (yeni yontem parametreleri; v2.1 esiklerine dokunmaz) ----
OY_ESIK = 0.8          # iz oy orani bunun altindaysa iz bolunur
MIN_PARCA = 5          # bolmede parca en az bu kadar kare
KALECI_DIS_CARPAN = 0.1
CEZA_PAYI_CM = 200
KAPSAMA_GUVEN = 0.6    # M4: homografi bu cizgi kapsamasinin altindaysa ipucu kullanilmaz (OLCUM_21a: kose acisi)

# ---- events_v2.py (v2.1) sabitleri, M0 icin birebir ----
REF_KEEP_RATIO = 0.90
MAX_REF_CONCURRENT = 1.5


# ======================= ozellikler =======================
def jersey_color(frame, x1, y1, x2, y2):
    """extract_v2.py ile birebir: govde bolgesinin (cim atilmis) ortalama Lab rengi."""
    w, h = x2 - x1, y2 - y1
    cx1, cx2 = int(x1 + 0.25 * w), int(x1 + 0.75 * w)
    cy1, cy2 = int(y1 + 0.15 * h), int(y1 + 0.50 * h)
    crop = frame[max(cy1, 0):max(cy2, 0), max(cx1, 0):max(cx2, 0)]
    if crop.size == 0:
        return (np.nan, np.nan, np.nan)
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV).reshape(-1, 3)
    lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB).reshape(-1, 3)
    grass = (hsv[:, 0] > 30) & (hsv[:, 0] < 90) & (hsv[:, 1] > 40)
    pixels = lab[~grass] if (~grass).sum() >= 10 else lab
    return tuple(round(float(v), 1) for v in pixels.mean(axis=0))


def ust_govde(frame, x1, y1, x2, y2):
    """Ust govde kesiti (jersey_color ile ayni bolge: genislik %25-75, yukseklik %15-50)."""
    w, h = x2 - x1, y2 - y1
    H, W = frame.shape[:2]
    cx1, cx2 = max(int(x1 + 0.25 * w), 0), min(int(x1 + 0.75 * w), W)
    cy1, cy2 = max(int(y1 + 0.15 * h), 0), min(int(y1 + 0.50 * h), H)
    if cx2 - cx1 < 2 or cy2 - cy1 < 2:
        cx1, cx2, cy1, cy2 = max(int(x1), 0), min(int(x2), W), max(int(y1), 0), min(int(y2), H)
    return frame[cy1:cy2, cx1:cx2]


def siglip_kesit(frame, x1, y1, x2, y2, ust_oran=0.60):
    """takim_siglip.py ile ayni: kutunun ust %60'i (RGB)."""
    H, W = frame.shape[:2]
    xa, xb = max(int(x1), 0), min(int(x2), W)
    ya, yb = max(int(y1), 0), min(int(y1 + (y2 - y1) * ust_oran), H)
    if xb - xa < 4 or yb - ya < 4:
        return None
    return cv2.cvtColor(frame[ya:yb, xa:xb], cv2.COLOR_BGR2RGB)


def renk_hist(crop, bins=8):
    """Cim maskeli Lab 3B histogram (bins^3), toplam 1'e normalize, karekok (Hellinger) -> L2 norm 1."""
    n = bins ** 3
    if crop is None or crop.size == 0:
        return np.full(n, 1 / np.sqrt(n), np.float32)
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV).reshape(-1, 3)
    lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB).reshape(-1, 3)
    grass = (hsv[:, 0] > 30) & (hsv[:, 0] < 90) & (hsv[:, 1] > 40)
    px = lab[~grass] if (~grass).sum() >= 10 else lab
    q = (px.astype(np.int32) * bins) // 256
    idx = q[:, 0] * bins * bins + q[:, 1] * bins + q[:, 2]
    h = np.bincount(idx, minlength=n).astype(np.float32)
    h /= max(h.sum(), 1)
    return np.sqrt(h)


class SiglipGomucu:
    """google/siglip-base-patch16-224, ortalama last_hidden_state (takim_siglip.py ile ayni), L2 normalize."""

    def __init__(self):
        import torch
        from transformers import AutoImageProcessor, SiglipVisionModel
        self.torch = torch
        self.dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.proc = AutoImageProcessor.from_pretrained("google/siglip-base-patch16-224")
        self.model = SiglipVisionModel.from_pretrained("google/siglip-base-patch16-224").to(self.dev).eval()
        if self.dev == "cuda":
            self.model = self.model.half()

    def __call__(self, rgb_kesitler, batch=128):
        out = np.zeros((len(rgb_kesitler), 768), np.float32)
        gecerli = [i for i, c in enumerate(rgb_kesitler) if c is not None]
        with self.torch.no_grad():
            for b in range(0, len(gecerli), batch):
                ids = gecerli[b:b + batch]
                px = self.proc(images=[rgb_kesitler[i] for i in ids], return_tensors="pt")["pixel_values"].to(self.dev)
                if self.dev == "cuda":
                    px = px.half()
                e = self.model(pixel_values=px).last_hidden_state.mean(dim=1).float().cpu().numpy()
                out[ids] = e
        nrm = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.maximum(nrm, 1e-8)


def ozellik(tur, hist, sig=None):
    """tur: 'M1' -> hist ; 'M2' -> [sig, hist] (her blok L2 norm 1)."""
    if tur == "M1":
        return hist
    return np.hstack([sig, hist])


# ======================= M1 / M2 =======================
def yeni_model(algo):
    if algo == "knn":
        from sklearn.neighbors import KNeighborsClassifier
        return KNeighborsClassifier(n_neighbors=3, weights="distance")
    from sklearn.linear_model import LogisticRegression
    return LogisticRegression(C=10.0, max_iter=5000)


class GozetimliSiniflandirici:
    """M1/M2 varyanti: tur in {'M1','M2'}, algo in {'knn','lr'}."""

    def __init__(self, tur, algo):
        self.tur, self.algo, self.ad = tur, algo, f"{tur}_{algo}"

    def egit(self, X, y):
        self.m = yeni_model(self.algo).fit(X, y)
        self.siniflar = list(self.m.classes_)
        return self

    def olasilik(self, X):
        """(n, len(SINIFLAR)) olasilik; kurulumda olmayan sinif = 0."""
        p = self.m.predict_proba(X)
        out = np.zeros((len(X), len(SINIFLAR)), np.float32)
        for j, s in enumerate(self.siniflar):
            out[:, SINIFLAR.index(s)] = p[:, j]
        return out

    def tahmin(self, X):
        return [SINIFLAR[i] for i in self.olasilik(X).argmax(axis=1)]


def loo_dogruluk(tur, algo, X, y):
    """Kurulum ornekleri uzerinde birini-disarida-birak dogrulugu (M3 tabanini secmek icin; GT kullanmaz)."""
    y = np.asarray(y)
    dogru = 0
    for i in range(len(y)):
        m = np.ones(len(y), bool)
        m[i] = False
        if len(set(y[m])) < 2:
            continue
        c = GozetimliSiniflandirici(tur, algo).egit(X[m], y[m])
        dogru += int(c.tahmin(X[i:i + 1])[0] == y[i])
    return dogru / len(y)


# ======================= M3: iz oyu + degisim noktasi =======================
def _cogunluk(etiketler):
    v, c = np.unique(etiketler, return_counts=True)
    j = int(c.argmax())
    return v[j], c[j] / len(etiketler)


def oy_bol(etiketler, hedef, esik=OY_ESIK, min_parca=MIN_PARCA):
    """Kare sirali etiket dizisi ve hedef indeks -> (etiket, oy_orani, (bas, bit), bolme_sayisi).
    Oy orani < esik oldukca dizi, iki parcanin cogunluk toplamini en buyuk yapan noktadan bolunur;
    hedef indeksin bulundugu parca ile devam edilir."""
    etiketler = np.asarray(etiketler)
    bas, bit, n_bol = 0, len(etiketler), 0
    lab, oran = _cogunluk(etiketler[bas:bit])
    while oran < esik and (bit - bas) >= 2 * min_parca:
        seg = etiketler[bas:bit]
        en_iyi, nokta = -1, None
        for p in range(min_parca, len(seg) - min_parca + 1):
            sk = _cogunluk(seg[:p])[1] * p + _cogunluk(seg[p:])[1] * (len(seg) - p)
            if sk > en_iyi:
                en_iyi, nokta = sk, p
        if nokta is None:
            break
        if hedef - bas < nokta:
            bit = bas + nokta
        else:
            bas = bas + nokta
        n_bol += 1
        lab, oran = _cogunluk(etiketler[bas:bit])
    return str(lab), float(oran), (bas, bit), n_bol


def m3_karar(olasiliklar, hedef):
    """olasiliklar: (n, C) iz boyunca kare sirali; hedef: GT karesinin iz icindeki indeksi."""
    etiketler = [SINIFLAR[i] for i in np.asarray(olasiliklar).argmax(axis=1)]
    return oy_bol(etiketler, hedef)


# ======================= M4: kaleci konum ipucu =======================
def ceza_sahasi_tarafi(H, x, y):
    """Goruntu noktasi (ayak) -> 'sol' / 'sag' ceza sahasi (+pay) icinde mi? Disinda: None."""
    from saha_geometri import L, W, PB_L, PB_W
    p = cv2.perspectiveTransform(np.array([[[x, y]]], np.float32), H.astype(np.float64)).reshape(2)
    px, py = float(p[0]), float(p[1])
    y_ic = (W - PB_W) / 2 - CEZA_PAYI_CM <= py <= (W + PB_W) / 2 + CEZA_PAYI_CM
    if y_ic and -CEZA_PAYI_CM <= px <= PB_L + CEZA_PAYI_CM:
        return "sol"
    if y_ic and L - PB_L - CEZA_PAYI_CM <= px <= L + CEZA_PAYI_CM:
        return "sag"
    return None


def saha_yari(H, x, y):
    from saha_geometri import L
    p = cv2.perspectiveTransform(np.array([[[x, y]]], np.float32), H.astype(np.float64)).reshape(2)
    return "sol" if p[0] < L / 2 else "sag"


def m4_carpan(taraf, kaleci_tarafi):
    """taraf: ayagin ceza sahasi ('sol'/'sag'/None). kaleci_tarafi: {'A_kaleci': 'sol', ...} (eksik olabilir).
    Donus: SINIFLAR uzunlugunda carpan vektoru."""
    c = np.ones(len(SINIFLAR), np.float32)
    ia, ib = SINIFLAR.index("A_kaleci"), SINIFLAR.index("B_kaleci")
    if taraf is None:
        c[ia] = c[ib] = KALECI_DIS_CARPAN
    else:
        for s, i in (("A_kaleci", ia), ("B_kaleci", ib)):
            if s in kaleci_tarafi and kaleci_tarafi[s] != taraf:
                c[i] = KALECI_DIS_CARPAN
    return c


def m4_karar(olasiliklar, parca, carpan):
    """M3'un parcasi uzerinde, carpani uygulanmis kare olasiliklariyla yeniden cogunluk oyu."""
    p = np.asarray(olasiliklar)[parca[0]:parca[1]] * carpan[None, :]
    etiketler = [SINIFLAR[i] for i in p.argmax(axis=1)]
    lab, oran = _cogunluk(np.asarray(etiketler))
    return str(lab), float(oran)


# ======================= tek kare homografi (saha_kalibrasyon.py kapilari) =======================
KP_CONF, MIN_POINTS, MAX_ERR_M, MIN_SPREAD, MIN_COVERAGE = 0.5, 4, 2.0, 0.08, 0.25


def tek_kare_homografi(saha_model, frame, device=0, incelt=True):
    """saha_kalibrasyon.py'deki kapilar + cizgi inceltmesi (onceki kare yok). Donus: (H veya None, kapsama).
    incelt=False: yalniz anahtar nokta homografisi (hizli; kapsama NaN) - yalnizca siralama ipucu icin."""
    from saha_geometri import VERTICES
    from saha_cizgi import line_mask, coverage, refine
    r = saha_model(frame, verbose=False, device=device)[0]
    H = None
    if r.keypoints is not None and r.keypoints.conf is not None and len(r.keypoints.xy):
        xy = r.keypoints.xy[0].cpu().numpy()
        conf = r.keypoints.conf[0].cpu().numpy()
        good = (conf > KP_CONF) & (xy[:, 0] > 1) & (xy[:, 1] > 1)
        if good.sum() >= MIN_POINTS:
            tgt = VERTICES[good]
            sv = np.linalg.svd(tgt - tgt.mean(axis=0), compute_uv=False)
            if sv[1] / max(sv[0], 1e-6) >= MIN_SPREAD:
                Hc, _ = cv2.findHomography(xy[good], tgt, cv2.RANSAC, 100.0)
                if Hc is not None:
                    proj = cv2.perspectiveTransform(xy[good].reshape(-1, 1, 2), Hc).reshape(-1, 2)
                    if float(np.mean(np.linalg.norm(proj - tgt, axis=1))) / 100 <= MAX_ERR_M:
                        H = Hc / Hc[2, 2]
    if H is None:
        return None, 0.0
    if not incelt:
        return H, float("nan")
    lines = line_mask(frame)
    Hr, c0, c1, _ = refine(frame, H, lines=lines)
    if c1 >= MIN_COVERAGE:
        return Hr, float(c1)
    return H, float(coverage(*lines, H))


# ======================= M0: mevcut sistem (events_v2 takim bolumu birebir) =======================
def m0_iz_kararlari(players, kurulum_renk):
    """players: DataFrame [iz, kare_anahtari, class_id, L, A, B] (iz = (pencere, track_id) gibi benzersiz anahtar).
    kurulum_renk: {'A_takimi': (L,A,B), 'B_takimi': (L,A,B)} kume adlandirmasi icin.
    Donus: (iz -> M0 etiketi, bilgi sozlugu). events_v2.py 285-360. satirlarinin mantigi."""
    import pandas as pd
    cv2.setRNGSeed(0)                       # events_v2 tohum vermiyor; tekrarlanabilirlik icin sabitlendi
    players = players.dropna(subset=["L", "A", "B"]).copy()
    trk = players.groupby("iz").agg(
        cls=("class_id", lambda s: s.mode().iloc[0]),
        ref_ratio=("class_id", lambda s: float((s == 2).mean())),
        n=("kare_anahtari", "size"), L=("L", "median"), A=("A", "median"), B=("B", "median"))
    fit = trk[(trk["cls"] == 0) & (trk["n"] >= 25)]
    if len(fit) < 4:
        fit = trk[trk["cls"] == 0]
    bilgi = {"iz": len(trk), "fit_iz": len(fit)}
    if len(fit) < 2:
        return {}, bilgi
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.1)
    _, labels, centers = cv2.kmeans(fit[["L", "A", "B"]].to_numpy(np.float32), 2, None,
                                    criteria, 10, cv2.KMEANS_PP_CENTERS)
    dist = np.linalg.norm(trk[["L", "A", "B"]].to_numpy()[:, None, :] - centers[None, :, :], axis=2)
    trk["team"] = dist.argmin(axis=1)
    trk["team_dist"] = dist.min(axis=1)
    own = np.linalg.norm(fit[["L", "A", "B"]].to_numpy() - centers[labels.ravel()], axis=1)
    thr = float(np.percentile(own, 90))
    ref_like_player = ((trk["cls"] == 2) & (trk["team_dist"] <= thr) & (trk["ref_ratio"] < REF_KEEP_RATIO))
    cand = trk[(trk["cls"] == 2) & (trk["team_dist"] <= thr)]
    ref_rows = players[players["iz"].isin(cand.index)].copy()
    ref_rows["cand_team"] = ref_rows["iz"].map(cand["team"])
    for t in (0, 1):
        per_frame = ref_rows[ref_rows["cand_team"] == t].groupby("kare_anahtari")["iz"].nunique()
        concurrent = float(per_frame.mean()) if len(per_frame) else 0.0
        if concurrent > MAX_REF_CONCURRENT:
            ref_like_player |= (trk["cls"] == 2) & (trk["team_dist"] <= thr) & (trk["team"] == t)
        bilgi[f"ayni_anda_hakem_kume{t}"] = round(concurrent, 2)
    bilgi["hakemden_oyuncuya"] = int(ref_like_player.sum())
    trk.loc[ref_like_player, "cls"] = 0
    # kume -> A/B adlandirmasi (kurulum orneklerinin ortalama renklerine en yakin eslesme)
    ka, kb = np.asarray(kurulum_renk["A_takimi"], float), np.asarray(kurulum_renk["B_takimi"], float)
    d_duz = np.linalg.norm(centers[0] - ka) + np.linalg.norm(centers[1] - kb)
    d_ters = np.linalg.norm(centers[1] - ka) + np.linalg.norm(centers[0] - kb)
    ad = {0: "A_takimi", 1: "B_takimi"} if d_duz <= d_ters else {0: "B_takimi", 1: "A_takimi"}
    bilgi["kume_merkezleri"] = {ad[i]: [round(float(v), 1) for v in centers[i]] for i in (0, 1)}
    karar = {}
    for iz, row in trk.iterrows():
        c = int(row["cls"])
        karar[iz] = ad[int(row["team"])] if c == 0 else ("kaleci_takimsiz" if c == 1 else "hakem")
    bilgi["_merkezler"], bilgi["_ad"] = centers, ad
    return karar, bilgi


def m0_tek_kutu(det_sinif, renk, bilgi):
    """Ize eslesmeyen kutu: dedektor sinifi + en yakin kume merkezi (hakem kurali iz gerektirdigi icin uygulanmaz)."""
    if det_sinif == 1:
        return "kaleci_takimsiz"
    if det_sinif == 2:
        return "hakem"
    if "_merkezler" not in bilgi or np.any(np.isnan(np.asarray(renk, float))):
        return "tahmin_yok"
    d = np.linalg.norm(bilgi["_merkezler"] - np.asarray(renk, float)[None, :], axis=1)
    return bilgi["_ad"][int(d.argmin())]
