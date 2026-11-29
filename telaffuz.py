"""
telaffuz.py - TTS oncesi metin normallestirme (yalniz SESLENDIRILEN metin; altyazi/cizelge "metin" alani ORIJINAL kalir).
Kurallar telaffuz_sozlugu.json'dan okunur (kullanici duzenleyebilir):
  kelimeler : tam kelime degisimi (buyuk/kucuk harf duyarli; "Barcelona'nin" gibi ek almis bicim de yakalanir)
  birimler  : YALNIZ sayidan sonra gelen birim ("24 m" -> "yirmi dört metre"); "%" sayidan ONCE ya da SONRA ("%60", "60%") -> "yüzde altmış"
  sayilar   : "yaziya" ise rakamlar Turkce yaziya cevrilir, bilesikler BOSLUKLU ("yirmi dört"; num2words'un "yirmidört"u yerine)
Saf Python: hangi venv'de calisirsa calissin ek paket gerekmez (num2words yalniz --test ile karsilastirma icin).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BIRLER = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
BUYUK = [(10 ** 12, "trilyon"), (10 ** 9, "milyar"), (10 ** 6, "milyon"), (1000, "bin")]
HARF = "A-Za-zÇĞİÖŞÜçğıöşü"


def _uc_basamak(n):
    y, k = divmod(n, 100)
    o, b = divmod(k, 10)
    p = []
    if y:
        p += ([BIRLER[y]] if y > 1 else []) + ["yüz"]        # 100 = "yüz" ("bir yüz" degil)
    if o:
        p.append(ONLAR[o])
    if b:
        p.append(BIRLER[b])
    return p


def tamsayi_yazi(n):
    """Tamsayiyi bosluklu Turkce yaziya cevirir: 24 -> 'yirmi dört', 1000 -> 'bin', 2025 -> 'iki bin yirmi beş'."""
    if n == 0:
        return "sıfır"
    if n < 0:
        return "eksi " + tamsayi_yazi(-n)
    p = []
    for deger, ad in BUYUK:
        q, n = divmod(n, deger)
        if q:
            p += ([] if (deger == 1000 and q == 1) else tamsayi_yazi(q).split()) + [ad]   # 1000 = "bin" ("bir bin" degil)
    p += _uc_basamak(n)
    return " ".join(p)


def sayi_yazi(s):
    """'24' -> 'yirmi dört'; '2.5' / '2,5' -> 'iki virgül beş'; '0.05' -> 'sıfır virgül sıfır beş' (bastaki sifirlar korunur)."""
    s = s.replace(",", ".")
    if "." in s:
        tam, ond = s.split(".", 1)
        sifir = len(ond) - len(ond.lstrip("0"))
        kalan = ond.lstrip("0")
        parca = ["sıfır"] * sifir + ([tamsayi_yazi(int(kalan))] if kalan else [])
        return f"{tamsayi_yazi(int(tam or 0))} virgül {' '.join(parca)}".strip()
    return tamsayi_yazi(int(s))


def sozluk_yukle(yol=None):
    yol = yol or os.path.join(HERE, "telaffuz_sozlugu.json")
    if not os.path.isabs(yol):
        yol = os.path.join(HERE, yol)
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


SAYI = r"\d+(?:[.,]\d+)?"


def uygula(metin, sozluk):
    """Seslendirilecek metni dondurur (konusma_metni)."""
    s = metin
    for k in sorted(sozluk.get("kelimeler", {}), key=len, reverse=True):           # once uzun kelimeler
        s = re.sub(rf"(?<![{HARF}]){re.escape(k)}(?![{HARF}])", sozluk["kelimeler"][k], s)
    birimler = sozluk.get("birimler", {})
    yaziya = sozluk.get("sayilar", "yaziya") == "yaziya"
    yz = (lambda x: sayi_yazi(x)) if yaziya else (lambda x: x)
    if "%" in birimler:                                                            # yuzde: "%60" ve "60%" / "60 %"
        s = re.sub(rf"%\s*({SAYI})", lambda m: f"{birimler['%']} {yz(m.group(1))}", s)
        s = re.sub(rf"({SAYI})\s*%", lambda m: f"{birimler['%']} {yz(m.group(1))}", s)
    for b in sorted((b for b in birimler if b != "%"), key=len, reverse=True):     # "24 m" / "24m" / "3 sn"; birimden sonra harf gelmemeli
        s = re.sub(rf"({SAYI})\s*{re.escape(b)}(?![{HARF}])", lambda m, b=b: f"{yz(m.group(1))} {birimler[b]}", s)
    if yaziya:
        s = re.sub(rf"(?<![{HARF}\d]){SAYI}(?![\d])", lambda m: sayi_yazi(m.group(0)), s)
    return re.sub(r"\s{2,}", " ", s).strip()


def bilinmeyen_buyuk_harfli(metin, sozluk):
    """Sozlukte olmayan, buyuk harfle baslayan kelimeler: [(kelime, cumle_basi_mi)]. Sozlugun hem anahtar hem deger tarafi bilinen sayilir."""
    bilinen = set(sozluk.get("kelimeler", {})) | set(sozluk.get("kelimeler", {}).values()) | set(sozluk.get("bilinen_ozel_adlar", []))
    out = []
    for m in re.finditer(rf"(?<![{HARF}])([A-ZÇĞİÖŞÜ][{HARF}]*)", metin):
        w = m.group(1)
        if w in bilinen:
            continue
        once = metin[:m.start()].rstrip()
        out.append((w, once == "" or once[-1] in ".!?:"))
    return out


def _test():
    try:
        from num2words import num2words
    except ImportError:
        print("num2words yok; karsilastirma atlandi")
        num2words = None
    if num2words:
        hata = [n for n in range(0, 100001) if tamsayi_yazi(n).replace(" ", "") != num2words(n, lang="tr").replace(" ", "")]
        print("num2words ile (bosluksuz) karsilastirma 0..100000: uyusmayan", len(hata), hata[:10])
    sz = sozluk_yukle()
    for t in ["Espanyol topu yaklaşık 24 metre taşımış gibi duruyor.", "Barcelona topu 24 m taşıdı, %60 sahiplik, 3 sn.",
              "Son on saniyede Barcelona 1 pas, Espanyol 0 pas yaptı.", "Barcelona'nın 2,5 sn'lik atağı; 60% oran; 1000 m"]:
        print(t, "->", uygula(t, sz), "| bilinmeyen:", bilinmeyen_buyuk_harfli(t, sz))


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        sz = sozluk_yukle()
        for t in sys.argv[1:]:
            print(uygula(t, sz))
