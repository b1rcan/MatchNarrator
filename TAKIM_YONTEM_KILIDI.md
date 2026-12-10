# TAKIM YÖNTEMİ KİLİDİ — ön kayıt

Tarih: 2026-12-10 · Dal: `v3-temel` · Bu belge Barcelona yeniden değerlendirmesinden **önce** commit'lendi.

## Kilitlenen yöntem
- **Nihai takım/rol atama yöntemi: M3.**
- M3 tabanı mevcut kuralla seçilir: M1_knn, M1_lr, M2_knn ve M2_lr arasında, kurulum örnekleri üzerinde birini-dışarıda-bırak (LOO) doğruluğu en yüksek olan. Eşitlikte `VARYANTLAR` listesindeki ilk varyant seçilir (`takim_degerlendir.py`, `taban = max(...)`).
- M3 kararı mevcut `ts.m3_karar` ile verilir: iz boyunca olasılık oylaması, iz eşleşmesi yoksa tek kutu.
- Parametreler değişmiyor: iz penceresi ±2 sn, IoU ≥ 0.5, dedektör `best.pt` (conf 0.30, imgsz 960, BoT-SORT), `takim_siniflandirici.py` sabitleri.
- M0, M1/M2 varyantları ve M4 yalnızca karşılaştırma için raporlanır.

## M4 değerlendirme dışı
M4 yalnızca kaleci kararlarını ceza sahası tarafı ön bilgisiyle düzeltir. İlk değerlendirmede (e97d460) M3, GT'deki kalecilerin tamamını doğru buldu: Barcelona A kaleci 2/2, B kaleci 6/6; İng–Jap B kaleci 5/5. M4 de hiçbir örnekte M3'ten farklı karar vermedi. Bu nedenle M4 için homografi iyileştirmesi yapılmayacak. Değerlendirme akışı değiştirilmedi; M4 tabloda bilgi amaçlı kalır.

## Veri (dondurulmuş, 975e2a9)
`olcum_setleri/etiket_hash.txt`: `takim_gt.csv`, `top_gt.csv`, `kurulum_eng_jpn.json`, `kurulum_barcelona.json`. `takim_degerlendir.py`, SHA-256 eşleşmezse durur.
- Barcelona kurulumu son halinde eksik: A 5, B 4, A kaleci 1, B kaleci 5, hakem 5. Barça kalecisi için yalnızca 1, Espanyol oyuncusu için 4 örnek bulundu. Bu nedenle `--eksik-kurulum barcelona` ile çalışılır ve not rapora betikten yazılır.
- İng–Jap kurulumu ilk değerlendirmeden bu yana değişmedi (önbellek imzası birebir aynı, GT etiketleri aynı). Bu yüzden yeniden çalıştırılmaz; önceki sonucu rapora `onceki_sonuc` ile alınır.

## Yapılacak tek çalıştırma
```
.venv\Scripts\python.exe takim_degerlendir.py --mac barcelona --eksik-kurulum barcelona
```
Barcelona tamamlanmış kurulumla **bir kez** değerlendirilir. Sonuç ne çıkarsa çıksın yöntem ve parametreler değiştirilmez. Raporda Barça A → hakem karışıklığının ilk değerlendirmeye göre değişimi verilir (ilk değerlendirmede 59 A örneğinin 11'i hakem dendi).
