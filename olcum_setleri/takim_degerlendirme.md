# Takim atamasi degerlendirmesi (M0-M4)

Tarih: 2026-12-10T13:15:30 · pencere +-2.0 sn · takim_gt satiri: 300

Nihai yontem (on kayit, TAKIM_YONTEM_KILIDI.md): **M3** — taban, kurulum uzerinde birini-disarida-birak dogrulugu en yuksek M1/M2 varyanti (esitlikte listedeki ilk).

Not: M4 degerlendirme disi: M4 yalniz kaleci kararlarini ceza sahasi tarafi on bilgisiyle duzeltir; M3 ilk degerlendirmede GT kalecilerinin tamamini dogru buldu (Barcelona A kaleci 2/2, B kaleci 6/6; Ing-Jap B kaleci 5/5) ve M4 hicbir ornekte M3'ten farkli karar vermedi. Tablo ve karisiklik matrisinde bilgi icin durur; nihai yontem secimine girmez. Degerlendirme akisi degistirilmedi.

## barcelona

Calisma tarihi: 2026-12-10T13:24:45 · kurulum sayimi: {'A_takimi': 5, 'B_takimi': 4, 'A_kaleci': 1, 'B_kaleci': 5, 'hakem': 5, 'yanlis_tespit': 0} · EKSIK KURULUM (--eksik-kurulum)

Kurulum notu: Barca kalecisi icin yalnizca 1, Espanyol oyuncusu icin 4 ornek bulundu.

GT: {'A_takimi': 59, 'B_takimi': 57, 'A_kaleci': 2, 'B_kaleci': 6, 'hakem': 15, 'yanlis_tespit': 0, 'belirsiz': 11} · iz eslesme 0.98 · guvenilir homografi 0.173 · M3 tabani: M1_lr (LOO {'M1_knn': 0.85, 'M1_lr': 0.9, 'M2_knn': 0.85, 'M2_lr': 0.9}) · kaleci tarafi {}

| Yontem | n | Dogruluk | %95 GA | Rol dogrulugu | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|---|---|---|---|
| M0 | 139 | 0.827 | 0.756-0.881 | 0.827 | 59/59 | 56/57 | 0/2 | 0/6 | 0/15 | - |
| M1_knn | 139 | 0.755 | 0.678-0.819 | 0.755 | 33/59 | 55/57 | 2/2 | 6/6 | 9/15 | - |
| M1_lr | 139 | 0.863 | 0.796-0.911 | 0.863 | 49/59 | 55/57 | 2/2 | 6/6 | 8/15 | - |
| M2_knn | 139 | 0.791 | 0.716-0.851 | 0.791 | 36/59 | 55/57 | 2/2 | 6/6 | 11/15 | - |
| M2_lr | 139 | 0.878 | 0.813-0.922 | 0.878 | 52/59 | 55/57 | 2/2 | 6/6 | 7/15 | - |
| M3 (nihai) | 139 | 0.878 | 0.813-0.922 | 0.878 | 48/59 | 56/57 | 2/2 | 6/6 | 10/15 | - |
| M4 (degerlendirme disi) | 139 | 0.878 | 0.813-0.922 | 0.878 | 48/59 | 56/57 | 2/2 | 6/6 | 10/15 | - |

Karisiklik matrisi — barcelona M0 (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit | kaleci_takimsiz |
|---|---|---|---|---|---|---|---|
| A_takimi | 59 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_takimi | 0 | 56 | 0 | 0 | 1 | 0 | 0 |
| A_kaleci | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| B_kaleci | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| hakem | 14 | 0 | 0 | 0 | 0 | 0 | 1 |
| yanlis_tespit | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Karisiklik matrisi — barcelona M1_knn (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 33 | 0 | 0 | 0 | 26 | 0 |
| B_takimi | 0 | 55 | 0 | 1 | 1 | 0 |
| A_kaleci | 0 | 0 | 2 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 6 | 0 | 0 |
| hakem | 6 | 0 | 0 | 0 | 9 | 0 |
| yanlis_tespit | 0 | 0 | 0 | 0 | 0 | 0 |

Karisiklik matrisi — barcelona M1_lr (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 49 | 0 | 0 | 0 | 10 | 0 |
| B_takimi | 1 | 55 | 0 | 1 | 0 | 0 |
| A_kaleci | 0 | 0 | 2 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 6 | 0 | 0 |
| hakem | 7 | 0 | 0 | 0 | 8 | 0 |
| yanlis_tespit | 0 | 0 | 0 | 0 | 0 | 0 |

Karisiklik matrisi — barcelona M2_knn (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 36 | 0 | 0 | 0 | 23 | 0 |
| B_takimi | 1 | 55 | 0 | 1 | 0 | 0 |
| A_kaleci | 0 | 0 | 2 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 6 | 0 | 0 |
| hakem | 4 | 0 | 0 | 0 | 11 | 0 |
| yanlis_tespit | 0 | 0 | 0 | 0 | 0 | 0 |

Karisiklik matrisi — barcelona M2_lr (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 52 | 0 | 0 | 0 | 7 | 0 |
| B_takimi | 1 | 55 | 0 | 1 | 0 | 0 |
| A_kaleci | 0 | 0 | 2 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 6 | 0 | 0 |
| hakem | 8 | 0 | 0 | 0 | 7 | 0 |
| yanlis_tespit | 0 | 0 | 0 | 0 | 0 | 0 |

Karisiklik matrisi — barcelona M3 (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 48 | 0 | 0 | 0 | 11 | 0 |
| B_takimi | 0 | 56 | 0 | 1 | 0 | 0 |
| A_kaleci | 0 | 0 | 2 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 6 | 0 | 0 |
| hakem | 5 | 0 | 0 | 0 | 10 | 0 |
| yanlis_tespit | 0 | 0 | 0 | 0 | 0 | 0 |

Karisiklik matrisi — barcelona M4 (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 48 | 0 | 0 | 0 | 11 | 0 |
| B_takimi | 0 | 56 | 0 | 1 | 0 | 0 |
| A_kaleci | 0 | 0 | 2 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 6 | 0 | 0 |
| hakem | 5 | 0 | 0 | 0 | 10 | 0 |
| yanlis_tespit | 0 | 0 | 0 | 0 | 0 | 0 |

## eng_jpn

Calisma tarihi: 2026-11-30T14:55:04 (onceki calismadan korundu) · kurulum sayimi: {'A_takimi': 5, 'B_takimi': 5, 'A_kaleci': 5, 'B_kaleci': 5, 'hakem': 5, 'yanlis_tespit': 1}

GT: {'A_takimi': 59, 'B_takimi': 61, 'A_kaleci': 0, 'B_kaleci': 5, 'hakem': 14, 'yanlis_tespit': 9, 'belirsiz': 2} · iz eslesme 0.993 · guvenilir homografi 0.187 · M3 tabani: M1_knn (LOO {'M1_knn': 0.962, 'M1_lr': 0.962, 'M2_knn': 0.962, 'M2_lr': 0.962}) · kaleci tarafi {}

| Yontem | n | Dogruluk | %95 GA | Rol dogrulugu | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|---|---|---|---|
| M0 | 148 | 0.777 | 0.703-0.837 | 0.804 | 56/59 | 59/61 | - | 0/5 | 0/14 | 0/9 |
| M1_knn | 148 | 0.932 | 0.88-0.963 | 0.932 | 57/59 | 61/61 | - | 5/5 | 14/14 | 1/9 |
| M1_lr | 148 | 0.932 | 0.88-0.963 | 0.932 | 57/59 | 61/61 | - | 5/5 | 14/14 | 1/9 |
| M2_knn | 148 | 0.932 | 0.88-0.963 | 0.932 | 57/59 | 61/61 | - | 5/5 | 14/14 | 1/9 |
| M2_lr | 148 | 0.932 | 0.88-0.963 | 0.932 | 57/59 | 61/61 | - | 5/5 | 14/14 | 1/9 |
| M3 (nihai) | 148 | 0.932 | 0.88-0.963 | 0.932 | 58/59 | 60/61 | - | 5/5 | 14/14 | 1/9 |
| M4 (degerlendirme disi) | 148 | 0.932 | 0.88-0.963 | 0.932 | 58/59 | 60/61 | - | 5/5 | 14/14 | 1/9 |

Karisiklik matrisi — eng_jpn M0 (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit | kaleci_takimsiz |
|---|---|---|---|---|---|---|---|
| A_takimi | 56 | 2 | 0 | 0 | 1 | 0 | 0 |
| B_takimi | 1 | 59 | 0 | 0 | 0 | 0 | 1 |
| A_kaleci | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B_kaleci | 1 | 0 | 0 | 0 | 0 | 0 | 4 |
| hakem | 0 | 13 | 0 | 0 | 0 | 0 | 1 |
| yanlis_tespit | 0 | 7 | 0 | 0 | 0 | 0 | 2 |

Karisiklik matrisi — eng_jpn M1_knn (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 57 | 1 | 0 | 0 | 1 | 0 |
| B_takimi | 0 | 61 | 0 | 0 | 0 | 0 |
| A_kaleci | 0 | 0 | 0 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 5 | 0 | 0 |
| hakem | 0 | 0 | 0 | 0 | 14 | 0 |
| yanlis_tespit | 0 | 7 | 1 | 0 | 0 | 1 |

Karisiklik matrisi — eng_jpn M1_lr (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 57 | 1 | 0 | 0 | 1 | 0 |
| B_takimi | 0 | 61 | 0 | 0 | 0 | 0 |
| A_kaleci | 0 | 0 | 0 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 5 | 0 | 0 |
| hakem | 0 | 0 | 0 | 0 | 14 | 0 |
| yanlis_tespit | 0 | 7 | 1 | 0 | 0 | 1 |

Karisiklik matrisi — eng_jpn M2_knn (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 57 | 1 | 0 | 0 | 1 | 0 |
| B_takimi | 0 | 61 | 0 | 0 | 0 | 0 |
| A_kaleci | 0 | 0 | 0 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 5 | 0 | 0 |
| hakem | 0 | 0 | 0 | 0 | 14 | 0 |
| yanlis_tespit | 0 | 7 | 1 | 0 | 0 | 1 |

Karisiklik matrisi — eng_jpn M2_lr (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 57 | 1 | 0 | 0 | 1 | 0 |
| B_takimi | 0 | 61 | 0 | 0 | 0 | 0 |
| A_kaleci | 0 | 0 | 0 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 5 | 0 | 0 |
| hakem | 0 | 0 | 0 | 0 | 14 | 0 |
| yanlis_tespit | 0 | 7 | 1 | 0 | 0 | 1 |

Karisiklik matrisi — eng_jpn M3 (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 58 | 1 | 0 | 0 | 0 | 0 |
| B_takimi | 1 | 60 | 0 | 0 | 0 | 0 |
| A_kaleci | 0 | 0 | 0 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 5 | 0 | 0 |
| hakem | 0 | 0 | 0 | 0 | 14 | 0 |
| yanlis_tespit | 0 | 7 | 1 | 0 | 0 | 1 |

Karisiklik matrisi — eng_jpn M4 (satir GT, sutun tahmin)

| GT \ tahmin | A_takimi | B_takimi | A_kaleci | B_kaleci | hakem | yanlis_tespit |
|---|---|---|---|---|---|---|
| A_takimi | 58 | 1 | 0 | 0 | 0 | 0 |
| B_takimi | 1 | 60 | 0 | 0 | 0 | 0 |
| A_kaleci | 0 | 0 | 0 | 0 | 0 | 0 |
| B_kaleci | 0 | 0 | 0 | 5 | 0 | 0 |
| hakem | 0 | 0 | 0 | 0 | 14 | 0 |
| yanlis_tespit | 0 | 7 | 1 | 0 | 0 | 1 |
