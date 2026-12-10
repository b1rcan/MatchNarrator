# OLCUM_22 - Top tespiti (ham dedektor ve sistem top izi)

**Yontem.** GT: olcum_setleri/top_gt.csv (x,y videonun kendi pikseli; emin_degil karesi gorunur ve gorunmuyor paydalarindan cikarildi, sayisi: {'barcelona': 1, 'eng_jpn': 0}). Orneklem: ornek_top.csv (zaman_* ve duran_top_* tabakalari). Ham dedektor: extract_v2.py'deki top dedektoru birebir (best.pt, sinif 3, supervision InferenceSlicer 640x640/overlap 128x128, imgsz 640, conf 0.1, device 0); GT karesinde en yuksek guvenli aday = tahmin, aday yoksa top yok; saha maskesi uygulanmaz (ek satir 'ham+saha maskesi' extract_v2'nin saha-ici suzgecini uygular). Sistem: extract_v2 aday uretimi (saha maskesi suzgeci) -> saha_kalibrasyon.py homografisi (cizgi inceltmeli, kare basina) -> events_v2.py top izi (saha disi eleme, fiziksel arama penceresi PENCERE_TABAN_M + MAX_BALL_SPEED_MS*dt, TOP_KAYIP_SN sonrasi DOGRULAMA_KARE ile yeniden yakalama, beyaz nokta kurali, MAX_INTERP_GAP dogrusal doldurma). Bu betikler modul seviyesinde calistigi icin fonksiyon olarak cagrilamadi; ilgili kod AYNEN kopyalandi (satir araliklari olcum22_top.py basinda), sabitler kaynak dosyalardan ast ile okundu. Her GT karesi icin +-3 sn penceresi sirali islendi (cakisan pencereler birlestirildi; parca sayisi {'barcelona': 38, 'eng_jpn': 135}, toplam kare {'barcelona': 15326, 'eng_jpn': 21577}); homografi ve iz her parca basinda sifirdan baslar (iz 'kayip'). Oyuncu tespiti/takip bu olcum icin gerekmedigi icin calistirilmadi. Isabet = tahmin GT'ye <= esik px; yanlis yer = tahmin var ama > esik; kacirma = tahmin yok; uc oran toplami 1. t_1080 = t * (video_yuksekligi/1080): Barcelona 720p icin 5 px -> 3.33 px, 10 px -> 6.67 px; Ing-Jap 1080p icin degismez. Wilson %95 araliklari pay/payda uzerinden. Kirpilan pencere yok (hicbir +-3 sn penceresi kilitli araliga degmedi). Tarama sureleri (sn): {'barcelona': 2993.9210393428802, 'eng_jpn': 8590.090326547623}. Esdegerlik testi (top izi): mevcut calismalarin (olcum21a/*) ball_candidates.csv + homography.csv girdisiyle top_izi() cikti ball_track.csv ile kare kare karsilastirildi: barca_60_180: 3000 karede 0 fark; yeni_300: 500 karede 0 fark; yeni_1000: 500 karede 0 fark; yeni_2000: 500 karede 0 fark. Tarama asamasi (aday + homografi, Barcelona 40 kare): mevcut calismada 58 aday, bende 58; yalniz-referans 0, yalniz-benim 0; homografi durum farki 0 kare, homografi matrisi maks mutlak fark 9.09e-13. Ing-Jap 1080p tarama (40 kare, olcum21a/yeni_300): referans 105 aday satiri, bende 105; yalniz-referans 0, yalniz-benim 0; homografi durum farki 0, matris maks fark 9.09e-13.

## Esik: 10 px (videonun kendi pikseli)

### Tum ornekler (150/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 10.0 | ham dedektor | 96 | 45/96 = %46.9 [%37-%57] | 43/96 = %44.8 [%35-%55] | 8/96 = %8.3 [%4-%16] | 45/53 = %84.9 [%73-%92] | 406.8 |
| barcelona | 1280x720 | 10.0 | sistem (iz) | 96 | 64/96 = %66.7 [%57-%75] | 14/96 = %14.6 [%9-%23] | 18/96 = %18.8 [%12-%28] | 33/53 = %62.3 [%49-%74] | 148.2 |
| barcelona | 1280x720 | 10.0 | ham+saha maskesi (ek) | 96 | 45/96 = %46.9 [%37-%57] | 41/96 = %42.7 [%33-%53] | 10/96 = %10.4 [%6-%18] | 45/53 = %84.9 [%73-%92] | 406.8 |
| eng_jpn | 1920x1080 | 10.0 | ham dedektor | 128 | 77/128 = %60.2 [%51-%68] | 51/128 = %39.8 [%32-%49] | 0/128 = %0.0 [%0-%3] | 22/22 = %100.0 [%85-%100] | 577.5 |
| eng_jpn | 1920x1080 | 10.0 | sistem (iz) | 128 | 71/128 = %55.5 [%47-%64] | 56/128 = %43.8 [%35-%52] | 1/128 = %0.8 [%0-%4] | 22/22 = %100.0 [%85-%100] | 546.4 |
| eng_jpn | 1920x1080 | 10.0 | ham+saha maskesi (ek) | 128 | 77/128 = %60.2 [%51-%68] | 50/128 = %39.1 [%31-%48] | 1/128 = %0.8 [%0-%4] | 22/22 = %100.0 [%85-%100] | 605.4 |

### Yalniz duran_top tabakasi (15/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 10.0 | ham dedektor | 7 | 2/7 = %28.6 [%8-%64] | 5/7 = %71.4 [%36-%92] | 0/7 = %0.0 [%0-%35] | 7/8 = %87.5 [%53-%98] | 406.8 |
| barcelona | 1280x720 | 10.0 | sistem (iz) | 7 | 4/7 = %57.1 [%25-%84] | 2/7 = %28.6 [%8-%64] | 1/7 = %14.3 [%3-%51] | 7/8 = %87.5 [%53-%98] | 82.9 |
| barcelona | 1280x720 | 10.0 | ham+saha maskesi (ek) | 7 | 2/7 = %28.6 [%8-%64] | 4/7 = %57.1 [%25-%84] | 1/7 = %14.3 [%3-%51] | 7/8 = %87.5 [%53-%98] | 427.7 |
| eng_jpn | 1920x1080 | 10.0 | ham dedektor | 15 | 10/15 = %66.7 [%42-%85] | 5/15 = %33.3 [%15-%58] | 0/15 = %0.0 [%0-%20] | - | 518.4 |
| eng_jpn | 1920x1080 | 10.0 | sistem (iz) | 15 | 7/15 = %46.7 [%25-%70] | 8/15 = %53.3 [%30-%75] | 0/15 = %0.0 [%0-%20] | - | 389.9 |
| eng_jpn | 1920x1080 | 10.0 | ham+saha maskesi (ek) | 15 | 10/15 = %66.7 [%42-%85] | 5/15 = %33.3 [%15-%58] | 0/15 = %0.0 [%0-%20] | - | 518.4 |

### duran_top haric (zaman tabakasi, 135/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 10.0 | ham dedektor | 89 | 43/89 = %48.3 [%38-%59] | 38/89 = %42.7 [%33-%53] | 8/89 = %9.0 [%5-%17] | 38/45 = %84.4 [%71-%92] | 410.8 |
| barcelona | 1280x720 | 10.0 | sistem (iz) | 89 | 60/89 = %67.4 [%57-%76] | 12/89 = %13.5 [%8-%22] | 17/89 = %19.1 [%12-%28] | 26/45 = %57.8 [%43-%71] | 157.2 |
| barcelona | 1280x720 | 10.0 | ham+saha maskesi (ek) | 89 | 43/89 = %48.3 [%38-%59] | 37/89 = %41.6 [%32-%52] | 9/89 = %10.1 [%5-%18] | 38/45 = %84.4 [%71-%92] | 403.5 |
| eng_jpn | 1920x1080 | 10.0 | ham dedektor | 113 | 67/113 = %59.3 [%50-%68] | 46/113 = %40.7 [%32-%50] | 0/113 = %0.0 [%0-%3] | 22/22 = %100.0 [%85-%100] | 605.4 |
| eng_jpn | 1920x1080 | 10.0 | sistem (iz) | 113 | 64/113 = %56.6 [%47-%65] | 48/113 = %42.5 [%34-%52] | 1/113 = %0.9 [%0-%5] | 22/22 = %100.0 [%85-%100] | 600.3 |
| eng_jpn | 1920x1080 | 10.0 | ham+saha maskesi (ek) | 113 | 67/113 = %59.3 [%50-%68] | 45/113 = %39.8 [%31-%49] | 1/113 = %0.9 [%0-%5] | 22/22 = %100.0 [%85-%100] | 633.2 |

## Esik: 5 px (videonun kendi pikseli)

### Tum ornekler (150/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 5.0 | ham dedektor | 96 | 45/96 = %46.9 [%37-%57] | 43/96 = %44.8 [%35-%55] | 8/96 = %8.3 [%4-%16] | 45/53 = %84.9 [%73-%92] | 406.8 |
| barcelona | 1280x720 | 5.0 | sistem (iz) | 96 | 63/96 = %65.6 [%56-%74] | 15/96 = %15.6 [%10-%24] | 18/96 = %18.8 [%12-%28] | 33/53 = %62.3 [%49-%74] | 142.7 |
| barcelona | 1280x720 | 5.0 | ham+saha maskesi (ek) | 96 | 45/96 = %46.9 [%37-%57] | 41/96 = %42.7 [%33-%53] | 10/96 = %10.4 [%6-%18] | 45/53 = %84.9 [%73-%92] | 406.8 |
| eng_jpn | 1920x1080 | 5.0 | ham dedektor | 128 | 77/128 = %60.2 [%51-%68] | 51/128 = %39.8 [%32-%49] | 0/128 = %0.0 [%0-%3] | 22/22 = %100.0 [%85-%100] | 577.5 |
| eng_jpn | 1920x1080 | 5.0 | sistem (iz) | 128 | 70/128 = %54.7 [%46-%63] | 57/128 = %44.5 [%36-%53] | 1/128 = %0.8 [%0-%4] | 22/22 = %100.0 [%85-%100] | 529.7 |
| eng_jpn | 1920x1080 | 5.0 | ham+saha maskesi (ek) | 128 | 77/128 = %60.2 [%51-%68] | 50/128 = %39.1 [%31-%48] | 1/128 = %0.8 [%0-%4] | 22/22 = %100.0 [%85-%100] | 605.4 |

### Yalniz duran_top tabakasi (15/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 5.0 | ham dedektor | 7 | 2/7 = %28.6 [%8-%64] | 5/7 = %71.4 [%36-%92] | 0/7 = %0.0 [%0-%35] | 7/8 = %87.5 [%53-%98] | 406.8 |
| barcelona | 1280x720 | 5.0 | sistem (iz) | 7 | 4/7 = %57.1 [%25-%84] | 2/7 = %28.6 [%8-%64] | 1/7 = %14.3 [%3-%51] | 7/8 = %87.5 [%53-%98] | 82.9 |
| barcelona | 1280x720 | 5.0 | ham+saha maskesi (ek) | 7 | 2/7 = %28.6 [%8-%64] | 4/7 = %57.1 [%25-%84] | 1/7 = %14.3 [%3-%51] | 7/8 = %87.5 [%53-%98] | 427.7 |
| eng_jpn | 1920x1080 | 5.0 | ham dedektor | 15 | 10/15 = %66.7 [%42-%85] | 5/15 = %33.3 [%15-%58] | 0/15 = %0.0 [%0-%20] | - | 518.4 |
| eng_jpn | 1920x1080 | 5.0 | sistem (iz) | 15 | 7/15 = %46.7 [%25-%70] | 8/15 = %53.3 [%30-%75] | 0/15 = %0.0 [%0-%20] | - | 389.9 |
| eng_jpn | 1920x1080 | 5.0 | ham+saha maskesi (ek) | 15 | 10/15 = %66.7 [%42-%85] | 5/15 = %33.3 [%15-%58] | 0/15 = %0.0 [%0-%20] | - | 518.4 |

### duran_top haric (zaman tabakasi, 135/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 5.0 | ham dedektor | 89 | 43/89 = %48.3 [%38-%59] | 38/89 = %42.7 [%33-%53] | 8/89 = %9.0 [%5-%17] | 38/45 = %84.4 [%71-%92] | 410.8 |
| barcelona | 1280x720 | 5.0 | sistem (iz) | 89 | 59/89 = %66.3 [%56-%75] | 13/89 = %14.6 [%9-%23] | 17/89 = %19.1 [%12-%28] | 26/45 = %57.8 [%43-%71] | 142.7 |
| barcelona | 1280x720 | 5.0 | ham+saha maskesi (ek) | 89 | 43/89 = %48.3 [%38-%59] | 37/89 = %41.6 [%32-%52] | 9/89 = %10.1 [%5-%18] | 38/45 = %84.4 [%71-%92] | 403.5 |
| eng_jpn | 1920x1080 | 5.0 | ham dedektor | 113 | 67/113 = %59.3 [%50-%68] | 46/113 = %40.7 [%32-%50] | 0/113 = %0.0 [%0-%3] | 22/22 = %100.0 [%85-%100] | 605.4 |
| eng_jpn | 1920x1080 | 5.0 | sistem (iz) | 113 | 63/113 = %55.8 [%47-%65] | 49/113 = %43.4 [%35-%53] | 1/113 = %0.9 [%0-%5] | 22/22 = %100.0 [%85-%100] | 592.5 |
| eng_jpn | 1920x1080 | 5.0 | ham+saha maskesi (ek) | 113 | 67/113 = %59.3 [%50-%68] | 45/113 = %39.8 [%31-%49] | 1/113 = %0.9 [%0-%5] | 22/22 = %100.0 [%85-%100] | 633.2 |

## Esik: 10 px @1080p (t_1080 = 10 * yukseklik/1080)

### Tum ornekler (150/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 6.667 | ham dedektor | 96 | 45/96 = %46.9 [%37-%57] | 43/96 = %44.8 [%35-%55] | 8/96 = %8.3 [%4-%16] | 45/53 = %84.9 [%73-%92] | 406.8 |
| barcelona | 1280x720 | 6.667 | sistem (iz) | 96 | 63/96 = %65.6 [%56-%74] | 15/96 = %15.6 [%10-%24] | 18/96 = %18.8 [%12-%28] | 33/53 = %62.3 [%49-%74] | 142.7 |
| barcelona | 1280x720 | 6.667 | ham+saha maskesi (ek) | 96 | 45/96 = %46.9 [%37-%57] | 41/96 = %42.7 [%33-%53] | 10/96 = %10.4 [%6-%18] | 45/53 = %84.9 [%73-%92] | 406.8 |
| eng_jpn | 1920x1080 | 10.0 | ham dedektor | 128 | 77/128 = %60.2 [%51-%68] | 51/128 = %39.8 [%32-%49] | 0/128 = %0.0 [%0-%3] | 22/22 = %100.0 [%85-%100] | 577.5 |
| eng_jpn | 1920x1080 | 10.0 | sistem (iz) | 128 | 71/128 = %55.5 [%47-%64] | 56/128 = %43.8 [%35-%52] | 1/128 = %0.8 [%0-%4] | 22/22 = %100.0 [%85-%100] | 546.4 |
| eng_jpn | 1920x1080 | 10.0 | ham+saha maskesi (ek) | 128 | 77/128 = %60.2 [%51-%68] | 50/128 = %39.1 [%31-%48] | 1/128 = %0.8 [%0-%4] | 22/22 = %100.0 [%85-%100] | 605.4 |

### Yalniz duran_top tabakasi (15/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 6.667 | ham dedektor | 7 | 2/7 = %28.6 [%8-%64] | 5/7 = %71.4 [%36-%92] | 0/7 = %0.0 [%0-%35] | 7/8 = %87.5 [%53-%98] | 406.8 |
| barcelona | 1280x720 | 6.667 | sistem (iz) | 7 | 4/7 = %57.1 [%25-%84] | 2/7 = %28.6 [%8-%64] | 1/7 = %14.3 [%3-%51] | 7/8 = %87.5 [%53-%98] | 82.9 |
| barcelona | 1280x720 | 6.667 | ham+saha maskesi (ek) | 7 | 2/7 = %28.6 [%8-%64] | 4/7 = %57.1 [%25-%84] | 1/7 = %14.3 [%3-%51] | 7/8 = %87.5 [%53-%98] | 427.7 |
| eng_jpn | 1920x1080 | 10.0 | ham dedektor | 15 | 10/15 = %66.7 [%42-%85] | 5/15 = %33.3 [%15-%58] | 0/15 = %0.0 [%0-%20] | - | 518.4 |
| eng_jpn | 1920x1080 | 10.0 | sistem (iz) | 15 | 7/15 = %46.7 [%25-%70] | 8/15 = %53.3 [%30-%75] | 0/15 = %0.0 [%0-%20] | - | 389.9 |
| eng_jpn | 1920x1080 | 10.0 | ham+saha maskesi (ek) | 15 | 10/15 = %66.7 [%42-%85] | 5/15 = %33.3 [%15-%58] | 0/15 = %0.0 [%0-%20] | - | 518.4 |

### duran_top haric (zaman tabakasi, 135/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 6.667 | ham dedektor | 89 | 43/89 = %48.3 [%38-%59] | 38/89 = %42.7 [%33-%53] | 8/89 = %9.0 [%5-%17] | 38/45 = %84.4 [%71-%92] | 410.8 |
| barcelona | 1280x720 | 6.667 | sistem (iz) | 89 | 59/89 = %66.3 [%56-%75] | 13/89 = %14.6 [%9-%23] | 17/89 = %19.1 [%12-%28] | 26/45 = %57.8 [%43-%71] | 142.7 |
| barcelona | 1280x720 | 6.667 | ham+saha maskesi (ek) | 89 | 43/89 = %48.3 [%38-%59] | 37/89 = %41.6 [%32-%52] | 9/89 = %10.1 [%5-%18] | 38/45 = %84.4 [%71-%92] | 403.5 |
| eng_jpn | 1920x1080 | 10.0 | ham dedektor | 113 | 67/113 = %59.3 [%50-%68] | 46/113 = %40.7 [%32-%50] | 0/113 = %0.0 [%0-%3] | 22/22 = %100.0 [%85-%100] | 605.4 |
| eng_jpn | 1920x1080 | 10.0 | sistem (iz) | 113 | 64/113 = %56.6 [%47-%65] | 48/113 = %42.5 [%34-%52] | 1/113 = %0.9 [%0-%5] | 22/22 = %100.0 [%85-%100] | 600.3 |
| eng_jpn | 1920x1080 | 10.0 | ham+saha maskesi (ek) | 113 | 67/113 = %59.3 [%50-%68] | 45/113 = %39.8 [%31-%49] | 1/113 = %0.9 [%0-%5] | 22/22 = %100.0 [%85-%100] | 633.2 |

## Esik: 5 px @1080p (t_1080 = 5 * yukseklik/1080)

### Tum ornekler (150/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 3.333 | ham dedektor | 96 | 45/96 = %46.9 [%37-%57] | 43/96 = %44.8 [%35-%55] | 8/96 = %8.3 [%4-%16] | 45/53 = %84.9 [%73-%92] | 406.8 |
| barcelona | 1280x720 | 3.333 | sistem (iz) | 96 | 62/96 = %64.6 [%55-%73] | 16/96 = %16.7 [%11-%25] | 18/96 = %18.8 [%12-%28] | 33/53 = %62.3 [%49-%74] | 103.7 |
| barcelona | 1280x720 | 3.333 | ham+saha maskesi (ek) | 96 | 45/96 = %46.9 [%37-%57] | 41/96 = %42.7 [%33-%53] | 10/96 = %10.4 [%6-%18] | 45/53 = %84.9 [%73-%92] | 406.8 |
| eng_jpn | 1920x1080 | 5.0 | ham dedektor | 128 | 77/128 = %60.2 [%51-%68] | 51/128 = %39.8 [%32-%49] | 0/128 = %0.0 [%0-%3] | 22/22 = %100.0 [%85-%100] | 577.5 |
| eng_jpn | 1920x1080 | 5.0 | sistem (iz) | 128 | 70/128 = %54.7 [%46-%63] | 57/128 = %44.5 [%36-%53] | 1/128 = %0.8 [%0-%4] | 22/22 = %100.0 [%85-%100] | 529.7 |
| eng_jpn | 1920x1080 | 5.0 | ham+saha maskesi (ek) | 128 | 77/128 = %60.2 [%51-%68] | 50/128 = %39.1 [%31-%48] | 1/128 = %0.8 [%0-%4] | 22/22 = %100.0 [%85-%100] | 605.4 |

### Yalniz duran_top tabakasi (15/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 3.333 | ham dedektor | 7 | 2/7 = %28.6 [%8-%64] | 5/7 = %71.4 [%36-%92] | 0/7 = %0.0 [%0-%35] | 7/8 = %87.5 [%53-%98] | 406.8 |
| barcelona | 1280x720 | 3.333 | sistem (iz) | 7 | 4/7 = %57.1 [%25-%84] | 2/7 = %28.6 [%8-%64] | 1/7 = %14.3 [%3-%51] | 7/8 = %87.5 [%53-%98] | 82.9 |
| barcelona | 1280x720 | 3.333 | ham+saha maskesi (ek) | 7 | 2/7 = %28.6 [%8-%64] | 4/7 = %57.1 [%25-%84] | 1/7 = %14.3 [%3-%51] | 7/8 = %87.5 [%53-%98] | 427.7 |
| eng_jpn | 1920x1080 | 5.0 | ham dedektor | 15 | 10/15 = %66.7 [%42-%85] | 5/15 = %33.3 [%15-%58] | 0/15 = %0.0 [%0-%20] | - | 518.4 |
| eng_jpn | 1920x1080 | 5.0 | sistem (iz) | 15 | 7/15 = %46.7 [%25-%70] | 8/15 = %53.3 [%30-%75] | 0/15 = %0.0 [%0-%20] | - | 389.9 |
| eng_jpn | 1920x1080 | 5.0 | ham+saha maskesi (ek) | 15 | 10/15 = %66.7 [%42-%85] | 5/15 = %33.3 [%15-%58] | 0/15 = %0.0 [%0-%20] | - | 518.4 |

### duran_top haric (zaman tabakasi, 135/mac)

| Mac | Cozunurluk | Kullanilan px | Seviye | GT gorunur (n) | Isabet | Yanlis yer | Kacirma | Gorunmuyor'da yanlis top | Medyan hata (isabetsiz, px) |
|---|---|---|---|---|---|---|---|---|---|
| barcelona | 1280x720 | 3.333 | ham dedektor | 89 | 43/89 = %48.3 [%38-%59] | 38/89 = %42.7 [%33-%53] | 8/89 = %9.0 [%5-%17] | 38/45 = %84.4 [%71-%92] | 410.8 |
| barcelona | 1280x720 | 3.333 | sistem (iz) | 89 | 58/89 = %65.2 [%55-%74] | 14/89 = %15.7 [%10-%25] | 17/89 = %19.1 [%12-%28] | 26/45 = %57.8 [%43-%71] | 103.7 |
| barcelona | 1280x720 | 3.333 | ham+saha maskesi (ek) | 89 | 43/89 = %48.3 [%38-%59] | 37/89 = %41.6 [%32-%52] | 9/89 = %10.1 [%5-%18] | 38/45 = %84.4 [%71-%92] | 403.5 |
| eng_jpn | 1920x1080 | 5.0 | ham dedektor | 113 | 67/113 = %59.3 [%50-%68] | 46/113 = %40.7 [%32-%50] | 0/113 = %0.0 [%0-%3] | 22/22 = %100.0 [%85-%100] | 605.4 |
| eng_jpn | 1920x1080 | 5.0 | sistem (iz) | 113 | 63/113 = %55.8 [%47-%65] | 49/113 = %43.4 [%35-%53] | 1/113 = %0.9 [%0-%5] | 22/22 = %100.0 [%85-%100] | 592.5 |
| eng_jpn | 1920x1080 | 5.0 | ham+saha maskesi (ek) | 113 | 67/113 = %59.3 [%50-%68] | 45/113 = %39.8 [%31-%49] | 1/113 = %0.9 [%0-%5] | 22/22 = %100.0 [%85-%100] | 633.2 |

## Isinma kontrolu (sistem seviyesi)

Cakisan +-3 sn pencereleri birlestirildigi icin GT karesinden onceki isinma suresi karelere gore degisir. Her GT karesi icin top izi ayni onbellek adaylari ve homografiyle tam +-3 sn penceresinde yeniden kuruldu ve birlesik parcanin sonucuyla karsilastirildi. Homografinin isinmaya duyarliligi bu kontrolun disinda: homografi parca boyunca sirali hesaplandi.

| Mac | GT karesi | Isinma > 3 sn | Isinma medyan (kare) | Isinma min-maks (kare) | Tam +-3 sn pencereyle farkli konum |
|---|---|---|---|---|---|
| barcelona | 150 | 112 | 227 | 75-1575 | 0 |
| eng_jpn | 150 | 15 | 75 | 75-342 | 2 |

## Insan ust siniri bilgisi: GT'de topun gorunur oldugu kare orani

Gorunur orani paydasi tum ornekler (emin_degil dahil); asil oranlarda emin_degil her iki paydadan cikarildi.

| Mac | Kirilim | Gorunur | Gorunmuyor | Emin degil | Gorunur orani [Wilson] |
|---|---|---|---|---|---|
| barcelona | tum | 96 | 53 | 1 | 96/150 = %64.0 [%56-%71] |
| barcelona | duran_top | 7 | 8 | 0 | 7/15 = %46.7 [%25-%70] |
| barcelona | duran_haric | 89 | 45 | 1 | 89/135 = %65.9 [%58-%73] |
| eng_jpn | tum | 128 | 22 | 0 | 128/150 = %85.3 [%79-%90] |
| eng_jpn | duran_top | 15 | 0 | 0 | 15/15 = %100.0 [%80-%100] |
| eng_jpn | duran_haric | 113 | 22 | 0 | 113/135 = %83.7 [%77-%89] |
