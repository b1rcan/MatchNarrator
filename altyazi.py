"""
altyazi.py - Anlatim zaman cizelgesinden WebVTT altyazi uretir (metin = ORIJINAL "metin" alani; konusma_metni KULLANILMAZ).
Zamanlar KLIP BASINA goreli: baslangic = t_sn - bas, bitis = baslangic + sure_sn (sure_sn yoksa VARSAYILAN_SURE).
API (arayuz de kullanir, imza sabit): cizelge_to_vtt(cizelge, bas, cikti_yolu, kabul_ids=None) -> yazilan ipucu sayisi
CLI: python altyazi.py --girdi anlatim_zaman_cizelgesi_piper.json --bas 60 --cikti demo.vtt [--kabul-log video_birlestir_<..>_log.json]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VARSAYILAN_SURE = 3.0


def _zaman(s):
    s = max(s, 0.0)
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    sn, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{sn:02d}.{ms:03d}"


def cizelge_to_vtt(cizelge, bas, cikti_yolu, kabul_ids=None):
    """cizelge: [{"t_sn","metin",("sure_sn"),("id")}...]; kabul_ids verilirse yalniz o id'ler yazilir. Donus: ipucu sayisi."""
    secili = [c for c in cizelge if kabul_ids is None or c.get("id") in set(kabul_ids)]
    secili = sorted((c for c in secili if c["t_sn"] >= bas), key=lambda c: c["t_sn"])
    satir = ["WEBVTT", ""]
    for n, c in enumerate(secili, 1):
        b = c["t_sn"] - bas
        e = b + float(c.get("sure_sn") or VARSAYILAN_SURE)
        satir += [str(n), f"{_zaman(b)} --> {_zaman(e)}", c["metin"].strip(), ""]
    with open(cikti_yolu, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(satir))
    return len(secili)


def main():
    ap = argparse.ArgumentParser(description="Anlatim cizelgesinden .vtt altyazi")
    ap.add_argument("--girdi", required=True)
    ap.add_argument("--bas", type=float, required=True, help="klip baslangici (video sn)")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--kabul-log", default=None, help="video_birlestir log JSON'u: yalniz kabul_ids yazilir")
    a = ap.parse_args()
    yol = lambda p: p if os.path.isabs(p) else os.path.join(HERE, p)   # noqa: E731
    cizelge = json.load(open(yol(a.girdi), encoding="utf-8"))
    kabul = json.load(open(yol(a.kabul_log), encoding="utf-8")).get("kabul_ids") if a.kabul_log else None
    n = cizelge_to_vtt(cizelge, a.bas, yol(a.cikti), kabul)
    print(f"{n} ipucu -> {a.cikti}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
