"""
takim_kod_cevir.py - OLCUM_19: segmentler arasi K-means takim kodu tutarliligi.
events_v2.py takimlari her segmentte ayri K-means ile 0/1 (A/B) kumeler; kume sirasi segmentten segmente degisebilir.
60-360 ve 360-540'ta A = soluk/karisik forma (Barcelona), B = sari (Espanyol). 540-720'de K-means sirasi TERS cikti (A = sari).
Bu betik bir zengin olay JSON'unda A<->B kodlarini degistirip genel config_takimlar.json ({"A": "Barcelona", "B": "Espanyol"})
ile uyumlu TUREV bir dosya yazar (kimden.takim, kime.takim, takimlar anahtarlari). Kaynak dosya degismez.
Kullanim: .venv\\Scripts\\python.exe takim_kod_cevir.py --girdi olaylar_zengin_540_720.json --cikti olaylar_zengin_540_720_kod_genel.json
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SW = {"A": "B", "B": "A"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--girdi", required=True)
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    rec = json.load(open(os.path.join(HERE, a.girdi), encoding="utf-8"))
    for r in rec:
        for k in ("kimden", "kime"):
            if r.get(k) and r[k].get("takim") in SW:
                r[k]["takim"] = SW[r[k]["takim"]]
        if isinstance(r.get("takimlar"), dict):
            r["takimlar"] = {SW.get(k, k): v for k, v in r["takimlar"].items()}
        r["takim_kodu_cevrildi"] = True
    json.dump(rec, open(os.path.join(HERE, a.cikti), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(rec)} olay; A<->B cevrildi -> {a.cikti}")


if __name__ == "__main__":
    main()
