"""takim_config.py - anlatim hattinin takim adlari kaynagi (v3-temel, --anlatim).

Varsayilan: <proje>/config_takimlar.json ({"A": "Barcelona", "B": "Espanyol"}); eski davranis AYNEN korunur.
MN_TAKIM_CONFIG ortam degiskeni bir JSON yolu verirse ({"A": ..., "B": ...}) o kullanilir (ornek: Ingiltere-Japonya).
uyarla(): LLM istemi ve few-shot orneklerindeki gelistirme takim adlarini (Barcelona/Espanyol) yuklu adlarla degistirir;
yuklu adlar varsayilanla ayniysa metin degismez.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
GELISTIRME = {"A": "Barcelona", "B": "Espanyol"}


def yol():
    return os.environ.get("MN_TAKIM_CONFIG") or os.path.join(HERE, "config_takimlar.json")


def yukle():
    return json.load(open(yol(), encoding="utf-8"))


def uyarla(metin, cfg=None):
    cfg = cfg or yukle()
    if cfg.get("A") == GELISTIRME["A"] and cfg.get("B") == GELISTIRME["B"]:
        return metin
    return (metin.replace(GELISTIRME["A"], "\x00A\x00").replace(GELISTIRME["B"], "\x00B\x00")
            .replace("\x00A\x00", cfg["A"]).replace("\x00B\x00", cfg["B"]))
