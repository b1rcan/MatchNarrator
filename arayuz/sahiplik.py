"""Topa sahip olma hesabi (saf fonksiyonlar; Streamlit'e bagli degil).

Girdi: analiz.py cikti klasoru
  - meta.json      : fps, start_frame, end_frame (kareler [start_frame, end_frame), bitis HARIC)
  - possession.csv : frame,track_id  -> o karede topa sahip iz; satiri OLMAYAN kare = sahipsiz
  - teams.csv      : track_id,team   -> 0 = A, 1 = B (yoksa teams_m3.csv ayni sutunlarla)

Tanim (ekranda da yazilir):
  - Toplam kare = end_frame - start_frame.
  - A karesi = possession.csv'de o karenin izi teams.csv'de 0 (A) takiminda.  B karesi ayni, 1 (B).
  - Sahipsiz kare = possession.csv'de satiri olmayan kare (top kimsede degil, top gorulmedi, havada, vb.).
  - Takimsiz kare = satiri var ama izin takimi teams.csv'de yok (pratikte 0; ayri sayilir, gizlenmez).
  - "Sahipli karelerde pay": A / (A + B) ve B / (A + B)  -> toplam 100 (sahipsiz ve takimsiz DISARIDA).
  - "Tum karelerde pay": A, B, sahipsiz, takimsiz / toplam kare -> toplam 100.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

TAKIM_NO = {0: "A", 1: "B"}
ETIKET_KOD = {"A": 0, "B": 1, "sahipsiz": -1, "takimsiz": -2}


def klasor_oku(klasor):
    """(veri, hata). veri = {"meta", "possession", "teams", "teams_kaynak"}; hata durumunda veri None."""
    klasor = Path(klasor)
    if not klasor.is_dir():
        return None, f"Klasor bulunamadi: {klasor}"
    try:
        meta = json.loads((klasor / "meta.json").read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return None, "meta.json yok (analiz.py cikti klasoru degil ya da analiz bitmemis)."
    except Exception as e:
        return None, f"meta.json okunamadi: {e}"
    for k in ("fps", "start_frame", "end_frame"):
        if k not in meta:
            return None, f"meta.json icinde '{k}' alani yok."
    if not (klasor / "possession.csv").exists():
        return None, "possession.csv yok."
    teams_yol = klasor / "teams.csv"
    if not teams_yol.exists():
        teams_yol = klasor / "teams_m3.csv"
    if not teams_yol.exists():
        return None, "teams.csv / teams_m3.csv yok (iz -> takim eslemesi gerekli)."
    try:
        pos = pd.read_csv(klasor / "possession.csv")
        tm = pd.read_csv(teams_yol)
    except Exception as e:
        return None, f"CSV okunamadi: {e}"
    for ad, df, sut in (("possession.csv", pos, ("frame", "track_id")), (teams_yol.name, tm, ("track_id", "team"))):
        eksik = [s for s in sut if s not in df.columns]
        if eksik:
            return None, f"{ad} icinde sutun yok: {eksik}"
    return {"meta": meta, "possession": pos, "teams": tm, "teams_kaynak": teams_yol.name}, None


def kare_etiketleri(possession, teams, start_frame, end_frame):
    """Her kare icin etiket kodu dizisi (uzunluk end-start): 0 A, 1 B, -1 sahipsiz, -2 takimsiz.
    Ikinci donus: aralik disinda kalan possession satiri sayisi (tutarlilik denetimi icin)."""
    start_frame, end_frame = int(start_frame), int(end_frame)
    n = max(0, end_frame - start_frame)
    etiket = np.full(n, ETIKET_KOD["sahipsiz"], dtype=np.int8)
    takim = dict(zip(teams["track_id"].astype(int), teams["team"].astype(int)))
    pos = possession.drop_duplicates("frame", keep="first")
    fr = pos["frame"].astype(int).to_numpy()
    tid = pos["track_id"].astype(int).to_numpy()
    icerde = (fr >= start_frame) & (fr < end_frame)
    disarida = int((~icerde).sum())
    for f, t in zip(fr[icerde], tid[icerde]):
        tk = takim.get(int(t))
        etiket[f - start_frame] = tk if tk in TAKIM_NO else ETIKET_KOD["takimsiz"]
    return etiket, disarida


def sahiplik_ozeti(possession, teams, start_frame, end_frame):
    """Kare sayilari ve yuzdeler (sozluk). Yuzdeler 0-100, iki ondalik yuvarlamadan ONCEKI ham degerler."""
    etiket, disarida = kare_etiketleri(possession, teams, start_frame, end_frame)
    toplam = int(len(etiket))
    a = int((etiket == 0).sum())
    b = int((etiket == 1).sum())
    sahipsiz = int((etiket == ETIKET_KOD["sahipsiz"]).sum())
    takimsiz = int((etiket == ETIKET_KOD["takimsiz"]).sum())
    sahipli = a + b
    tum = {k: (100.0 * v / toplam if toplam else 0.0)
           for k, v in (("A", a), ("B", b), ("sahipsiz", sahipsiz), ("takimsiz", takimsiz))}
    pay = ({"A": 100.0 * a / sahipli, "B": 100.0 * b / sahipli} if sahipli else {"A": None, "B": None})
    return {
        "toplam_kare": toplam, "A_kare": a, "B_kare": b, "sahipsiz_kare": sahipsiz, "takimsiz_kare": takimsiz,
        "sahipli_kare": sahipli, "aralik_disi_satir": disarida,
        "possession_satir": int(len(possession)), "yinelenen_kare": int(possession["frame"].duplicated().sum()),
        "yuzde_tum": tum, "yuzde_sahipli": pay,
    }


def zaman_serisi(possession, teams, start_frame, end_frame, fps, pencere_sn=30.0, adim_sn=1.0):
    """Kayan pencerede (merkezli, pencere_sn genisliginde, adim_sn aralikla) A/B orani.
    Sutunlar: t_sn (video saniyesi, pencere merkezi), A_pay, B_pay (sahipli karelerde %, sahipli kare yoksa NaN),
    sahipli_oran (penceredeki karelerin % kaci sahipli), pencere_kare (pencerenin aralik icindeki kare sayisi)."""
    etiket, _ = kare_etiketleri(possession, teams, start_frame, end_frame)
    n = len(etiket)
    fps = float(fps)
    if n == 0 or fps <= 0:
        return pd.DataFrame(columns=["t_sn", "A_pay", "B_pay", "sahipli_oran", "pencere_kare"])
    ca = np.concatenate([[0], np.cumsum(etiket == 0)])
    cb = np.concatenate([[0], np.cumsum(etiket == 1)])
    yari = max(1, int(round(pencere_sn * fps / 2)))
    adim = max(1, int(round(adim_sn * fps)))
    merkez = np.arange(0, n, adim)
    if merkez[-1] != n - 1:
        merkez = np.append(merkez, n - 1)
    lo = np.clip(merkez - yari, 0, n)
    hi = np.clip(merkez + yari + 1, 0, n)
    na = ca[hi] - ca[lo]
    nb = cb[hi] - cb[lo]
    w = hi - lo
    sahipli = na + nb
    with np.errstate(invalid="ignore", divide="ignore"):
        a_pay = np.where(sahipli > 0, 100.0 * na / np.maximum(sahipli, 1), np.nan)
    b_pay = np.where(sahipli > 0, 100.0 - a_pay, np.nan)
    return pd.DataFrame({
        "t_sn": (int(start_frame) + merkez) / fps,
        "A_pay": a_pay, "B_pay": b_pay,
        "sahipli_oran": 100.0 * sahipli / np.maximum(w, 1),
        "pencere_kare": w,
    })


def takim_adlari(klasor, ek_kokler=()):
    """{"A": ad, "B": ad}: analiz_bilgi.json -> m3.kurulum -> kurulum json takim_A/takim_B ("A = Ingiltere (beyaz)").
    Bulunamazsa "A takimi"/"B takimi". ek_kokler: kurulum yolu tasinmissa olcum_setleri/<ad> aranacak kokler."""
    ad = {"A": "A takimi", "B": "B takimi"}
    try:
        bilgi = json.loads((Path(klasor) / "analiz_bilgi.json").read_text(encoding="utf-8-sig"))
        kur = Path(str((bilgi.get("m3") or {}).get("kurulum") or ""))
        adaylar = [kur] + [Path(k) / "olcum_setleri" / kur.name for k in ek_kokler]
        for p in adaylar:
            if kur.name and p.is_file():
                d = json.loads(p.read_text(encoding="utf-8-sig"))
                for t in ("A", "B"):
                    v = str(d.get(f"takim_{t}") or "").strip()
                    if v:
                        ad[t] = v.split("=", 1)[1].strip() if "=" in v else v
                break
    except Exception:
        pass
    return ad
