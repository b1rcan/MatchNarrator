# OLCUM_20 — Nihai taze test (540–720 sn)

## 0. Ön kayıt (sonuçlar görülmeden önce yazıldı ve commit edildi)

Tarih: 2026-11-29. Bu bölüm değerlendirme çalıştırılmadan önce yazıldı ve ayrı bir commit ile kayda geçirildi. Sonuç bölümleri sonradan eklenecek.

- **Etiket dosyası:** `gercek_olaylar_final.csv`. Nihai test seti, dondurulmuş, değiştirilmeyecek.
  - SHA-256 `baa6f17b2e05f5a5132693d9203da1dc0890f51c37e5fcf55db1e2517ea5f142`, 493 bayt.
  - Doğrulama (yalnız okundu): 32 satır (26 PAS, 6 TOP KAYBI), aralık 542,24–718,32 sn (540–720 içinde), sıralı, birebir tekrar 0.
  - 543,24–617,28 aralığında etiket yok.
  - Not: 9:02.24 ve 9:02.48'de 0,24 sn arayla iki PAS etiketi var; tekrar değil, dosyaya dokunulmadı.
- **Tahminler:** `veri_540_720/events.csv` (OLCUM_19 hattı, v2.1 parametreleri). Hat yeniden çalıştırılmayacak; parametre, eşik ya da filtre denemesi yapılmayacak.
- **Değerlendirme:** `degerlendir.py`. Eşleştirme ±1,0 sn içinde, birebir ve tip aynı olmak zorunda; en yakın çift önce seçilir. %95 güven aralığı: TP/FP/FN birimleri yerine koyarak 1000 tekrar bootstrap, seed 0 (önceki ölçümlerle aynı).
- **(A) KATI / BİRİNCİL:** `--events veri_540_720/events.csv --labels gercek_olaylar_final.csv --start 540 --end 720 --tol 1.0`, hiçbir aralık hariç tutulmadan. **Birincil sonuç budur.**
- **(B) OYUN İÇİ / YARDIMCI:** (A) ile aynı, ama **543,24–617,28 sn aralığındaki TAHMİNLER hariç**: gol 9:02.44, sevinç ve santra hazırlığı; bu aralıkta etiket yok.
  - Hariç tutma kuralı (aralık sınırları dahil) kullanıcı tarafından sonuç görülmeden önce belirlendi.
  - Hariç tutulan tahminler sayı ve tipleriyle ayrıca listelenecek.
- **`degerlendir.py` eklemeleri** (yedek `.bak_20261129e`; varsayılan çıktı geliştirme setinde eski sürümle birebir aynı, doğrulandı):
  - `--haric A-B`
  - `--json` (makine okunur sonuç)
  - `--veri-dir` (hata kategorileri için segment klasörü)
- **Sıra:** (A) ve (B) birer kez çalıştırılıp JSON'a kaydedilecek. Ardından yalnız betimleyici hata kategorileri çıkarılacak (`--diagnose --veri-dir veri_540_720`; sayılar aynı kalmalı). Hiçbir düzeltme ya da ayar yapılmayacak.
