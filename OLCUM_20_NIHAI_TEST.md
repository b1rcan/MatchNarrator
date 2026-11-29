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

---
*Aşağıdaki bölümler ön kayıt commit'inden (`5db6c62`) sonra, değerlendirme tek sefer çalıştırılınca eklendi.*

## 1. Etiket doğrulaması

- Sonuç: 32 satır (26 PAS, 6 TOP KAYBI), 542,24–718,32 sn, sıralı, tekrar yok. Durmayı gerektiren sorun yok.
- Değerlendirme öncesinde ve sonrasında SHA-256 aynı (`baa6f17b…`). Dosya değiştirilmedi.

## 2. Sonuçlar (tek çalıştırma)

Kayıtlar: `nihai_test/A_kati.{json,txt}`, `nihai_test/B_oyun_ici.{json,txt}`. Bootstrap 1000 tekrar, seed 0.

### (A) KATI / BİRİNCİL — 540–720 sn, hiçbir aralık hariç değil (etiket 32, tahmin 28)

| Grup | TP | FP | FN | Precision | Recall | F1 (%95 GA) |
|---|---|---|---|---|---|---|
| **Genel** | **13** | **15** | **19** | **0,464** | **0,406** | **0,433 (0,26–0,60)** |
| PAS | 12 | 9 | 14 | 0,571 | 0,462 | 0,511 (0,33–0,68) |
| TOP KAYBI | 1 | 6 | 5 | 0,143 | 0,167 | 0,154 (0,00–0,40) |

### (B) OYUN İÇİ / YARDIMCI — 543,24–617,28 sn tahminleri hariç (etiket 32, tahmin 19)

| Grup | TP | FP | FN | Precision | Recall | F1 (%95 GA) |
|---|---|---|---|---|---|---|
| Genel | 13 | 6 | 19 | 0,684 | 0,406 | 0,510 (0,35–0,67) |
| PAS | 12 | 2 | 14 | 0,857 | 0,462 | 0,600 (0,40–0,76) |
| TOP KAYBI | 1 | 4 | 5 | 0,200 | 0,167 | 0,182 (0,00–0,46) |

- **Zaman sapması** (tahmin − etiket, eşleşen 13 olay; A ve B aynı): medyan −0,28 sn, ortalama −0,32, std 0,15, mutlak ortalama 0,32 sn. Sistem etiketten biraz erken.
- **Hariç tutulan aralıkta sistemin ürettiği olaylar: 9 tahmin (7 PAS, 2 TOP KAYBI).**
  - PAS: 9:14.24, 9:19.08, 9:31.68, 9:39.60, 9:41.64, 9:51.00, 9:53.80
  - TOP KAYBI: 9:37.12, 10:02.76
  - Bu aralıkta etiket yok. Hepsi (A)'da FP sayıldı; (A) ile (B) arasındaki tek fark bu 9 FP. TP ve FN değişmedi.
- **Hariç tutma kuralı sonuç görülmeden önce belirlendi.** Ön kayıt commit'i `5db6c62` (bölüm 0).
- **Birincil sonuç (A): F1 0,433 (0,26–0,60).**

## 3. Birleşik tablo

Kayıt: `nihai_test/birlesik_tablo.json`, `nihai_tablo.py`. Birleşik satırlar mikro toplam (TP/FP/FN toplanır); GA aynı bootstrap yöntemiyle hesaplandı (1000 tekrar, seed 0). Tek set satırlarında yeniden hesaplanan GA, raporlardakiyle aynı.

| Set | Etiket | TP | FP | FN | P | R | F1 | %95 GA |
|---|---|---|---|---|---|---|---|---|
| Geliştirme 60–180 (ayar yapılan) | 41 | 21 | 5 | 20 | 0,808 | 0,512 | 0,627 | 0,49–0,76 |
| Test 180–300 | 24 | 10 | 12 | 14 | 0,455 | 0,417 | 0,435 | 0,24–0,59 |
| Doğrulama 360–540 | 41 | 19 | 20 | 22 | 0,487 | 0,463 | 0,475 | 0,33–0,60 |
| **Nihai taze 540–720 (A, birincil)** | **32** | **13** | **15** | **19** | **0,464** | **0,406** | **0,433** | **0,26–0,60** |
| Nihai taze 540–720 (B, yardımcı) | 32 | 13 | 6 | 19 | 0,684 | 0,406 | 0,510 | 0,35–0,67 |
| **Yalnız bağımsız setler (test + nihai A)** | **56** | **23** | **27** | **33** | **0,460** | **0,411** | **0,434** | **0,31–0,54** |
| Hepsi (gel. + test + doğ. + nihai A) | 138 | 63 | 52 | 75 | 0,548 | 0,457 | 0,498 | 0,42–0,57 |

- Nihai taze set (A, 0,433), test (0,435) ve doğrulama (0,475) ile tutarlı.
- Geliştirmedeki 0,627 iyimser bir değer; OLCUM_09'daki ≈0,46 tahminini destekliyor.
- Bağımsız setlerde F1 ≈ 0,43 (0,31–0,54).

## 4. Betimleyici hata kategorileri

Nihai sayılar kaydedildikten SONRA çıkarıldı (`--diagnose --veri-dir veri_540_720`). Sayılar tek çalıştırmayla birebir aynı (doğrulandı). Hiçbir düzeltme ya da ayar yapılmadı. Kategoriler `degerlendir.py`'nin mevcut sezgisel kurallarıyla atandı; kesin neden değil.

| Kategori | FN (kaçırılan) | FP (yanlış alarm) A | FP B |
|---|---|---|---|
| Yanlış takım ataması | 9 | 4 | 4 |
| Top kaybolmuş (çevrede top görünürlüğü < %70) | 6 | 0 | 0 |
| Atlanan pas (alıcıda sahiplik yok) | 2 | 0 | 0 |
| Çok kısa sahiplik (filtre) | 1 | 0 | 0 |
| Zamanlama farkı (1–3 sn) | 1 | 1 | 1 |
| Çift sayım | 0 | 1 | 1 |
| Etiket yok / karşılıksız tespit | 0 | **9** (hepsi hariç tutulan aralıkta) | 0 |
| **Toplam** | **19** | **15** | **6** |

- **Kaçırılan (19):**
  - En çok "yanlış takım" (9; TOP KAYBI FN'lerinin 5'i de bu sınıfta, çünkü kural her TOP KAYBI FN'sini buraya atıyor) ve "top kaybolmuş" (6).
  - 9:02.24 ve 9:02.48'deki iki PAS, gol anında top görünmediği için kaçırıldı.
- **Yanlış alarm:** (A)'da en büyük kalem hariç tutulan oyun dışı aralıktaki 9 tespit. Oyun içinde (B) 4'ü yanlış takım ataması.
- **Tip karışıklığı (4):** etiket PAS, tahmin TOP KAYBI.
  - 10:59.04 → 10:58.68, 11:14.56 → 11:14.36, 11:15.80 → 11:16.60, 11:51.16 → 11:51.72
  - Takım ataması hatası PAS'ı TOP KAYBI'na çeviriyor; TOP KAYBI precision'ının düşük olmasının ana nedeni bu.
- **Zamanlama:** eşleşen olaylarda sistem medyan 0,28 sn erken.
  - 10:18.88 PAS FP'si "çift sayım": 10:18.28 etiketi 10:18.20 tahminiyle eşleşmiş, ikinci tahmin fazla kaldı.

## 5. Anlatım zamanlaması (nihai taze segment)

`nihai_zamanlama.py` → `nihai_test/anlatim_zamanlama.json`.
- Olay-önce demo çizelgesi: v3, gecikme 0,2, grup zamanı `son`.
- Etiketler yalnızca okundu.
- Kelime zamanı karakter oranıyla kestirildi; sesler dinlenmedi.

| Kapsam | Eşleşme | Medyan | Ortalama | Std | ≤0,5 sn | ≤1 sn |
|---|---|---|---|---|---|---|
| Toplam | **12** (25 anlatılan olaydan) | **+0,24** | +0,95 | 1,23 | 0,583 | 0,667 |
| Tekil olay | 3 | 0,00 | — | — | 0,667 | 1,000 |
| Birleşik pas | 9 | +0,31 | — | — | 0,556 | 0,556 |

- Eşleşme sayısı, olay tespitinin bu segmentteki düşük duyarlılığıyla sınırlı (13 TP).
- Medyan, geliştirmede seçilen gecikme 0,2 ile uyumlu: geliştirme +0,58, doğrulama +0,77, nihai +0,24.
- Uç değer +3,65 sn: birleşik pasta, son pasa göre zamanlanan cümlede ilk pas geride kalıyor.

## 6. Arayüz

`olcum_ozet.json`'a `nihai_tablo.py` ile satırlar eklendi (yedek `.bak_20261129e`): nihai taze A ve B (genel / PAS / TOP KAYBI) ile iki birleşik satır. Sayılar `degerlendir.py --json` çıktılarından okundu, elle yazılmadı. "Ölçümler" ekranı bu satırları gösteriyor (AppTest: exception 0, 8 yeni satır).

## Sınırlar

- Tek segment, 32 etiket; güven aralıkları geniş (A: 0,26–0,60).
- Etiketler tek kişi tarafından üretildi; etiketleyiciler arası uyum ölçülmedi.
- Hata kategorileri sezgisel.
- Nihai test etiketleri artık kullanıldı. Bundan sonraki herhangi bir ayar bu set üzerinde yapılırsa set bağımsızlığını kaybeder.
