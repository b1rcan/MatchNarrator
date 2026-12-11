"""
olcum23_egit.py - OLCUM_23 Aday B: yalniz-top YOLOv8s egitimi (ayarlar egitimden ONCE sabit; TOP_KABUL_KURALI.md).

On kayitli ayarlar: yolov8s.pt (COCO on egitimli), imgsz 640 (parca boyu), epoch 50, batch 16 (VRAM yetmezse 8),
patience 10, seed 0, deterministic, workers 2 (bellek), cache yok, ultralytics varsayilan artirma/optimizer.
Kontrol noktasi: ultralytics best.pt = SoccerNet val (ayri oyunlar) uygunlugu (0.1*mAP50 + 0.9*mAP50-95);
top_gt ile secim YOK.
Sure siniri: once kisa olcum (train %10, 1 epoch + tam val) ile epoch suresi tahmin edilir; tahmini toplam
SURE_SINIR_SAAT'i asarsa epoch sayisi sigacak kadar dusurulur (raporlanir).
Kullanim: python olcum23_egit.py --data C:/Users/gorur/veri/top_parca_v1/data.yaml
          python olcum23_egit.py --data C:/Users/gorur/veri/top_parca_v1/data_b2.yaml --ad b2   (Aday B2, ayni ayarlar)
Cikti: runs/top_b/egitim{_ad}/weights/best.pt, olcum23_top/egitim_bilgi{_ad}.json
"""
import argparse
import json
import math
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
EPOCH_PLAN, SURE_SINIR_SAAT, PATIENCE = 50, 7.0, 10
ORTAK = dict(imgsz=640, workers=2, seed=0, deterministic=True, cache=False, project=os.path.join(HERE, "runs", "top_b"),
             exist_ok=True, plots=False, verbose=False)


def egit(data, epochs, batch, name, **ek):
    from ultralytics import YOLO
    m = YOLO("yolov8s.pt")
    zaman = {}
    m.add_callback("on_train_epoch_start", lambda tr: zaman.setdefault("bas", []).append(time.time()))
    m.add_callback("on_train_epoch_end", lambda tr: zaman.setdefault("son", []).append(time.time()))
    m.add_callback("on_fit_epoch_end", lambda tr: zaman.setdefault("val_son", []).append(time.time()))
    m.train(data=data, epochs=epochs, batch=batch, name=name, patience=PATIENCE, **ORTAK, **ek)
    return m, zaman


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--ad", default="", help="cikti adi eki (b2 -> egitim_b2)")
    a = ap.parse_args()
    ek = f"_{a.ad}" if a.ad else ""
    bilgi_yol = os.path.join(HERE, "olcum23_top", f"egitim_bilgi{ek}.json")
    bilgi = dict(data=a.data, epoch_plan=EPOCH_PLAN, sure_sinir_saat=SURE_SINIR_SAAT, patience=PATIENCE, ayarlar=ORTAK)
    batch = 16
    t0 = time.time()
    try:
        _, z = egit(a.data, 1, batch, "olcum_sure" + ek, fraction=0.1)
    except RuntimeError as e:                              # CUDA bellek yetmezse batch 8
        if "out of memory" not in str(e).lower():
            raise
        batch = 8
        _, z = egit(a.data, 1, batch, "olcum_sure" + ek, fraction=0.1)
    tr = z["son"][0] - z["bas"][0]
    val = z["val_son"][0] - z["son"][0]
    epoch_sn = tr * 10 + val
    toplam_saat = EPOCH_PLAN * epoch_sn / 3600
    epochs = EPOCH_PLAN if toplam_saat <= SURE_SINIR_SAAT else max(1, math.floor(SURE_SINIR_SAAT * 3600 / epoch_sn))
    bilgi.update(batch=batch, olcum_train_10pct_sn=tr, olcum_val_sn=val, tahmini_epoch_sn=epoch_sn,
                 tahmini_toplam_saat_plan=toplam_saat, epochs=epochs, epoch_dusuruldu=epochs < EPOCH_PLAN,
                 olcum_toplam_sn=time.time() - t0)
    print(json.dumps(bilgi, indent=1, default=str), flush=True)
    json.dump(bilgi, open(bilgi_yol, "w"), indent=1, default=str)
    t1 = time.time()
    _, z = egit(a.data, epochs, batch, "egitim" + ek)
    bilgi.update(egitim_sn=time.time() - t1, tamamlanan_epoch=len(z.get("son", [])),
                 agirlik=os.path.join(ORTAK["project"], "egitim" + ek, "weights", "best.pt"))
    json.dump(bilgi, open(bilgi_yol, "w"), indent=1, default=str)
    print("EGITIM BITTI", json.dumps(bilgi, default=str), flush=True)


if __name__ == "__main__":
    main()
