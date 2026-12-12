"""
segment_istatistik.py - OLCUM_19 / 3d: bir tespit segmentinin etiketsiz ozeti (F1 / dogruluk HESAPLANMAZ; etiket dosyasi okunmaz).
Ciktilar: olay sayisi (PAS / TOP KAYBI), dakika basina olay, top gorunurlugu (tespit / doldurma sonrasi bilinen),
takim dagilimi (iz ve olay bazinda, takim adi zengin JSON'dan), homografi gecerlilik orani (durum 1 / 2 / 0), hat adim sureleri.
Kullanim: .venv\\Scripts\\python.exe segment_istatistik.py --klasor veri_540_720 --zengin olaylar_zengin_540_720.json --cikti segment_540_720_istatistik.json
"""
import argparse
import collections
import datetime as dt
import json
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))


def adim_sureleri(log):
    if not os.path.isfile(log):
        return None
    sat = [l.strip() for l in open(log, encoding="utf-8") if l.strip()]
    zam = [(dt.datetime.strptime(re.match(r"\[(\d\d:\d\d:\d\d)\]", s).group(1), "%H:%M:%S"), s) for s in sat]
    out = {}
    for (t0, s0), (t1, _) in zip(zam, zam[1:]):
        ad = re.sub(r"^\[.*?\]\s*", "", s0).split(";")[-1].replace("basladi", "").strip()
        out[ad] = (t1 - t0).seconds
    out["toplam"] = (zam[-1][0] - zam[0][0]).seconds
    out["durum"] = re.sub(r"^\[.*?\]\s*", "", sat[-1])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--klasor", required=True)
    ap.add_argument("--zengin", default=None, help="olay_zenginlestir ciktisi (takim adlari / bolge icin)")
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    d = os.path.join(HERE, a.klasor)
    meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
    ev = pd.read_csv(os.path.join(d, "events.csv"))
    ball = pd.read_csv(os.path.join(d, "ball_track.csv"))
    hom = pd.read_csv(os.path.join(d, "homography.csv"))
    teams = pd.read_csv(os.path.join(d, "teams.csv"))
    sure_dk = (meta["end_frame"] - meta["start_frame"]) / meta["fps"] / 60
    log = open(os.path.join(d, "events.log"), encoding="utf-8").read()
    m = lambda p: (float(re.search(p, log).group(1)) if re.search(p, log) else None)  # noqa: E731
    s = dict(klasor=a.klasor, aralik_sn=[meta["start_frame"] / meta["fps"], meta["end_frame"] / meta["fps"]], kare=meta["end_frame"] - meta["start_frame"],
             not_="Etiket yok: F1/dogruluk hesaplanmadi.",
             olay=dict(toplam=int(len(ev)), **{k: int(v) for k, v in ev["tip"].value_counts().items()}, dakika_basina=round(len(ev) / sure_dk, 1)),
             top=dict(tespit_edilen_kare_yuzde=m(r"Topun tespit edildigi kare\s*:\s*%([\d.]+)"),
                      doldurma_sonrasi_bilinen_yuzde=m(r"Doldurma sonrasi top bilinen\s*:\s*%([\d.]+)"),
                      ball_track_detected_yuzde=round(100 * ball["detected"].astype(str).eq("True").mean(), 1),
                      ball_track_konum_bilinen_yuzde=round(100 * ball["bx"].notna().mean(), 1),
                      oyuncuda_kare_yuzde=m(r"Topun bir oyuncuda oldugu kare\s*:\s*%([\d.]+)")),
             homografi=dict(kare=int(len(hom)), **{f"durum_{k}_yuzde": round(100 * v, 1) for k, v in hom["durum"].value_counts(normalize=True).sort_index().items()},
                            gecerli_yuzde=round(100 * hom["durum"].isin([1, 2]).mean(), 1),
                            ort_hata_m_durum1=round(hom.loc[hom.durum == 1, "hata_m"].mean(), 3)),
             takim=dict(iz={"A" if k == 0 else "B": int(v) for k, v in teams["team"].value_counts().sort_index().items()}),
             hat_sureleri_sn=adim_sureleri(os.path.join(d, "hat_ilerleme.log")))
    if a.zengin:
        z = json.load(open(os.path.join(HERE, a.zengin), encoding="utf-8"))
        s["takim"]["renk"] = {k: (v.get("ad"), v.get("ad_yaklasik"), v.get("forma_rengi_hex")) for k, v in z[0]["takimlar"].items()} if z else None
        s["takim"]["olay_kimden"] = dict(collections.Counter(f'{r["kimden"].get("takim_adi") or r["kimden"]["takim"]}|{r["tip"]}' for r in z))
        s["zengin_olay"] = len(z)
        s["konum_null_olay"] = sum(r["konum_baslangic_m"] is None for r in z)
        s["guven_top_tespit"] = sum((r.get("guven") or {}).get("top_durumu_olay_kare") == "tespit" for r in z)
    json.dump(s, open(os.path.join(HERE, a.cikti), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(s, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
