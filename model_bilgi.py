from ultralytics import YOLO

m = YOLO("best.pt")   # best.pt başka yerdeyse tam yolunu yaz

args = m.ckpt.get("train_args", {})
print("Model:", args.get("model"))
print("Epoch:", args.get("epochs"))
print("imgsz:", args.get("imgsz"))
print("Batch:", args.get("batch"))
print("Veri:", args.get("data"))
print("Sınıflar:", m.names)
print("Metrikler:", m.ckpt.get("train_metrics"))
m.info()