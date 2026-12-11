# Top modeli seçim kuralı — ek: sınırlar (bağımsız denetimden)

Tarih: 2026-12-11. Dal: `v3-temel`. `TOP_MODEL_SECIM_KURALI.md` (`8505f6e`) "sonradan değiştirilmez" dediği için eksik kalan sınırlar bu ek belgeye yazıldı. **Kural, eşik ve modeller değişmedi.**

1. **A'nın bazı kuralları hiç ölçülmedi.** OLCUM_23 §2.2'ye göre A'nın "oyuncusuz 4 sn" kuralı ölçümde hiç tetiklenmedi. 60 sn'lik yasak bölge de ±3 sn'lik parçalarda denenmiş olmadı. `analiz.py` aralığı kesintisiz işlediği için bu kurallar kilitli testte ilk kez devreye girebilir. Yani test, A'nın ölçülmemiş bir yapılandırmasını da sınıyor.
2. **B2 altında A'nın katkısı sıfır.** İng–Jap'ta A+B2 ile B2 dört ölçütte de aynı: isabet 86, yanlış yer 15, kaçırma 27, görünmeyende yanlış top 10. ≥ 1000 px dalında A'nın ölçülmüş bir katkısı yok.
3. **"Daha iyi" yargısı isabete dayanıyor.** İng–Jap'ta B2 isabeti 71'den 86'ya çıkarıyor, ama kaçırmayı da 1'den 27'ye çıkarıyor. Barcelona'da A isabette tabana eşit (64/96); farkı yalnız görünmeyende yanlış toptaki düşüş (33 → 29).
4. **v11 sonuçları aynı yönde.** Gözden geçirilmiş GT ile (OLCUM_23 §4.3) İng–Jap A+B2 86/130, yanlış yer 15; Barcelona A+B2 40/116, kaçırma 70. Kural v11 ile kurulsaydı da aynı seçimi yapardı. v11 de aynı veridir; bağımsız bir doğrulama değildir.
