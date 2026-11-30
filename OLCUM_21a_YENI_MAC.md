# OLCUM_21a — Yeni maç (İngiltere – Japonya, tactical cam 1080p): mevcut sistem çalışıyor mu?

Tarih: 2026-11-30 · Dal: `v3-temel` (`v2.1` etiketinden) · **Hiçbir eşik/parametre değiştirilmedi, iyileştirme yapılmadı.**
Barcelona videosuyla eşleme yapılmadı; Barcelona yalnızca aynı ölçümlerin karşılaştırma değeri için kullanıldı.

- Video: `videolar/england_japan_tactical_1080p.mp4`. Repoda `videolar/` klasörü yoktu. Kaynak dosya `Downloads\Video\England vs Japan Tactical Cam _ Full Match 0-1 Upset (31_03_2026).mp4` buraya **kopyalandı** (orijinal yerinde duruyor). `videolar/` git'e eklenmedi, `.gitignore`'a yazıldı.
- Ölçüm betiği: `olcum21a_olc.py`. Mevcut hattı olduğu gibi çağırıyor:
  - `extract_v2.py`: yalnızca `VIDEO = "barca_tactical.mp4"` satırı bellekte yeni videoyla değiştirilerek çalıştırıldı. Dosyanın kendisi değişmedi.
  - `saha_kalibrasyon.py --out-dir`
  - `events_v2.py --in-dir --out-dir`: takım kümeleme için. `--in-dir` verildiğinde etiket değerlendirmesi atlandığı için etiket dosyalarına dokunulmadı.
- Ham çıktılar `olcum21a/<kesit>/` altında (`ozet.json`, log'lar, CSV'ler). Görseller `olcum21a_gorseller/` altında.

## 1. Video bilgisi (ffprobe)

| | Yeni maç | Barcelona (karşılaştırma) |
|---|---|---|
| Çözünürlük | 1920×1080 | 1280×720 |
| fps | 25/1, **sabit** (r_frame_rate = avg_frame_rate = 25; 3 farklı 60 sn aralıkta paket süresinin tamamı 0.040 s; 143 931 kare ≈ 5757.24 s) | 25 |
| Süre | 5757.29 s (95:57) | 1704.8 s |
| Codec | H.264 High, yuv420p · ses AAC LC 44.1 kHz stereo 128 kb/s | — |
| Bitrate | video 2.44 Mb/s · toplam 2.57 Mb/s | — |
| Boyut | 1 847 978 840 B (1.72 GiB) | 515 MB |

## 2. Kamera ve yapı
`kontrol_kareleri/` klasörüne her 3 dakikada bir kare alındı (0–5580 s, 32 kare).

- **Kamera:** Tek bir tactical/geniş açı kamerası var. Tribünün üst kısmından, yüksek açıyla çekiyor ve sürekli pan/zoom yapıyor. Ekranda skor tabelası ya da grafik yok. Görüntü Barcelona'dakinden daha yakın: medyan oyuncu kutusu boyu 56–66 px, Barcelona'da 37 px. Köşe vuruşu ve kale önü anlarında kamera kale arkasına doğru dönüyor, sahayı çok eğik görüyor (örnek: 2000 s).
- **Tekrar, yakın çekim, reklam:** Yok. Tüm video kare kare tarandı (ffmpeg sahne skoru, 160 px). 0.2 eşiğini aşan tek bir kesme bile çıkmadı. Belirgin tek tepe **2788.12 s (skor 0.155)**. Diğer tüm tepeler ≤ 0.045 ve kamera hareketinden geliyor.
- **Devre arası:** Videodan kesilmiş. Tek ekleme noktası 2788.12 s.
  - **1. devre:** 0.00 – 2788.08 s (0:00 – 46:28). 0 s karesi başlama vuruşu dizilişi.
  - **2. devre:** 2788.12 s – 5757.29 s (46:28 – 95:57). Ekleme noktasının hemen ardından başlama vuruşu dizilişi geliyor, takımlar taraf değiştirmiş.
  - Videonun son karesinde (5755 s) oyun sürüyor, bitiş düdüğü görülmüyor.
  - Video içinde kesinti olmayan iki oyun durması var: 1440 s (24:00) ve 4320 s (72:00). İkisinde de oyuncular kenar çizgisinde toplanmış; muhtemelen su molası/sakatlık ya da oyuncu değişikliği.
- **Renkler:**
  - İngiltere: beyaz forma, beyaz şort.
  - Japonya: koyu lacivert forma.
  - Kaleciler: biri açık/fosforlu yeşil (2010 s, sağ kale), diğeri sarı (1260 s ve 2805 s karelerinde). Hangi kalecinin hangi takımda olduğu bu ölçümde doğrulanmadı.
  - Hakem ve yan hakemler: pembe-kırmızı forma, siyah şort.
- **Sarı hakem/forma karışıklığı riski:** Bu maçta sarı hakem ya da sarı takım yok. Sarı giyen tek kişi kaleci olduğu için Barcelona'daki türden bir sarı karışıklık beklenmiyor. Ölçümde başka bir karışıklık görüldü: **orta hakem dedektörde "oyuncu" sınıfına düşüyor.** 1000 s kesitinde iz 19, 500/500 karede sınıf 0 (oyuncu). 300 s kesitinde iz 82, 407 karenin hepsinde sınıf 0. Takım kümelemesinde de koyu takıma (Japonya) giriyor. Siyah şort ve koyu tonlar lacivertle karışıyor. Yan hakemler ise çoğunlukla "hakem" sınıfında kalıyor.

## 3. Mevcut sistem bu videoda (parametreler v2.1'deki gibi)
Kesitler: yeni maçın 1. devresinden 300–320 s, 1000–1020 s ve 2000–2020 s (her biri 500 kare). Barcelona'dan 60–180 s (3000 kare).

### 3.1 Oyuncu ve top tespiti

| | yeni 300 | yeni 1000 | yeni 2000 | **Barcelona 60–180** |
|---|---|---|---|---|
| Sahne | orta saha, normal oyun | orta saha, normal oyun | köşe vuruşu, eğik kamera | normal oyun |
| Tespit/kare, toplam (medyan; p10–p90) | 24 (22–25) | 24 (22–27) | 23 (21–26) | 24 (22–26) |
| · oyuncu (sınıf 0) | 22 | 23 | 22 | 20 |
| · kaleci (sınıf 1), ortalama | 0.00 | 0.06 | 0.75 | 0.02 |
| · hakem (sınıf 2), ortalama | 1.61 | 1.35 | 0.24 | 4.41 |
| Oyuncu kutu boyu px (medyan; p10–p90) | 66 (55–89) | 56 (44–79) | 63 (55–75) | 37 (29–51) |
| Benzersiz iz | 89 | 102 | 159 | 1109 (120 s) |
| **Top: ≥1 aday olan kare** | 99.6 % | 100 % | 100 % | 93.1 % |
| Top: güveni ≥ 0.5 aday olan kare | 56.0 % | 81.4 % | 37.2 % | 31.7 % |
| Top izi (events_v2 seçimi, ara doldurma dahil) | 90.6 % | 100 % | 82.4 % | 79.1 % |
| Top izi, yalnızca gerçek tespit | 72.4 % | 93.4 % | 58.0 % | 62.3 % |
| **Top kutusu px, kenar ortalaması (medyan; p10; p90)** | 8.4; 6.0; 10.2 | 6.9; 4.6; 8.0 | 11.8; 7.6; 15.1 | 6.7; 4.9; 10.0 |
| · genişlik × yükseklik medyan | 8.9 × 7.9 | 7.0 × 6.5 | 12.1 × 10.7 | 7.0 × 6.5 |
| **extract_v2 kare/sn, kararlı** (ilk 250 kare hariç) | 3.31 | 3.45 | 3.41 | ≈4.3–4.7 ¹ |
| saha_kalibrasyon kare/sn (model yükleme dahil) | 3.35 | 3.30 | 3.46 | 5.55 |

Top kutusu ölçümünde her karedeki en güvenli aday kullanıldı.

¹ Barcelona ölçümünün ilk ~4 dakikasında aynı anda CPU'da ffmpeg sahne taraması çalıştı. Betiğin kümülatif değeri bu yüzden 4.1 çıktı. Kararlı hız son 1000–2000 karelik bölümden hesaplandı. Yeni maç kesitleri tek başına (temiz) çalıştı.

Yorum:
- **Oyuncu tespiti çalışıyor.** Kare başına tespit sayısı Barcelona ile aynı düzeyde. Yüksek çözünürlük ve daha yakın kamera sayesinde kutular yaklaşık 1.7 kat büyük, iz sayısı çok daha düşük (iz kopması daha az).
- **Yanlış pozitifler var:** Saha maskesi (yeşil) kenar çizgisi dışındaki çim şeridini de saha sayıyor. Teknik alan çizgileri, oturan görevliler ve köşe bayrağı "oyuncu" olarak tespit ediliyor. 300 ve 1000 s kesitlerinde satırların yaklaşık %7'si y2 > 900 bölgesinde. Örnek: `olcum21a_gorseller/yeni_1000.jpg`, iz A76/A191/A203 (teknik alan çizgileri).
- **Kaleci sınıfı neredeyse hiç kullanılmıyor.** Yeşil kaleci (2000 s, iz 15) 182 karede oyuncu, 82 karede kaleci olarak tespit edildi. Düzeltmeden sonra da oyuncu sayıldı.
- **Top adayı her karede var. Kutu boyutu Barcelona ile benzer** (medyan 7–8 px). Köşe vuruşunda kamera yakın olduğu için 12 px'e çıkıyor. Güven, normal oyunda Barcelona'dan yüksek. Ancak köşe vuruşu kesitinde tribün ve reklam panosundaki birçok yanlış top adayı saha maskesinden geçiyor (görselde 0.13–0.48 güvenli adaylar). Homografi de yanlış olduğu için (bkz. 3.2) bu adaylar saha dışı filtresiyle elenemiyor.
- **Hız:** 1080p'de top tespiti için 640 px'lik dilim sayısı 6'dan 8'e çıkıyor. extract_v2 yaklaşık 3.4 kare/sn'ye düşüyor, Barcelona'da ≈4.3–4.7. saha_kalibrasyon da yaklaşık 3.4 kare/sn. İki adım art arda yaklaşık 1.7 kare/sn ediyor: 20 sn'lik kesit yaklaşık 5 dk, tüm maç yaklaşık 23–24 saat (RTX 4050 Laptop).

### 3.2 Saha anahtar nokta modeli ve homografi

| | yeni 300 | yeni 1000 | yeni 2000 | Barcelona 60–180 |
|---|---|---|---|---|
| Model homografisi kabul (≥4 nokta, doğrusal değil, hata ≤ 2 m) | 500/500 | 500/500 | **316/500** (184 yüksek hata) | 3000/3000 |
| Bu karede homografi (durum 1) / önceki kare (2) / yok (0) | 100 / 0 / 0 % | 100 / 0 / 0 % | 96.4 / 3.6 / 0 % | 100 / 0 / 0 % |
| Yeniden izdüşüm hatası m, kabul edilen (medyan; p10–p90) | 0.5 (0.2–1.0) | 0.6 (0.4–0.7) | 0.6 (0.6–1.1) | 0.5 (0.4–0.6) |
| Yeniden izdüşüm hatası m, tüm hesaplananlar (medyan; p90) | 0.5; 1.0 | 0.6; 0.7 | 0.9; 3.0 | 0.5; 0.6 |
| Güvenilir nokta sayısı (medyan) | 12 | 9 | 11 | 13 |
| Çizgi kapsaması, inceltme sonrası (medyan) | 1.0 | 0.7 | **0.3** | 1.0 |
| Kapsaması ≥ 0.6 olan kare | 99.4 % | 99.8 % | **0 %** | 100 % |

- 300 ve 1000 s kesitlerinde homografi doğru. Saha şablonu görüntüdeki çizgilere oturuyor. 1000 s kesitinde kapsama biraz daha düşük (0.65–0.75) ama çizgiler görsel olarak yerinde.
- **2000 s (köşe vuruşu, eğik kamera) kesitinde homografi yanlış, kalite kapısı bunu yakalamıyor.** Anahtar nokta hatası düşük çıkıyor (0.59 m) ve karelerin %96'sı "başarılı" sayılıyor. Ama izdüşürülen ceza sahası ve kale çizgileri görüntüdeki çizgilerle örtüşmüyor. Çizgi kapsaması bütün kesit boyunca yaklaşık 0.30, yani `MIN_COVERAGE = 0.25` eşiğinin hemen üstünde. Model noktaları büyük olasılıkla yanlış şablon noktalarıyla eşliyor. Yeniden izdüşüm hatası bu eşleme içinde tutarlı olduğu için düşük kalıyor. **Bu yüzden "başarılı kare" oranı tek başına güvenilir değil. Bu videoda çizgi kapsaması daha dürüst bir gösterge.** Kontrol görselindeki iki 2000 s karesi (biri kabul edilen, biri reddedilen) aynı sorunu gösteriyor.

### 3.3 Takım kümelemesi (events_v2, varsayılan Lab K-means)

| | yeni 300 | yeni 1000 | yeni 2000 | Barcelona 60–180 |
|---|---|---|---|---|
| İz sayısı A / B | 47 / 26 | 54 / 28 | 62 / 74 | 180 / 887 |
| Küme ortalama rengi (A; B) | koyu gri-lacivert; beyaz | koyu; beyaz | beyaz; koyu | koyu (Barça); sarı |
| Hakemden oyuncuya çevrilen iz | 4 | 4 | 0 | 400 |
| Ortalama iz süresi / medyan | 6.2 / 1.4 s | 5.4 / 1.1 s | 3.1 / 0.4 s | 2.7 / 0.1 s |

- **İki takım ayrılıyor.** Beyazlar (İngiltere) ve lacivertler (Japonya) üç kesitte de ayrı kümelerde, görsellerde oyuncular doğru renge atanmış. Küme numarası kesitten kesite değişebiliyor (2000 s kesitinde A beyaz). Bunun nedeni K-means'in kesit başına ayrı çalışması; her kesitte etiketler yeniden belirleniyor.
- **Koyu takım fazla iz topluyor.** Pembe-siyah giyen orta hakem, yan hakemlerin bir kısmı (1000 s, iz 189), teknik alan çizgisi ve görevli yanlış pozitifleri koyu kümeye düşüyor. 300 ve 1000 s kesitlerindeki A/B dengesizliği (47/26, 54/28) büyük ölçüde buradan geliyor. Köşe vuruşu kesitinde köşe bayrağı ve yan hakem B'ye girmiş, yeşil kaleci oyuncu sayılıp A takımına atanmış.
- Barcelona'daki "sarı takım = hakem" sistematik karışıklığı (400 iz düzeltmesi) bu maçta yok: aynı anda görülen "hakem" sayısı ≤ 1.2.

Örnek görseller (kutular, takım renkleri, top): `olcum21a_gorseller/yeni_300.jpg`, `yeni_1000.jpg`, `yeni_2000.jpg`, `barca_60_180.jpg`.
Çerçeve renkleri: camgöbeği = takım A, mor = takım B, turuncu = kaleci, kırmızı = hakem, yeşil = top adayı. Sol üstteki kare ilgili kümenin ortalama forma rengi.

## 4. Kısa sonuç
1. **Video uygun:** 1080p, sabit 25 fps, tek tactical kamera. Tekrar, reklam ve yakın çekim yok. Devre arası kesilmiş, ekleme noktası 2788.12 s.
2. **Oyuncu ve top tespiti çalışıyor.** Top adayı oranı ve güveni Barcelona'dan daha iyi. Sorunlar: kenar çizgisi dışındaki yanlış pozitifler, kaleci sınıfının neredeyse hiç kullanılmaması, orta hakemin oyuncu sınıfına düşmesi.
3. **Homografi normal kamera açısında iyi** (0.5–0.6 m, kapsama ≥ 0.6 yaklaşık %99). **Köşe vuruşu ve eğik açıda yanlış homografi kalite kapısından geçiyor.** Yeniden izdüşüm hatası bunu göstermiyor, çizgi kapsaması (yaklaşık 0.3) gösteriyor.
4. **Takım ayrımı çalışıyor**, ama hakem ve yanlış pozitifler koyu takıma karışıyor.
5. **Hız:** 1080p'de yaklaşık 1.7 kare/sn uçtan uca (tespit + homografi). Barcelona 720p'de yaklaşık 2.4 kare/sn.

Bu ölçümde iyileştirme yapılmadı, bir sonraki adıma geçilmedi.
