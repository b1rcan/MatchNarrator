"""
eszamanli_olcum.py - "LLM GPU'da, TTS CPU'da" mimarisinin cumle basina gecikmesini olcer (ana .venv).

Gercek zamanli yeniden oynatma: duvar saati klibin baslangicina (--bas) esitlenir. Her slot, bilgisi hazir oldugu anda
(olay/olay_grup: temsil ettigi SON olayin zamani; pencere ozeti: pencere sonu = t_sn - gecikme) uretime girer:
  is parcacigi 1 (LLM, Ollama/GPU): korumali yeniden ifade (spiker_akis.py ile ayni istem/dogrulama/yeniden deneme/geri donus)
  is parcacigi 2 (TTS, Piper/CPU, piper_venv alt sureci): kuyruktan alir, wav uretir
  ses calma benzetimi: ses_baslangic = max(ses_hazir, planlanan t_sn, onceki sesin bitisi)
Gecikme (olay -> ses baslangici) = ses_baslangic - olay zamani. Olay tespiti hattinin kendi gecikmesi (~7x gercek zamandan yavas, OLCUM_11)
DAHIL DEGILDIR: olaylarin zamaninda bilindigi varsayilir.
VRAM: nvidia-smi 0.5 sn aralikla ornekleme. Is bitince `ollama stop <model>`.
Cikti: eszamanli_olcum_<etiket>.json, wav'lar eszamanli_wav_<etiket>/ (ignore).
"""
import argparse
import json
import os
import queue
import subprocess
import threading
import time

import spiker_ortak_v2 as so

HERE = os.path.dirname(os.path.abspath(__file__))


def nvsmi():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True).stdout.split(",")
        return int(out[0]), int(out[1])
    except Exception:
        return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bas", type=float, default=60.0)
    ap.add_argument("--bit", type=float, default=180.0)
    ap.add_argument("--model", default="gemma3:4b")
    ap.add_argument("--gecikme", type=float, default=0.8)
    ap.add_argument("--hiz", type=float, default=1.0, help="yeniden oynatma hizi (1 = gercek zaman)")
    ap.add_argument("--etiket", default="gemma3_piper")
    ap.add_argument("--isinma", action="store_true", help="olcumden once gercek istemle (few-shot) bir isinma cagrisi yap")
    a = ap.parse_args()

    import spiker_sablon_v2 as sv2
    import spiker_llm_v2 as L
    from spiker_llm import temizle

    so.GECIKME = a.gecikme
    kaynak = "veri_360_540" if a.bas >= 360 else "ana_60_360"
    items, ev, _ = so.takvim_v2([(kaynak, a.bas, a.bit)])
    sayac = {"olay": 0, "olay_grup": 0, "pencere": 0}
    rec = {r["id"]: r for r in so.REC}
    slotlar = []
    for it in items:
        k = sayac[it["tur"]]
        sayac[it["tur"]] += 1
        olay_t = max(rec[i]["zaman_sn"] for i in it["kaynak_olay_ids"]) if it["tur"] in ("olay", "olay_grup") else None
        hazir_t = olay_t if olay_t is not None else it["zaman_sn"] - a.gecikme
        slotlar.append(dict(id=it["id"], tur=it["tur"], t_plan=it["zaman_sn"], olay_t=olay_t, bilgi_hazir_t=hazir_t,
                            sablon=sv2.cumle(it, k), olgu=it["olgu"]))

    wav_dir = os.path.join(HERE, f"eszamanli_wav_{a.etiket}")
    os.makedirs(wav_dir, exist_ok=True)
    py_piper = os.path.join(HERE, "piper_venv", "Scripts", "python.exe")
    isci = subprocess.Popen([py_piper, os.path.join(HERE, "piper_isci.py"), os.path.join(HERE, "piper_modelleri", "tr_TR-dfki-medium.onnx")],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1)
    piper_yukleme = json.loads(isci.stdout.readline())["yukleme_sn"]

    t = time.time()
    L.sor(a.model, [{"role": "user", "content": "Merhaba"}], 0.3)               # model yukleme (olcume dahil degil)
    llm_yukleme = round(time.time() - t, 2)
    isinma_sn = None
    if a.isinma:                                                                # gercek istemle (sistem + few-shot) isinma; olcume dahil degil
        msgs = [{"role": "system", "content": L.SISTEM_KORUMALI}]
        for x, y in L.FEWSHOT:
            msgs += [{"role": "user", "content": f"Cümle: {x}"}, {"role": "assistant", "content": y}]
        t = time.time()
        L.sor(a.model, msgs + [{"role": "user", "content": f"Cümle: {L.FEWSHOT[0][0]}"}], 0.3)
        isinma_sn = round(time.time() - t, 2)
    vram_yuklu = nvsmi()[0]

    vram, dur = [], threading.Event()

    def vram_ornekle():
        while not dur.is_set():
            m, u = nvsmi()
            vram.append((round(time.time() - T0, 2), m, u))
            dur.wait(0.5)

    q = queue.Queue()
    sonuc = {}

    def sim(t_video):                                 # video zamani -> duvar saati
        return T0 + (t_video - a.bas) / a.hiz

    def llm_is():
        msgs0 = [{"role": "system", "content": L.SISTEM_KORUMALI}]
        for x, y in L.FEWSHOT:
            msgs0 += [{"role": "user", "content": f"Cümle: {x}"}, {"role": "assistant", "content": y}]
        for s in slotlar:
            bekle = sim(s["bilgi_hazir_t"]) - time.time()
            if bekle > 0:
                time.sleep(bekle)
            t0 = time.time()
            msgs = msgs0 + [{"role": "user", "content": f"Cümle: {s['sablon']}"}]
            metin, geri, n = s["sablon"], True, len(L.TEMPS)
            for k, temp in enumerate(L.TEMPS, 1):
                m = temizle(L.sor(a.model, msgs, temp)["message"]["content"])
                if not L.dogrula(m, s["sablon"], s["olgu"]):
                    metin, geri, n = m, False, k
                    break
            t1 = time.time()
            sonuc[s["id"]] = dict(id=s["id"], tur=s["tur"], olay_t=s["olay_t"], t_plan=s["t_plan"], bilgi_hazir_t=s["bilgi_hazir_t"],
                                  metin=metin, geri_donus=geri, deneme=n, llm_baslangic=t0 - T0, llm_sn=round(t1 - t0, 3))
            q.put(s["id"])
        q.put(None)

    def tts_is():
        while True:
            sid = q.get()
            if sid is None:
                break
            r = sonuc[sid]
            t0 = time.time()
            isci.stdin.write(json.dumps({"id": sid, "metin": r["metin"], "wav": os.path.join(wav_dir, f"{sid}.wav")}, ensure_ascii=False) + "\n")
            isci.stdin.flush()
            y = json.loads(isci.stdout.readline())
            t1 = time.time()
            r.update(kuyruk_bekleme_sn=round(t0 - T0 - r["llm_baslangic"] - r["llm_sn"], 3), tts_sn=round(t1 - t0, 3),
                     tts_isci_uretim_sn=y["uretim_sn"], sure_sn=y["sure_sn"], ses_hazir_video_t=round(a.bas + (t1 - T0) * a.hiz, 3))

    T0 = time.time()
    th_v = threading.Thread(target=vram_ornekle, daemon=True)
    th_l, th_t = threading.Thread(target=llm_is), threading.Thread(target=tts_is)
    th_v.start(); th_l.start(); th_t.start()
    th_l.join(); th_t.join()
    dur.set(); th_v.join()
    isci.stdin.write("\n"); isci.stdin.flush(); isci.wait(timeout=30)
    subprocess.run(["ollama", "stop", a.model], capture_output=True)

    satirlar, onceki_bitis = [], -1e9
    for s in slotlar:
        r = sonuc[s["id"]]
        r["isleme_sn"] = round(r["llm_sn"] + r["kuyruk_bekleme_sn"] + r["tts_sn"], 3)    # bilgi hazir -> ses hazir (LLM bekleme dahil degil)
        r["ses_baslangic_t"] = round(max(r["ses_hazir_video_t"], r["t_plan"], onceki_bitis), 3)
        onceki_bitis = r["ses_baslangic_t"] + r["sure_sn"]
        r["gecikme_olay_ses_sn"] = round(r["ses_baslangic_t"] - r["olay_t"], 3) if r["olay_t"] is not None else None
        r["plandan_sapma_sn"] = round(r["ses_baslangic_t"] - r["t_plan"], 3)
        r["llm_bekleme_sn"] = round(r["llm_baslangic"] - (r["bilgi_hazir_t"] - a.bas) / a.hiz, 3)   # onceki LLM isi yuzunden
        r.pop("llm_baslangic")
        satirlar.append(r)

    def ist(v):
        v = sorted(x for x in v if x is not None)
        if not v:
            return None
        return dict(n=len(v), ort=round(sum(v) / len(v), 3), medyan=round(v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2, 3),
                    min=round(v[0], 3), maks=round(v[-1], 3))

    vram_m = [m for _, m, _ in vram if m is not None]
    ozet = dict(bas=a.bas, bit=a.bit, model=a.model, tts="piper tr_TR-dfki-medium (CPU, piper_venv)", hiz=a.hiz, gecikme=a.gecikme,
                varsayim="olay tespiti gecikmesi dahil degil; olay kendi zamaninda biliniyor",
                llm_yukleme_sn=llm_yukleme, isinma_sn=isinma_sn, piper_yukleme_sn=piper_yukleme, vram_model_yuklu_mib=vram_yuklu,
                vram_tepe_mib=max(vram_m) if vram_m else None, vram_ort_mib=round(sum(vram_m) / len(vram_m)) if vram_m else None,
                gpu_kullanim_tepe=max((u for _, _, u in vram if u is not None), default=None),
                cumle=len(satirlar), geri_donus=sum(r["geri_donus"] for r in satirlar), yeniden_deneme=sum(r["deneme"] - 1 for r in satirlar),
                llm_sn=ist([r["llm_sn"] for r in satirlar]), tts_sn=ist([r["tts_sn"] for r in satirlar]),
                kuyruk_bekleme_sn=ist([r["kuyruk_bekleme_sn"] for r in satirlar]), llm_bekleme_sn=ist([r["llm_bekleme_sn"] for r in satirlar]),
                isleme_sn=ist([r["isleme_sn"] for r in satirlar]),
                gecikme_olay_ses_sn=ist([r["gecikme_olay_ses_sn"] for r in satirlar]), plandan_sapma_sn=ist([r["plandan_sapma_sn"] for r in satirlar]),
                plan_sonrasi_hazir=sum(r["ses_hazir_video_t"] > r["t_plan"] for r in satirlar))
    json.dump(dict(ozet=ozet, cumleler=satirlar, vram_ornekleri=vram), open(os.path.join(HERE, f"eszamanli_olcum_{a.etiket}.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(ozet, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
