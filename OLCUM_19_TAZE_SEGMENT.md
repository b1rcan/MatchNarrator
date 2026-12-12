# OLCUM_19 — Birleşik pas zamanlaması, gecikme taraması, taze segment (9:00–12:00)

Tarih: 2026-11-29. Dal: `olcum16-uctan-uca`.

**Kurallara uyum**
- Test seti (ana segmentte 180–360 sn) kullanılmadı.
- `gercek_olaylar.csv` ve `gercek_olaylar_val.csv` yalnızca okundu; etiket dosyalarına yazılmadı.
- v2.1 parametreleri değişmedi; taze segment `veri_360_540/hat.sh` ile aynı adımlar ve varsayılanlarla işlendi.
- `puanlama_kor_anahtar.csv` açılmadı, `puanlama_kor_uret.py` çalıştırılmadı.
- Değiştirilen her dosyanın önce `.bak_20261129d` yedeği alındı.
- GPU sırayla kullanıldı: tespit hattı → Ollama.
- Push yapılmadı.
- **Hiçbir ses dinlenmedi.**

**İş bölümü**
- Fork ajanı: madde 1–2 ve `spiker_akis` / `run_demo` genişletmesi. Yalnız CPU (Piper) kullandı, tespit hattıyla paralel çalıştı.
- Ana ajan:
  - Taze segment hattı, zenginleştirme ve takvim, iki demo, segment istatistikleri.
  - Varsayılan kararı.
  - Rapor ve commit.

**Ölçüm yöntemi** (OLCUM_18 ile aynı)
- Hata = anahtar kelimenin ses zamanı − etiket zamanı.
- Kelime zamanı **karakter oranıyla kestirildi**: Piper kelime zamanı vermiyor.
- Piper `noise_w_scale=0`, telaffuz sözlüğü uygulandı.
- Eşleştirme aynı tipte ve ±1 sn içinde, bire bir. Birleşik paslarda her pas ayrı sayıldı.
- Setler: geliştirme 1:00–3:00 (`gercek_olaylar.csv`), doğrulama 6:00–8:50 (`gercek_olaylar_val.csv`).

## 1. Birleşik pas zamanlaması: son olay ve ilk olay (v3 olay-önce, gecikme 0,8)

`spiker_ortak_v3.py` ve `spiker_akis.py --grup-zaman ilk|son`. Tabloda medyan hata (sn), parantezde n.

| Set | Grup zamanı | Tekil olay | Grup: ilk pas | Grup: sonraki paslar | Toplam: medyan / ≤0,5 / ≤1 / n |
|---|---|---|---|---|---|
| Geliştirme | son (= OLCUM_18) | +0,96 (6) | **+3,61** (5) | +1,02 (7) | +1,19 / 0,06 / 0,33 / 18 |
| Geliştirme | **ilk** | +0,72 (6) | **+0,68** (5) | −1,71 (7) | +0,48 / 0,17 / 0,44 / 18 |
| Doğrulama | son (= OLCUM_18) | +0,75 (5) | **+4,20** (6) | +0,90 (6) | +1,37 / 0,06 / 0,41 / 17 |
| Doğrulama | **ilk** | +0,63 (5) | **+1,03** (6) | −1,64 (6) | +0,63 / 0,00 / 0,41 / 17 |

- "Son" sayıları OLCUM_18 ile birebir aynı: +1,19 (n=18) ve +1,37 (n=17); karşılaştırma tutarlı.
- `ilk` modu birleşik pastaki ilk pasın hatasını +3,6–4,2 sn'den +0,7–1,0 sn'ye indiriyor, ama sonraki paslar −1,6–1,7 sn'ye düşüyor; yani cümle onlar olmadan önce söyleniyor.
- **`ilk` modu canlı uyumlu değil.** 4 sn'lik kova kapanmadan "N pas" bilinemez, bu yüzden yalnız sonradan üretim için doğru.

## 2. Gecikme taraması (v3 olay-önce)

`zamanlama_v4.py` → `zamanlama_v4_sonuc.json`. Toplam satırı: medyan / ortalama / std / ≤0,5 / ≤1 / eşleşme. "İtilen", 4 sn kuralıyla ileri kaydırılan cümle sayısı.

| Grup | Gecikme | Geliştirme (seçim burada) | İtilen | Doğrulama | İtilen |
|---|---|---|---|---|---|
| son | **0,2** | **+0,58 / +1,19 / 1,20 / 0,389 / 0,556 / 18** | 2 | **+0,77 / +1,60 / 1,72 / 0,412 / 0,529 / 17** | 3 |
| son | 0,4 | +0,78 / +1,39 / 1,20 / 0,333 / 0,556 / 18 | 2 | +0,97 / +1,81 / 1,72 / 0,353 / 0,529 / 17 | 3 |
| son | 0,6 | +0,99 / +1,59 / 1,20 / 0,111 / 0,500 / 18 | 2 | +1,17 / +2,00 / 1,72 / 0,235 / 0,412 / 17 | 3 |
| son | 0,8 | +1,19 / +1,79 / 1,20 / 0,056 / 0,333 / 18 | 2 | +1,37 / +2,21 / 1,72 / 0,059 / 0,412 / 17 | 3 |
| ilk | 0,2 | −0,12 / −0,69 / 1,26 / 0,556 / 0,611 / 18 | 0 | +0,04 / −0,52 / 1,45 / 0,471 / 0,529 / 17 | 0 |
| ilk | 0,4 | +0,08 / −0,49 / 1,26 / 0,444 / 0,611 / 18 | 0 | +0,24 / −0,32 / 1,45 / 0,294 / 0,471 / 17 | 0 |
| ilk | 0,6 | +0,28 / −0,29 / 1,26 / 0,389 / 0,611 / 18 | 0 | +0,44 / −0,12 / 1,45 / 0,176 / 0,471 / 17 | 0 |
| ilk | 0,8 | +0,48 / −0,09 / 1,26 / 0,167 / 0,444 / 18 | 0 | +0,63 / +0,08 / 1,45 / 0,000 / 0,412 / 17 | 0 |

**Seçim** (yalnız geliştirmede; doğrulama satırları seçimde kullanılmadı)
- Ölçüt: |hata| ≤ 0,5 oranı en yüksek; eşitlikte medyan |hata| en küçük; sonra gecikmesi büyük olan.
- Tüm ızgarada kazanan `ilk` + 0,2: ≤0,5 oranı 0,556, doğrulamada medyan +0,04, ≤0,5 oranı 0,471.
- **Canlı uyumlu `son` ızgarasında** kazanan 0,2: geliştirmede medyan +0,58, ≤0,5 oranı 0,389. Doğrulamada medyan +0,77, ≤0,5 oranı 0,412, n=17.

**Yeni varsayılan** (`spiker_akis.py`, `--sablon v3`): **gecikme 0,2, grup zamanı `son`.**
- Ana ajan kararı: `ilk` ölçütte daha iyi ama canlı uyumlu değil. Arayüzdeki "Olay-önce (canlı uyumlu)" modu bu varsayılanı kullanıyor.
- `ilk` modu `--grup-zaman ilk` / `-GrupZaman ilk` ile seçilebilir, sonradan üretim içindir.
- v2 varsayılanı değişmedi (0,8, son).
- Doğrulandı: v2 çıktısı ve "v3 + son + 0,8" çıktısı önceki dosyalarla birebir aynı.

**Gecikme bütçesi uyarısı:** 0,2 sn yalnız planlanan konuşma zamanı.
- Korumalı modda LLM (≈2,8 sn) ve Piper (≈0,45 sn) bu bütçeye sığmaz; OLCUM_17'de olaydan sese medyan 3,37 sn ölçülmüştü.
- Şablon modunda Piper ≈0,4 sn ve olay tespitinin gecikmesi eklenir.
- Gerçek zamanlı yayında 0,2 sn ancak tespit ve TTS gecikmesi sıfır olursa tutar. Sonradan üretilen demolarda sorun değil.

## 3. Taze segment 540–720 sn (9:00–12:00)

Bu segment hiçbir etiket dosyasında yok ve hiçbir geliştirmede kullanılmadı. **Etiket olmadığı için F1 ya da doğruluk hesaplanmadı.**

### 3a. Hat (`veri_540_720/hat.sh`, arka planda)

| Adım | Süre | Karşılaştırma: 360–540 (12 Ekim) |
|---|---|---|
| extract_v2 (4500 kare, ≈13 kare/sn) | **361 sn** (6 dk 1 sn) | 731 sn |
| saha_kalibrasyon | **449 sn** (7 dk 29 sn) | 589 sn |
| events_v2 | **3 sn** | 2 sn |
| **Toplam** | **813 sn (13 dk 33 sn)**, çıkış kodu 0 | 1322 sn |

180 sn'lik video yaklaşık 4,5 katı sürede işlendi.

### 3b. Zenginleştirme ve takvim

- **Takım kodu sorunu bulundu ve çözüldü.** `events_v2.py` takımları her segmentte ayrı K-means ile kümeliyor.
  - 60–360 ve 360–540'ta A = soluk/karışık forma (Barcelona), B = sarı (Espanyol).
  - 540–720'de kümeler **ters** çıktı: A = sarı (#c7bc4b), B = soluk (#7e6b61).
  - Genel `config_takimlar.json` kullanılsaydı takım adları ters yazılacaktı.
- **Çözüm** (v2.1 parametreleri ve tespit çıktısı değiştirilmeden):
  - `config_takimlar_540_720.json` = `{"A": "Espanyol", "B": "Barcelona"}`, forma rengine göre.
  - `olay_zenginlestir.py --kaynak veri_540_720:veri_540_720 --config config_takimlar_540_720.json --out olaylar_zengin_540_720.json` → 28 olay. Takım adları doğru, konumu boş olan olay yok.
  - `spiker_ozet.py --olaylar olaylar_zengin_540_720.json --config config_takimlar_540_720.json --kaynak veri_540_720:veri_540_720:540:720 --cikti pencere_ozet_540_720.json` → 18 pencere.
  - `takim_kod_cevir.py` → `olaylar_zengin_540_720_kod_genel.json`: A/B kodları genel config ile uyumlu bir türev dosya. Spiker bu dosyayı kullanıyor; 28 olayda takım adı tutarsızlığı 0.
  - `olay_zenginlestir.py` ve `spiker_ozet.py`'ye isteğe bağlı `--kaynak` (ve `--olaylar`, `--config`, `--cikti`) parametreleri eklendi. Parametresiz çıktılar `olaylar_zengin.json` ve `pencere_ozet.json` ile bayt bayt aynı (doğrulandı).
- **Takvim** (v3 olay-önce, gecikme 0,2, son):
  - 23 cümle: 12 tekil olay, 6 birleşik pas, 5 pencere özeti.
  - 28 olayın 25'i temsil ediliyor; kapsama 0,893.
  - Cümle ile olay arası fark ortalama 0,27 sn, en fazla 1,28 sn. 4 sn kuralında ihlal yok.

### 3c. Demolar (Piper)

| Demo | Cümle | Kabul / atılan | Yön ihlali | Olay başta | Süre |
|---|---|---|---|---|---|
| `demo_piper_olayonce_9_00_12_00.mp4` (şablon) | 23 | 23 / 0 (1 tolerans ile) | 0 | 18/18 | 16,8 sn |
| `demo_piper_olayonce_korumali_9_00_12_00.mp4` (gemma3:4b) | 23 | 23 / 0 | 0 | 18/18 | 120,7 sn |

- İkisi de 183 sn (180 + 3 sn kuyruk), h264 + aac, `.vtt` altyazılı.
- **Korumalı:**
  - Model yükleme 8,81 sn, gerçek istemle ısınma 2,74 sn.
  - 18 cümle LLM'den geldi, **5'i şablona döndü (%22)**; toplam 10 yeniden deneme.
  - LLM cümle başına medyan 2,87 sn, en fazla 8,49 sn.
  - Bitince `ollama stop` çalıştı, `ollama ps` boş.
- Sesler dinlenmedi; anlam değerlendirmesi yapılmadı.

### 3d. Segment istatistikleri (`segment_istatistik.py` → `segment_540_720_istatistik.json`)

Etiket okunmadı, F1 hesaplanmadı.

| Ölçüt | 540–720 (taze) | 360–540 (karşılaştırma) |
|---|---|---|
| Olay (PAS / TOP KAYBI) | **28 (21 / 7)**, 9,3 / dk | 39 (27 / 12), 13,0 / dk |
| Olayı başlatan takım | Barcelona: 14 PAS, 3 TK; Espanyol: 7 PAS, 4 TK | Barcelona: 26 PAS, 5 TK; Espanyol: 1 PAS, 7 TK |
| Top tespit edilen kare | %53,1 | %60,7 |
| Top konumu bilinen kare (doldurma sonrası) | %68,3 | %77,9 |
| Topun bir oyuncuda olduğu kare | %25,9 | %32,7 |
| Olay karesinde top "tespit" | 24/28 | — |
| Homografi geçerli (durum 1) | %100 (4500 kare), ortalama hata 0,42 m | %100, 0,66 m |
| Takım izi (A / B) | 1142 (sarı) / 365 (soluk) | 373 (soluk) / 1214 (sarı) |
| Takip | 1526 iz, ortalama iz süresi 2,6 sn; 484 hakem izi oyuncuya çevrildi | 1620 iz; 501 hakem izi çevrildi |
| Filtrelenen sahiplik değişimi | 18 titreme, 6 kısa mesafe, 5 imkânsız hız | 30 / 3 / 3 |

Sarı formalı takım her iki segmentte de çok daha fazla iz alıyor (hakem düzeltmesinin etkisi). Bu takım dağılımını değil, iz parçalanmasını gösteriyor.

## Değişen ve yeni dosyalar

- **Değişenler** (yedek `.bak_20261129d`):
  - `spiker_akis.py`: `--grup-zaman`, `--olaylar`, `--pencere`, `--kaynak`; v3 varsayılanı 0,2 / son.
  - `run_demo.ps1`: `-GrupZaman`, `-Olaylar`, `-Pencere`; `-Gecikme` boşsa geçirilmiyor.
  - `olay_zenginlestir.py`, `spiker_ozet.py`: isteğe bağlı `--kaynak` vb.
- **Yeni kod:** `spiker_ortak_v3.py`, `zamanlama_v4.py`, `segment_istatistik.py`, `takim_kod_cevir.py`, `veri_540_720/hat.sh` (klasör ignore'da).
- **Yeni veri:**
  - `config_takimlar_540_720.json`, `olaylar_zengin_540_720.json`, `olaylar_zengin_540_720_kod_genel.json`, `pencere_ozet_540_720.json`
  - `segment_540_720_istatistik.json`, `zamanlama_v4_sonuc.json`
  - Çizelgeler ve loglar.

## Sınırlar

- Kelime zamanı karakter oranıyla kestirildi. Eşleşme sayısı geliştirmede 18, doğrulamada 17; istatistiksel güç sınırlı.
- Gecikme 0,2 ve `ilk` modu yalnız planlanan zamanı ölçüyor; işlem gecikmeleri dahil değil.
- Taze segmentin doğruluğu bilinmiyor (etiket yok).
- Takım adı eşlemesi forma rengine dayanıyor (sarı = Espanyol, önceki segmentlerle aynı kabul).

## Etiketleme için komut

Bu segmenti etiketlemek için:

```
python etiketleme.py --start 540 --end 720 --out gercek_olaylar_final.csv
```

`etiketleme.py` bu üç parametreyi destekliyor (`--start`, `--end`, `--out`). Komut çalıştırılmadı. Çıktı yeni bir dosya olduğu için mevcut etiket dosyalarını etkilemez.
