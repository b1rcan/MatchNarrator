# Analiz hattı: `analiz.py` (entegrasyon; yeni ölçüm yok)

Tarih: 2026-12-11 · Dal: `v3-temel`. Bu belge ve kod kilitli olay testinden **önce** commit'lenir.

## Komut

```
.venv\Scripts\python.exe analiz.py <video> --kurulum <kurulum_json> --aralik <bas_sn> <bit_sn> --cikti <klasor>
```

Çıktı klasörü boş ya da yok olmalı (`--uzerine` ile üstüne yazılır). Ana çıktı `olaylar.csv`: `events.csv` sütunları + `kimden_takim`, `kime_takim` (A/B; kaleciler kendi takımında, 2026-12-12 düzeltmesinden önce boştu). Ayrıca `analiz_bilgi.json` (model, SHA'lar, M3 tabanı, süreler, git) ve ara dosyalar (`players.csv`, `players_ham.csv`, `ball_candidates.csv`, `homography.csv`, `top_izi.csv`, `teams_m3.csv`, `izler_m3.csv`, `events_v2_log.txt`, events_v2'nin kendi çıktıları).

## Ne yapıyor (hepsi ön kayıtlı parçalar)

| Adım | Kaynak | Not |
|---|---|---|
| Kilit | `test_kilidi.kilit_kontrol` (aralık), `kare_kilitli` (her kare ve kurulum örnek kareleri) | Aralık kilide değerse hiçbir kare okunmadan durur. |
| Oyuncu/kaleci/hakem | `best.pt` + BoT-SORT, `extract_v2.py` ayarları (sabitler dosyadan okunur), saha içi ayak, forma rengi | `extract_v2.py`'den farklı olarak video ve aralık parametreli. |
| Top adayları | `TOP_MODEL_SECIM_KURALI.md` (`8505f6e`): yükseklik ≥ 1000 px → B2 (sınıf 0), aksi halde `best.pt` (sınıf 3); dilim 640/128, imgsz 640, conf 0,10 | İki modelin de SHA-256'sı denetlenir. |
| Homografi | `olcum22_top.Homografi` (`saha_kalibrasyon.py` mantığının kopyası) | |
| Takım/rol: **M3** | `TAKIM_YONTEM_KILIDI.md`: kurulum örneklerinden M1/M2 varyantları; taban LOO ile (eşitlikte liste sırası); kutu başına karar = aynı izin ±2 sn penceresinde `ts.oy_bol` | Kurulum dosyası dondurulmuşsa (`etiket_hash.txt`) hash'i denetlenir. |
| Top izi + **Aday A** | `olcum23_iz.top_izi_k`, `olcum23_top.a_param` (`471fdd8`) | `top_izi.csv` |
| Olay motoru (v2.1) | `events_v2.py --in-dir/--out-dir --teams teams_m3.csv --top-izi top_izi.csv --m3-roller` | Olay parametrelerine dokunulmadı. `--m3-roller`: aşağıdaki tutarlılık düzeltmesi. |

**M3'ün olay motoruna bağlanışı:**

- M3 her kutuya bir sınıf verir (A_takimi, B_takimi, A_kaleci, B_kaleci, hakem, yanlis_tespit).
- Bir izin içinde M3 kararı değişirse iz o noktadan alt izlere bölünür (yeni kimlik = eski × 1000 + parça no; eşleme `izler_m3.csv`).
- Rol → `class_id`: takım 0, kaleci 1, hakem 2. `yanlis_tespit` kutuları atılır.
- Takım → `teams_m3.csv` (A = 0, B = 1; kaleciler `rol=gk`). Hakemler CSV'de yok.
- ~~v2.1 davranışı gereği kaleciler takımsız~~ → **2026-12-12 tutarlılık düzeltmesi** (`--m3-roller`): A_kaleci → A, B_kaleci → B takımı olarak sahipliğe girer; M3'ün hakem dediği izler sahiplik dışı; K-means ve v2.1 hakem→oyuncu kuralı bu modda kapalı. Aşağıya bakın.

**Bilinen etkileşimler (bağımsız denetimden):**

- ~~**Hakem kuralı M3'ü ezebilir.**~~ (2026-12-12'den beri `--m3-roller` ile kapalı; `analiz.py` hakem izi oyuncuya dönerse durur.) events_v2'nin v2.1 hakem kuralı ("bir takım renginde aynı anda > 1,5 hakem → hepsi oyuncu") M3'ün "hakem" dediği izleri oyuncuya çevirebilir. Bu izler `teams_m3.csv`'de olmadığı için K-means takımını alır; K-means numarası M3'ün A=0/B=1 numarasıyla hizalı değildir. v2.1 parametrelerine dokunulmadığı için bu durum engellenmiyor. `analiz.py` böyle izleri sayıp uyarıyor ve `analiz_bilgi.json`'a (`m3_hakem_oyuncuya_cevrilen_iz`) yazıyor. İng–Jap değerlendirmesinde M3'ün oyuncu→hakem karışıklığı 0 olduğu için olasılık düşük; Barcelona'da (A → hakem 11/59) gerçek risk.
- **İz bölme**, aynı oyuncunun M3 etiketi değişen iki parçasını farklı kimliklere ayırır. Kısa ve yakın parçalar v2.1'in "aynı kişi, ID değişimi" kuralıyla yine birleşebilir; uzak olanlar birleşmez.
- ~~**Kaleci takımı kullanılmıyor**~~ (2026-12-12'den beri kullanılıyor: `--m3-roller`).
- **Aday A'nın oyuncu kutuları:** `.track()` yalnız onaylanmış izlerin, Kalman ile düzeltilmiş kutularını verir. İzleyici bir karede hiç iz döndürmezse kare "oyuncusuz" sayılır. Bu kare sayısı `analiz_bilgi.json`'a (`bos_kutu_kare`) yazılıyor. Etkinin yönü: biraz daha erken iz bırakma.
- **M3 tabanı her çalıştırmada yeniden hesaplanıyor** (kilit kuralı böyle). Değerlendirmedeki tabandan (`takim_degerlendirme.json`) farklı çıkarsa uyarılıyor ve kayda geçiyor. İng–Jap'ta dört varyant LOO'da eşit; taban liste sırasıyla M1_knn.
- **Eksik kurulum**, `takim_degerlendir.py`'deki gibi yalnız `--eksik-kurulum` ile kabul ediliyor (Barcelona kurulumu eksik).
- **Kayıt:** `analiz_bilgi.json` git commit'ini, kirli dosyaları (`git_kirli`) ve hat kodunun SHA-256'larını içeriyor.

**`events_v2.py` değişiklikleri:** (1) isteğe bağlı `--top-izi CSV` girdisi; (2) isteğe bağlı `--m3-roller` (aşağıda). İlki için: Top seçimleri (interpolasyondan önce) dışarıdan alınır; doldurma, sahiplik ve olay adımları ile bütün parametreler aynı. Seçenek verilmezse davranış eskisiyle aynı.

**Değerlendirmeden farklar (bilinen):**

- M3 değerlendirmesinde (`takim_degerlendir.py`) her GT penceresi için izleyici sıfırdan başlatılıyordu. Burada izleyici aralık boyunca süreklidir; ±2 sn penceresi aynı izin kutularından kurulur.
- OLCUM_23'te A için oyuncu kutuları `olcum23_oyuncu.py` ile `.predict()` sonucundan (saha filtresiz) alınmıştı. Burada `.track()` kutuları (saha filtresiz) kullanılıyor; dedektör ve eşik aynı.

**Anlatım hattı:** spiker, TTS ve video birleştirme betikleri (`spiker_akis.py`, `tts_uret.py`, `video_birlestir.py`) bu dalda (`v3-temel`) yok; `main` dalında. Bu yüzden `analiz.py` `olaylar.csv`'de duruyor. İstenirse ayrı bir iş olarak bu dala alınabilir.

## Tutarlılık düzeltmesi: `--m3-roller` (2026-12-12, ayar değil)

Neden: M3 rolleri ve takımları belirliyor, ama v2.1 olay motoru (a) kalecileri takımsız saydığı için kaleciye/kaleciden geçişleri `DEGISIM (takim belirsiz)` yapıyor, (b) kendi K-means/hakem kuralıyla M3'ün hakem kararını ezebiliyordu. Bu, M3'ü kullanan hattın kendi içinde tutarsızlığı; olay parametresi değil.

`events_v2.py --m3-roller` (yalnız `--teams` ile; `analiz.py` her zaman verir):

- Sınıf = `players.csv`'deki M3 rolü (0 oyuncu, 1 kaleci, 2 hakem). Takım = `teams_m3.csv`; kaleciler dahil (A = 0, B = 1).
- Hakem (2) takımsız ve sahiplik dışı (sahiplik zaten yalnız sınıf 0/1).
- K-means takım kümelemesi ve v2.1 hakem→oyuncu kuralı (`REF_KEEP_RATIO`, `MAX_REF_CONCURRENT`) uygulanmaz.
- Sınıf 0/1 bir iz `teams_m3.csv`'de yoksa ya da kaleci rolü sınıfla uyuşmazsa durur. `analiz.py` sonradan M3 hakemi oyuncu sınıfına dönmüşse veya `teams.csv` M3 takımlarından saparsa durur.
- Olay parametreleri (`POSS_DIST`, `MIN_RECEIVE_FRAMES` vb.), sahiplik ve olay adımları aynı.
- Bayrak verilmezse davranış değişmez: duman testi ara dosyalarıyla bayraksız koşu (`--teams --top-izi`) `events.csv`, `ball_track.csv`, `possession.csv`, `teams.csv`, `players_fixed.csv`, `events_adaylar.csv` dosyalarında önceki çıktıyla bayt bayt aynı. v2.1 tabanı (K-means, `--teams` yok) bu koddan hiç geçmez.

`DEGISIM (takim belirsiz)` bu modda yalnız takımı bilinmeyen bir iz kalırsa çıkabilir; sınıf 0/1 izlerin hepsi takımlı olduğundan pratikte çıkmaz.

## Sınamalar

**`--top-izi` eşdeğerliği** (duman testi verisiyle, CPU): Aday A kapalıyken `top_izi_k`'dan üretilen seçimler `--top-izi` ile verildiğinde `events.csv`, `possession.csv` ve `events_adaylar.csv` yerleşik izle bayt bayt aynı. `ball_track.csv`'de yalnız 1e-13 px düzeyinde kayan nokta farkı var (float32/float64).

**Duman testi** (kilitsiz, 1. devre): İng–Jap 1200–1260 sn (kare 30000–31500), commit `8505f6e` üstünde, scratchpad'e.

```
.venv\Scripts\python.exe analiz.py videolar/england_japan_tactical_1080p.mp4 --kurulum olcum_setleri/kurulum_eng_jpn.json --aralik 1200 1260 --cikti <scratchpad>
```

| Ölçü | Değer |
|---|---|
| Top modeli | B2 (1920×1080 → kural) |
| M3 tabanı | M1_knn (LOO: dört varyant da 0,962; eşitlikte liste sırası) |
| Oyuncu izi | 303 ham iz → M3 bölmesiyle 316 |
| Top adayı | 1777 |
| Top seçilen kare (A'lı iz) | 876/1500; doldurma sonrası 1162/1500 |
| Topun bir oyuncuda olduğu kare | %37,1 |
| **Olay** | **6**: PAS 2, DEGISIM (takim belirsiz) 4. TOP KAYBI 0 |
| Süre | kare döngüsü 327 sn (4,6 kare/sn), toplam 346 sn |

- 4 "takım belirsiz" olayın hepsi aynı İngiltere kalecisi izini içeriyor: M3 onu `A_kaleci` diyor, v2.1 kalecileri takımsız sayıyor.
- Bu kesitte A kuralı tetiklenmedi: A açık ve kapalı izler aynı 876 kareyi seçti.
- Karşılaştırma için aynı B2 adaylarıyla, ham oyuncu dosyası ve v2.1 varsayılanlarıyla (K-means takım, A'sız yerleşik iz) `events_v2.py` çalıştırıldı: 6 PAS. Fark kaleci izinin rolünden geliyor.
- Kutu düzeyinde M3 dağılımı: 37 955 kutunun 4740'ı hakem, 1651'i kaleci. Dedektörün kendisi 3029 kutuya hakem diyordu. M3'ün oyunculardan bir kısmını hakem saydığı görülüyor. Bu kesitte etiket yok; doğruluğu ölçülmedi. Yöntem kilitli olduğu için değiştirilmedi.
- Bu bir duman testidir: kod uçtan uca çalışıyor ve çıktı biçimi doğru. Olay doğruluğu ölçülmedi.
- **Tekrar (commit'li kodla):** denetim düzeltmelerinden sonra `2d42311` üstünde, çalışma ağacı temizken (`git_kirli` boş) yeniden çalıştırıldı. `olaylar.csv` ilk koşuyla bayt bayt aynı (6 olay). Ayrıca `bos_kutu_kare` 0, M3 hakeminden oyuncuya çevrilen iz yok, süre 338 sn.
- **Tekrar (`--m3-roller`, 2026-12-12):** `e5bce87` üstünde, çalışma ağacı temizken (`git_kirli` boş), aynı komutla. **Olay 6: PAS 6, DEGISIM 0, TOP KAYBI 0** (önce PAS 2 + DEGISIM 4). Önceki 4 DEGISIM'in hepsi İngiltere kalecisi izi (208000) ile A takımı oyuncuları arasındaydı; kaleci artık A takımında olduğu için PAS oldular. Olay zamanları ve kimden/kime aynı. Ara dosyalar (`players.csv`, `ball_candidates.csv`, `top_izi.csv`, `teams_m3.csv`, `homography.csv`) önceki koşuyla bayt bayt aynı; `events.csv`, aynı ara dosyalarla `events_v2.py --m3-roller` hızlı koşusuyla aynı. Topun bir oyuncuda olduğu kare %37,1 (değişmedi: bu kesitte M3 hakemi zaten sahiplikte değildi). `m3_hakem_oyuncuya_cevrilen_iz` boş, takımlı kaleci izi 76. Süre 724 sn (kare döngüsü 648 sn, 2,3 kare/sn): öncekinin (338 sn) iki katı; kod aynı olduğundan makine yükü/ısınma (ölçülmedi). Bu bir duman testidir; doğruluk ölçülmedi.

## Kilitli test sırası

1. Kilitli aralıklar insan tarafından etiketlenir: `olay_etiket_test.py` (`TEST_KILIDI_ETIKET.md`). Çıktı `gercek_olaylar_engjpn_test.csv`, SHA-256'sı ile commit'lenir.
2. **Etiketleme bitip commit'lenmeden `analiz.py` kilitli aralıklarda çalıştırılmaz.** `kilit_kontrol` zaten durdurur; kilidin açılması ayrı bir belge ve karar gerektirir (`TEST_KILIDI.md` kural 2–3).
3. **Kapandı (2026-12-12): `TEST_KILIDI_PUANLAMA.md`** (kilit açma koşulu, puanlama kuralı, v2.1–v3 karşılaştırması). Eski not: Depoda kilidi açan bir yol ve etiketleri puanlayan bir betik yok. Testten önce, kilit açma koşulu ve puanlama kuralı (tolerans, tip eşleşmesi, takım belirsiz olayların sayılışı, aralık başına rapor) yeni bir belgeyle ön kayda alınmalı. Kilit açıldıktan sonra kodu değiştirmek ön kaydı bozar.

## Anlatım: `--anlatim` (2026-12-13; algılama değişmedi)

Nihai test kullanıldıktan sonra eklendi. Algılama ve olay adımlarına dokunmaz; `olaylar.csv` ve `analiz_bilgi.json` yazıldıktan sonra yalnız bitmiş çıktıları okur. Kod: `anlatim_hatti.py` (tek başına da çalışır: `anlatim_hatti.py <cikti_klasoru>`).

```
.venv\Scripts\python.exe analiz.py <video> --kurulum <kurulum_json> --aralik <bas> <bit> --cikti <klasor> --anlatim [--anlatim-mod korumali|sablon] [--anlatim-model gemma3:4b] [--takim-adlari "İngiltere,Japonya"]
```

| Adım | Betik (ayarları değişmedi) | Çıktı (`<cikti>/anlatim/`) |
|---|---|---|
| 1 | `olay_zenginlestir.py` (konum, mesafe, bölge, güven) | `olaylar_zengin.json` |
| 2 | `spiker_ozet.py` (10 sn pencere özetleri, sahiplik oranı) | `pencere_ozet.json` |
| 3 | `spiker_akis.py --sablon v3 --mod korumali` (olay-önce şablon + Ollama gemma3:4b, doğrulama, şablona geri dönüş; varsayılan gecikme 0,2 sn, grup zamanı "son") | `anlatim_zaman_cizelgesi.json` |
| 4 | `tts_uret.py --backend piper` (telaffuz sözlüğü + tr_TR-dfki-medium, CPU) | `tts_cikti_piper/`, `anlatim_zaman_cizelgesi_piper.json` |
| 5 | `video_birlestir.py` (aralık kesimi, ses karışımı, orijinal ses %25, .vtt) | `anlatim_ham.mp4`, `anlatim_ham.vtt` |
| 6 | ffmpeg `subtitles` (altyazı videoya yakılır) | `anlatimli.mp4`, özet `anlatim_bilgi.json` |

Hatta yapılan değişiklikler (yalnız anlatım tarafı):
- Takım adları: `takim_config.py`. `MN_TAKIM_CONFIG` ortam değişkeni verilmezse `config_takimlar.json` (Barcelona/Espanyol) kullanılır ve LLM istemi, few-shot örnekleri ve şablon çıktısı birebir aynı kalır (sınandı: `spiker_akis.py` varsayılan çıktısı izlenen `anlatim_zaman_cizelgesi.json` ile aynı, 18/18 cümle). `--anlatim` adları kurulum json'undaki `takim_A`/`takim_B`'den ya da `--takim-adlari`'ndan alır; istem ve örneklerdeki geliştirme adları bunlarla değiştirilir.
- `tts_uret.py --cikti-dir`: çıktılar proje kökü yerine verilen klasöre yazılır (verilmezse eski davranış).
- `--anlatim` koşulları (25 fps, tam saniye aralık) GPU işinden önce denetlenir; aralık test kilidine değerse anlatım da durur.

**Demo (kilitsiz, İng–Jap 1. devre 20:00–23:00, 1200–1380 sn):** `demo_engjpn_1200_1380/` (analiz çıktısı izlenmez; anlatım metinleri ve özetler izlenir, mp4 dosyaları yerelde).
- Analiz: 21 olay (16 PAS, 5 TOP KAYBI), 116 dk (0,6–0,7 kare/sn; bu koşuda makine yüklüydü).
- Anlatım: 22 cümle (9 olay, 4 pas grubu, 9 pencere özeti), 19'u LLM, 3'ü şablona geri dönüş; videoya 21'i girdi (1'i önceki sesle çakıştığı için atıldı). Süre 264 sn: LLM 181 sn (yükleme 63 + ısınma 35 dahil), Piper 29 sn (RTF 0,13), birleştirme 27 sn, altyazı 25 sn.
- Çıktı: `demo_engjpn_1200_1380/anlatim/anlatimli.mp4` (183 sn, h264 + aac, altyazı yakılı).
- Bu demo bir ölçüm değildir; anlatım metinleri insan tarafından puanlanmadı. Bazı LLM cümleleri doğru ama yavan ("İngiltere bu bölümde 0 pas yaptı…"), bazılarında temkinli ifade düşmüş; bu teste göre ayar yapılmadı.
