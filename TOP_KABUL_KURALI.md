# Top iyileştirmesi — kabul kuralı (OLCUM_23, deneyden önce)

Tarih: 2026-12-10. Dal: `v3-temel`. Bu dosya Aday A / Aday B / A+B deneylerinden ÖNCE commit'lenir; sonradan değiştirilmez.

## Ölçüm

- GT: `olcum_setleri/top_gt.csv` (dondurulmuş, SHA-256 `olcum_setleri/etiket_hash.txt`). Örneklem, pencereler ve ölçütler OLCUM_22 ile aynı (`olcum22_top.py`): her GT karesinin ±3 sn penceresi sırayla işlenir, iz pencere başında "kayıp" başlar; isabet = tahmin GT'ye ≤ 10 px (videonun kendi pikseli); `emin_degil` paydalardan çıkarılır.
- **top_gt artık geliştirme verisidir.** Bu ölçümdeki iyileşme nihai sonuç değildir; nihai sonuç kilitli aralıktaki (TEST_KILIDI.md) olay testidir ve bu çalışmada yapılmaz.

## Taban (OLCUM_22, commit 48210c7, sistem seviyesi)

| Maç | 10 px isabet (GT görünür) | Görünmeyen karede yanlış top |
|---|---|---|
| Barcelona | 64/96 | 33/53 |
| İng–Jap | 71/128 | 22/22 |

## Kural

Bir değişiklik (A, B ya da A+B) ancak şu iki koşulun ikisi de sağlanırsa **kabul** edilir:

- **(a)** İki maçta da sistem seviyesi 10 px isabet sayısı tabandan **düşmez** (Barcelona ≥ 64, İng–Jap ≥ 71), ve en az bir maçta tabana göre **≥ 5 kare artar** (Barcelona ≥ 69 ya da İng–Jap ≥ 76).
- **(b)** Görünmeyen karede yanlış top oranı iki maçta da **artmaz** (paydalar sabit: Barcelona ≤ 33/53, İng–Jap ≤ 22/22).

Ham dedektör seviyesi bilgi için raporlanır; kabule girmez.

## Deney disiplini

- **Aday A** (takılı kalma kontrolü, eğitim yok): parametreler OLCUM_23 teşhisinden (takılı kalma süreleri, sahte konumun hareketi, oyuncu mesafesi) gerekçelendirilir. top_gt üzerinde parametre taraması yapılmaz; top_gt ile tek bir parametre seti ölçülür.
- **Aday B** (yalnız-top modeli): eğitim ayarları eğitimden önce yazılır; kontrol noktası SoccerNet doğrulama bölümüyle seçilir (top_gt ile değil). Zor negatifler GT karelerinin ±5 sn'sinden ve kilitli aralıklardan uzak karelerden alınır; bu kodla doğrulanır. Çıkarımda dilimleme aynı kalır (640×640, örtüşme 128, imgsz 640, conf 0.10).
- A, B ve A+B ayrı ayrı raporlanır (kare/sn dahil). Kabul edilmeyen aday varsayılan yapılmaz. Adaylar bu çalışmada yalnız ölçüm betiğinde uygulanır; kabul edilen bir adayın varsayılan hatta (`extract_v2.py` / `events_v2.py`) alınması ayrı karardır.
