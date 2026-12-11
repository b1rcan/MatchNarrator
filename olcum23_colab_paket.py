"""
olcum23_colab_paket.py - Aday B2 egitim verisini Colab icin tek zip'e paketler (yollar zip icinde goreli).

Icerik (data_b2.yaml'in kullandigi veri): top_parca_v1/{images,labels}/{train,val} + top_zor_negatif_b2/{images,labels}
Zip duzeni: top_b2/data.yaml, top_b2/images/{train,val}, top_b2/labels/{train,val}, top_b2/zor/{images,labels}
data.yaml'da 'path' yok: ultralytics koku yaml'in bulundugu klasor sayar (yaml mutlak yolla verilir).
Etiket onbellekleri (*.cache) alinmaz. JPEG zaten sikistirilmis: ZIP_STORED.
Kullanim: python olcum23_colab_paket.py
Cikti: C:/Users/gorur/veri/colab/top_b2.zip, olcum23_top/colab_b2_veri.json (sayilar, boyut, SHA-256)
"""
import hashlib
import json
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PARCA = "C:/Users/gorur/veri/top_parca_v1"
ZOR = "C:/Users/gorur/veri/top_zor_negatif_b2"
CIKTI = "C:/Users/gorur/veri/colab/top_b2.zip"
KOK = "top_b2"
YAML = "train:\n  - images/train\n  - zor/images\nval: images/val\nnames:\n  0: ball\n"


def kaynaklar():
    for alt in ("images/train", "labels/train", "images/val", "labels/val"):
        yield os.path.join(PARCA, alt), f"{KOK}/{alt}"
    for alt in ("images", "labels"):
        yield os.path.join(ZOR, alt), f"{KOK}/zor/{alt}"


def sha256(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
    sayim, boyut = {}, {}
    with zipfile.ZipFile(CIKTI, "w", zipfile.ZIP_STORED) as z:
        z.writestr(f"{KOK}/data.yaml", YAML)
        for kaynak, hedef in kaynaklar():
            ad = sorted(os.listdir(kaynak))
            assert ad and all(not a.endswith(".cache") for a in ad), kaynak
            for a in ad:
                z.write(os.path.join(kaynak, a), f"{hedef}/{a}")
            sayim[hedef] = len(ad)
            boyut[hedef] = sum(os.path.getsize(os.path.join(kaynak, a)) for a in ad)
    assert sayim[f"{KOK}/images/train"] == sayim[f"{KOK}/labels/train"]
    assert sayim[f"{KOK}/images/val"] == sayim[f"{KOK}/labels/val"]
    assert sayim[f"{KOK}/zor/images"] == sayim[f"{KOK}/zor/labels"]
    bilgi = dict(zip=os.path.basename(CIKTI), zip_bayt=os.path.getsize(CIKTI), sha256=sha256(CIKTI),
                 dosya_sayisi=sum(sayim.values()) + 1, veri_bayt=sum(boyut.values()), klasor_sayim=sayim,
                 klasor_bayt=boyut, data_yaml=YAML)
    json.dump(bilgi, open(os.path.join(HERE, "olcum23_top", "colab_b2_veri.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in bilgi.items() if k != "data_yaml"}, indent=1))


if __name__ == "__main__":
    main()
