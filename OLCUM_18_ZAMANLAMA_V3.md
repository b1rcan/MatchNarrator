# OLCUM_18 — Olay-önce şablonlar (v3), yön yasağı, ısınma, zamanlama v3, arayüz düzeltmeleri

Tarih: 2026-11-29. Dal: `olcum16-uctan-uca`.

**Kurallara uyum**
- Test seti (ana segmentte 180–360 sn) hiç kullanılmadı.
- `gercek_olaylar.csv` ve `gercek_olaylar_val.csv` yalnızca okundu.
- `events_v2.py` ve v2.1 parametreleri değişmedi.
- `puanlama_kor_anahtar.csv` açılmadı, `puanlama_kor_uret.py` çalıştırılmadı.
- Değiştirilen her dosyanın önce `.bak_20261129c` yedeği alındı.
- Push yapılmadı.
- **Hiçbir ses dinlenmedi.**

**İş bölümü**
- Ajan 1 (fork): madde 1–3 (şablonlar, kurallar, ısınma).
- Ajan 2 (fork): arayüz 5a, 5b, 5d.
- Ana ajan:
  - Ölçüm ve yeni demolar (madde 4).
  - Tarayıcı testleri (5a doğrulaması, 5c, 5b iptal).
  - Rapor ve commit.

## 1. Olay-önce şablonlar (`spiker_sablon_v3.py`)

- Tekil olay ve birleşik pas cümleleri olay kelimesiyle başlıyor; temkin ifadesi ("…gibi görünüyor / duruyor / gibi") sonda kalıyor.
- v1/v2'deki her varyantın v3 karşılığı var: PAS 5, TOP KAYBI 5, birleşik pas 4. Pencere özetleri v2 ile aynı.
- Örnekler:
  - "Pas, Barcelona topu arkadaşına aktarmış gibi görünüyor."
  - "Top kaybı, top Espanyol oyuncusuna geçmiş gibi duruyor."
  - "2 pas art arda, Barcelona yapmış gibi görünüyor."
- Birleşik paslar sayıyla başlıyor. "Art arda 2 pas" yazılsaydı "pas" 4. kelimeye düşüp kuralı bozardı.
- **`olgu_kontrol.py`:**
  - `kontrol(metin, olgu, olay_once=False)` olarak genişletildi.
  - Yeni alanlar `f_olay_basta` (olay kelimesi ilk 3 kelime içinde) ve `g_yon`, yalnızca `olay_once=True` ile ekleniyor.
  - Varsayılan çıktı değişmedi, OLCUM_13/14 sonuçları korunuyor.
- **LLM istemi v3** (`spiker_akis.py` içinde; `spiker_llm_v2.py` değişmedi):
  - `SISTEM_KORUMALI_V3` = v2 kuralları + "olay kelimesi ilk üç kelimede" + "yön, hücum ya da savunma iddiası ekleme".
  - `FEWSHOT_V3` aynı olay-önce örnekleri kullanıyor.
  - Doğrulama = `dogrula` + `olay_basta` + `g_yon`.
- `spiker_akis.py --sablon v2|v3` (varsayılan v2) ve `run_demo.ps1 -Sablon v2|v3`.
  - v2 çıktısı değişmedi; metinler `anlatim_zaman_cizelgesi_v2.json` ile 18/18 aynı.
- Kuru testlerde olay kelimesi ilk 3 kelimede ve temkin ifadesi sonda:
  - 60–180 sn: 15/15
  - 360–530 sn: 19/19

## 2. Yön yasağı

**`g_yon` listesi**
- Yasak kökler:
  - ileri\*, ilerle\* (ilerlet\* dahil), geri / geriye / geriden / geride / gerile\*
  - hücum\* / hucum\*, savunma\* / savun\*, atak\*, kontra\*, ofansif\*, defansif\*, derin\*
  - kale… doğru/yön\*, kaleye
  - sol/sağ kanat\*, yön bildiren sol / sola / soldan / solda / sağ / sağa / sağdan / sağda ("sağlam" ve "sağladı" eşleşmiyor)
  - öne / önden, çapraz\*, dikine
- Büyük İ ve I harfleri doğru küçültülüyor.
- **Karar:** yalın "kanat" ("kanat tarafında") ve "uç bölge" saha eni bölge adı olarak serbest; yalnız "sol kanat" ve "sağ kanat" yasak. Hücum yönü bilinmediği için yön iddiası kesinlikle yasak.

**Üç demonun taraması** (`yon_tarama.py` → `yon_tarama_sonuc.json`, her demo 18 cümle)

| Demo | İhlal | Cümle |
|---|---|---|
| v2 (`demo_piper_1_00_3_00_v2`) | 0 | — |
| hizalı (`demo_piper_hizali_1_00_3_00`) | 0 | — |
| **korumalı** (`demo_piper_korumali_1_00_3_00`) | **1** | **v18 (llm_gemma3:4b): "Espanyol topu yaklaşık 24 metre ilerletmiş gibi duruyor."** → "ilerletmiş" |

Yeni iki demoda (olay-önce, olay-önce korumalı) yön ihlali yok, olay kelimesi 15/15 cümlede başta.

## 3. Isınma

Korumalı modda `spiker_akis.py`, ölçümden önce gerçek istemle (sistem + few-shot + bir örnek cümle) bir ısınma çağrısı yapıyor ve süresini `llm_meta.isinma_sn` olarak kaydediyor.
- Olay-önce korumalı demoda: model yükleme 8,93 sn, ısınma 2,72 sn.

## 4. Zamanlama ölçümü (`zamanlama_v3.py` → `zamanlama_v3_sonuc.json`)

**Nasıl ölçüldü**
- Hepsi şablon modu, gecikme 0,8 sn.
- Piper `noise_w_scale=0`, telaffuz sözlüğü uygulandı (`konusma_metni`).
- **Hata** = anahtar kelimenin ses zamanı − etiket zamanı.
- **Anahtar kelimenin ses zamanı karakter oranıyla kestirildi** (Piper tr_TR-dfki-medium kelime ya da fonem zaman bilgisi vermiyor):
  - t_sn + baş sessizliği + konuşma süresi × (kelimenin karakter konumu / toplam karakter).
- Eşleştirme:
  - Anlatılan her olay (birleşik pasta her pas ayrı) aynı tipte bir etiketle eşleştirildi.
  - Koşul |olay − etiket| ≤ 1 sn, bire bir.
- "Hizalı" yöntem, OLCUM_17'de yalnız geliştirmede seçilen pay 0,1 ile; burada yeniden seçilmedi.
- **Doğrulama seti genişletildi: 6:00–8:50** (360–530 sn, `gercek_olaylar_val.csv`, 41 etiket). Önceki ölçüm yalnız 6:00–7:00'ı kapsıyordu (n=3).

| Yöntem | Set | Eşleşme (etiket) | Medyan | Ortalama | Std | ≤0,5 sn | ≤1 sn | Anahtar ofseti ort. |
|---|---|---|---|---|---|---|---|---|
| Eski hizalamasız (v2) | Geliştirme 1:00–3:00 | 18 (41) | +3,00 | +3,18 | 1,27 | 0,000 | 0,000 | 1,69 sn |
| Hizalı (v2, pay 0,1) | Geliştirme | 18 (41) | −0,32 | −0,87 | 1,35 | 0,556 | 0,667 | 1,69 sn |
| **Olay-önce hizalamasız (v3)** | **Geliştirme** | **18** (41) | **+1,19** | +1,79 | 1,20 | 0,056 | 0,333 | 0,15 sn |
| Eski hizalamasız (v2) | Doğrulama 6:00–8:50 | 16 (41) | +3,30 | +3,79 | 2,20 | 0,000 | 0,063 | 1,73 sn |
| Hizalı (v2, pay 0,1) | Doğrulama | 16 (41) | 0,00 | +0,28 | 2,08 | 0,375 | 0,438 | 1,73 sn |
| **Olay-önce hizalamasız (v3)** | **Doğrulama** | **17** (41) | **+1,38** | +2,21 | 1,72 | 0,059 | 0,412 | 0,15 sn |

**Olay-önce yöntemde hata, cümle türüne göre**

| Set | Tekil olay | Birleşik pas |
|---|---|---|
| Geliştirme | n=6, medyan +0,96, ≤1 sn %50 | n=12, medyan +1,59, ≤1 sn %25 |
| Doğrulama | n=5, medyan +0,76, ≤1 sn %60 | n=12, medyan +2,36, ≤1 sn %33 |

**Yorum**
- Olay-önce şablon, kelimenin cümle içindeki ofsetini 1,7 sn'den 0,15 sn'ye indiriyor. Medyan hata yaklaşık **+3,0–3,3 sn'den +1,2–1,4 sn'ye** düşüyor ve bu, hiçbir cümlenin olaydan önce başlamadığı, canlı yayınla uyumlu bir yöntem.
- Tekil olaylarda kalan +0,8–1,0 sn hata neredeyse tamamen tasarımdan geliyor: 0,8 sn gecikme + 0,15 sn kelime ofseti − 0,1–0,2 sn tespit farkı (olay zamanı − etiket).
- Birleşik paslarda hata daha büyük. Cümle son pasa göre zamanlanıyor; önceki paslar ölçüme 2–4 sn geride giriyor, 4 sn kuralıyla itilen cümleler de buna ekleniyor.
- Hizalı yöntem medyanda daha iyi, ama cümleler olaydan önce başladığı için yalnız sonradan üretim için geçerli.
- **Eşleşme sayısı:**
  - Doğrulamada 16–17, geliştirmede 18 eşleşme var. "Onlarca" hedefine yalnız sınırda ulaşıldı.
  - Sınırlayan, olay tespitinin duyarlılığı (doğrulama F1 0,475) ve takvim kapsaması (360–530'da 37 olaydan 29'u temsil ediliyor, kapsama 0,784).
  - Test seti kullanılmadan doğrulama etiketleri en fazla 540 sn'ye kadar gidiyor.

### 4d. Yeni demolar

| Demo | Cümle | Kabul / atılan | Tolerans ile kabul | Toplam süre |
|---|---|---|---|---|
| `demo_piper_olayonce_1_00_3_00.mp4` (v3 şablon) | 18 | 18 / 0 | 0 | 30,4 sn |
| `demo_piper_olayonce_korumali_1_00_3_00.mp4` (v3 korumalı, gemma3:4b) | 18 | 18 / 0 | 2 (v14 0,19 sn, v16 0,08 sn) | 107,5 sn |

**Olay-önce korumalı**
- 14 cümle LLM'den (`llm_gemma3:4b_v3`) geldi, **4'ü şablona döndü (%22)**: v01, v08, v09, v18. Toplam 8 yeniden deneme.
  - Karşılaştırma: v2 korumalıda dönüş 1/18'di. Yeni kurallar daha katı.
- LLM cümle başına medyan 2,9 sn, en fazla 8,1 sn. Piper ortalama 0,32 sn.
- Cümlelerin anlamı değerlendirilmedi.
- Gözlemler:
  - v07 ve v13'te "2 pas kısa sürede gerçekleşti, top Barcelona oyuncularında gibi" cümlesinin ilk yarısı temkin ifadesi içermiyor. Kural yalnız şablonda temkin ifadesi varsa uygulanıyor.
  - v04'te "kazanmış" yerine "elde etmiş" kullanılmış.

## 5. Arayüz düzeltmeleri

- **5a. `/olaylar` doğrudan açılınca boş kalması**
  - Taze tarayıcı oturumunda `/olaylar` ve `/olcumler` **2 sn içinde** içerikle açılıyor (Playwright ile doğrulandı).
  - `/olaylar/_stcore/health` ve `/host-config` 404'leri zararsız; istemci sonra kök yola düşüyor.
  - Önceki boşluk büyük olasılıkla dosya değişikliği sırasındaki ekran görüntüsü zamanlamasıydı; hata yeniden üretilemedi.
  - Yine de sağlamlaştırıldı: `ortak.varsayilanlar()` her sayfada session_state'i `setdefault` ile başlatıyor, widget değerleri state'ten geliyor, silinmiş bir klip ya da geçersiz bir satır seçimi kalmıyor.
- **5b. Arka planda üretim** (`arayuz/uretim.py`)
  - `@st.cache_resource` ile sunucu genelinde tek bir süreç kaydı tutuluyor. `run_demo.ps1` `Popen` ile başlatılıyor ve çıktısı `arayuz_calisma/<etiket>.log` dosyasına yazılıyor (bu klasör `.gitignore`'a eklendi).
  - `st.fragment(run_every=2)` iki saniyede bir log'u ve `[k/3]` adımını st.progress ile gösteriyor.
  - "İptal" = `taskkill /PID <pid> /T /F`. Aynı anda ikinci üretim başlatılamıyor.
  - **Tarayıcı testi (Chatterbox, 60–75 sn):**
    - 16 sn boyunca sayfa duyarlı kaldı: her 2 sn'de bir DOM sorgusu 7–15 ms'de yanıtlandı, menü ve alanlar kullanılabilir durumdaydı, "Üret" düğmesi devre dışıydı, aşama "[2/3] tts_uret.py (chatterbox)" olarak görünüyordu.
    - İptal'den sonra "Üretim iptal edildi. Yarım kalmış çıktı dosyaları diskte kalabilir." mesajı göründü.
    - `run_demo`, `tts_uret` ya da `tts_venv` süreci kalmadı; GPU 0 MiB'e döndü.
    - İptal testinin yarım dosyaları silindi.
- **5c. "Üret" düğmesi, gerçek tarayıcı testi (Piper, 60–75 sn, olay-önce)**
  - **Başarılı.** Tıklamadan sonra panel [1/3] → [2/3] → [3/3] olarak ilerledi; üretim 3,9 sn'de bitti (tarayıcıda yaklaşık 8 sn).
  - `demo_piper_ui_olayonce_20261129_154314.mp4` (18 sn, 2 cümle, `.vtt` ile) üretildi ve **otomatik olarak seçildi**.
  - Ekran görüntüleri: `arayuz_ekran_uret.png`, `arayuz_ekran_iptal_once.png`.
- **5d. Zamanlama modu**
  - Yan panelde radio: "Olay-önce (canlı uyumlu)" → `-Sablon v3 -Hizalama baslangic`; "Hizalı (yalnız sonradan üretim)" → `-Sablon v2 -Hizalama anahtar -Pay <p>` (varsayılan 0,1).
  - Pay ve "canlı yayında kullanılamaz" uyarısı yalnız hizalı modda görünüyor.
  - Etiket biçimi `ui_<mod>_<zaman>`.
- `arayuz/UML_KAYNAK.md` güncellendi: yeni widget'lar, arka plan süreci, iptal, `-Sablon` / `-Cikti`, session_state anahtarları.

## Sınırlar

- Ses kalitesi, telaffuz ve görüntüyle eşleşme dinlenmedi ya da izlenmedi.
- Kelime zamanı karakter oranıyla kestirildi; gerçek ölçüm değil.
- Doğrulamada eşleşme sayısı 16–17, istatistiksel güç sınırlı.
- Konsol logunda `spiker_akis.py`'nin "yazildi:" satırı mutlak yol içeriyor (JSON'lara girmiyor).
- 5c testinin çıktıları (`*ui_olayonce_20261129_154314*`) diskte duruyor; commit'e eklenmedi.
