"""
zamanlama_olc.py - OLCUM_17 / 7a, 7d, 7e: anlatim zamanlamasinin teknik ve nesnel olcumu, --pay kalibrasyonu.

Calistirma (ana .venv):  .venv\\Scripts\\python.exe zamanlama_olc.py
  7a teknik : zamanlama/kaynak7a/ (demo_piper_1_00_3_00.mp4 + log + wav kopyalari) uzerinde
              - silencedetect ile gercek ses baslangici vs planlanan (t_sn - bas)
              - wav basi/sonu sessizlik (Piper, Chatterbox)
              - kare dogrulugu: demo karesi vs kaynak videoda kare numarasiyla secilen kare (PSNR)
  7d/7e     : gelistirme (60-180, gercek_olaylar.csv) ve dogrulama (360-420, gercek_olaylar_val.csv) -- SADECE OKUNUR.
              Test seti (180-360 ana segment, gercek_olaylar_test.csv) KULLANILMAZ.
              Cumleler piper_venv alt sureciyle (noise_w_scale=0 -> sure tekrarlanabilir) zamanlama/wav_<set>/ altina sentezlenir.
              hata = (anahtar kelimenin ses zamani = t_sn + anahtar_ofset) - etiket_zamani ; esleme: ayni tip, |olay - etiket| <= 1 sn
Cikti: zamanlama_sonuc.json, zamanlama/anlatim_dev_hizali_pay<P>.json
Ic mod (piper_venv): piper_venv\\Scripts\\python.exe zamanlama_olc.py --_piper-sentez <girdi.json> <wav_dizini> <cikti.json>
"""
import json
import os
import re
import statistics as st
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
Z = os.path.join(HERE, "zamanlama")
PIPER_PY = os.path.join(HERE, "piper_venv", "Scripts", "python.exe")
PIPER_MODEL = os.path.join(HERE, "piper_modelleri", "tr_TR-dfki-medium.onnx")
ESLEME_TOL = 1.0
FPS = 25.0


def rel(p):
    return os.path.relpath(os.path.abspath(p), HERE).replace("\\", "/")


# ---------------------------------------------------------------- ic mod: Piper sentezi (piper_venv)
def piper_sentez(girdi, wav_dizini, cikti):
    import wave
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    os.makedirs(wav_dizini, exist_ok=True)
    cz = json.load(open(girdi, encoding="utf-8"))
    v = PiperVoice.load(PIPER_MODEL, use_cuda=False)
    cfg = SynthesisConfig(noise_w_scale=0.0)          # sure (fonem uzunluklari) belirlenimci; dalga bicimi gurultusu varsayilan
    for n, x in enumerate(cz, 1):
        fn = os.path.join(wav_dizini, f"{n:03d}.wav")
        with wave.open(fn, "wb") as w:
            v.synthesize_wav(x.get("konusma_metni") or x["metin"], w, syn_config=cfg)
        with wave.open(fn) as w:
            x["sure_sn"] = round(w.getnframes() / w.getframerate(), 3)
        x["wav"] = rel(fn)
    json.dump(cz, open(cikti, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if len(sys.argv) > 1 and sys.argv[1] == "--_piper-sentez":
    piper_sentez(*sys.argv[2:5])
    sys.exit(0)

import numpy as np  # noqa: E402  (yalniz ana .venv)
import hizala as hz  # noqa: E402


def ffmpeg(args, stdout=False):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[-1500:])
    return r.stdout if stdout else r.stderr.decode("utf-8", "replace")


def silence_onsets(yol, esik_db, d):
    log = ffmpeg(["-i", yol, "-af", f"silencedetect=noise={esik_db}dB:d={d}", "-vn", "-f", "null", "-"])
    return [float(m) for m in re.findall(r"silence_end:\s*([0-9.]+)", log)]


def eslestir_onset(planlar, onsetler, pencere=(-0.3, 0.8)):
    out = []
    for pid, p in planlar:
        aday = [o for o in onsetler if pencere[0] <= o - p <= pencere[1]]
        o = min(aday, key=lambda o: abs(o - p)) if aday else None
        out.append(dict(id=pid, plan_sn=round(p, 3), olculen_sn=None if o is None else round(o, 3), fark_sn=None if o is None else round(o - p, 3)))
    return out


def ozet(v):
    v = [x for x in v if x is not None]
    if not v:
        return dict(n=0)
    return dict(n=len(v), ort=round(st.mean(v), 3), medyan=round(st.median(v), 3), std=round(st.pstdev(v), 3) if len(v) > 1 else 0.0,
                min=round(min(v), 3), maks=round(max(v), 3))


def kare(yol, secim=None, ilk=False):
    vf = ["-vf", f"select='{secim}'", "-fps_mode", "passthrough"] if secim else []   # ffmpeg 9: -vsync kaldirildi
    b = ffmpeg(["-i", yol] + vf + (["-frames:v", "1"] if ilk else []) + ["-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=True)
    return np.frombuffer(b, np.uint8)


def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else round(10 * np.log10(255 ** 2 / mse), 2)


# ---------------------------------------------------------------- 7a
def teknik():
    K = os.path.join(Z, "kaynak7a")
    cz = {x["id"]: x for x in json.load(open(os.path.join(K, "anlatim_zaman_cizelgesi_piper.json"), encoding="utf-8"))}
    log = json.load(open(os.path.join(K, "video_birlestir_piper_log.json"), encoding="utf-8"))
    bas, bit = log["bas"], log["bit"]
    kabul = log["kabul_ids"]
    wavlar = {x["id"]: os.path.join(K, "wav", os.path.basename(x["wav"])) for x in cz.values()}
    sonuc = {"kaynak": "demo_piper_1_00_3_00.mp4 (OLCUM_16, kopya: zamanlama/kaynak7a/)", "bas": bas, "bit": bit, "kabul": len(kabul)}

    # wav basi/sonu sessizlik
    def ses_tablo(d):
        r = {}
        for f in sorted(os.listdir(d)):
            s = hz.sessizlik(os.path.join(d, f))
            if s:
                r[f] = s
        return dict(bas_sessizlik=ozet([v[0] for v in r.values()]), son_sessizlik=ozet([v[1] for v in r.values()]), n=len(r))
    sonuc["wav_sessizlik_piper"] = ses_tablo(os.path.join(K, "wav"))
    sonuc["wav_sessizlik_chatterbox"] = ses_tablo(os.path.join(K, "wav_cb"))
    lead = {i: (hz.sessizlik(wavlar[i]) or (0, 0, 0))[0] for i in kabul}

    planlar = [(i, cz[i]["t_sn"] - bas) for i in kabul]
    # (1) dogrudan demo uzerinde (orijinal ses %25)
    on1 = silence_onsets(os.path.join(K, "demo_piper_1_00_3_00.mp4"), -30, 0.15)
    e1 = eslestir_onset(planlar, on1)
    sonuc["silencedetect_demo"] = dict(esik="-30dB d=0.15", onset_sayisi=len(on1), eslesen=sum(e["fark_sn"] is not None for e in e1),
                                      fark=ozet([e["fark_sn"] for e in e1]), satirlar=e1)
    # (2) yalniz anlatim (ayni adelay/amix mantigi, orijinal ses yok)
    fmt = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
    girdi, satir, et = [], [], []
    for k, i in enumerate(kabul):
        d = int(round((cz[i]["t_sn"] - bas) * 1000))
        girdi += ["-i", wavlar[i]]
        satir.append(f"[{k}:a]{fmt},adelay={d}|{d}[a{k}]")
        et.append(f"[a{k}]")
    satir.append(f"{''.join(et)}amix=inputs={len(et)}:normalize=0:duration=longest:dropout_transition=0,apad,atrim=0:{bit - bas}[aout]")
    fs = os.path.join(Z, "anlatim_yalniz_filtre.txt")
    open(fs, "w", encoding="utf-8").write(";\n".join(satir))
    yalniz = os.path.join(Z, "anlatim_yalniz.wav")
    ffmpeg(["-y"] + girdi + ["-/filter_complex", fs, "-map", "[aout]", yalniz])
    on2 = silence_onsets(yalniz, -40, 0.1)
    e2 = eslestir_onset(planlar, on2)
    for e in e2:
        e["bas_sessizlik_sn"] = lead[e["id"]]
        e["fark_eksi_sessizlik_sn"] = None if e["fark_sn"] is None else round(e["fark_sn"] - lead[e["id"]], 3)
    sonuc["silencedetect_yalniz_anlatim"] = dict(esik="-40dB d=0.1", onset_sayisi=len(on2), eslesen=sum(e["fark_sn"] is not None for e in e2),
                                                fark=ozet([e["fark_sn"] for e in e2]), fark_eksi_sessizlik=ozet([e["fark_eksi_sessizlik_sn"] for e in e2]),
                                                satirlar=e2)

    # kare dogrulugu: demo kare n  <->  kaynak kare round((bas)*FPS)+n  (kaynakta kare numarasiyla secim = yeniden konumlama yok)
    demo, kaynak = os.path.join(K, "demo_piper_1_00_3_00.mp4"), os.path.join(HERE, "barca_tactical.mp4")
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,start_time,r_frame_rate,nb_frames", "-of", "json", demo],
                                   capture_output=True, text=True).stdout)
    k0 = int(round(bas * FPS))
    kontrol = {}
    for dn in (0, int((bit - bas) * FPS) - 1):
        d = kare(demo, f"eq(n\\,{dn})")
        aday = kare(kaynak, f"between(n\\,{k0 + dn - 2}\\,{k0 + dn + 2})")
        boy = d.size
        ps = {k0 + dn - 2 + j: psnr(d, aday[j * boy:(j + 1) * boy]) for j in range(5) if aday.size >= (j + 1) * boy}
        en = max(ps, key=ps.get)
        kontrol[f"demo_kare_{dn}"] = dict(beklenen_kaynak_kare=k0 + dn, psnr_db=ps, en_benzer_kare=en, kayma_kare=en - (k0 + dn))
    sonuc["kare_dogrulugu"] = dict(yontem="video_birlestir.py: -ss/-to GIRDIDEN ONCE + yeniden kodlama (libx264); ffmpeg accurate_seek varsayilan acik",
                                  ffprobe_akislar=pr.get("streams"), kontrol=kontrol)
    return sonuc


# ---------------------------------------------------------------- 7d/7e
def etiketler(yol):
    import csv
    out = []
    for r in csv.DictReader(open(yol, encoding="utf-8-sig")):
        dk, sn = r["zaman"].split(":")
        out.append(dict(t=int(dk) * 60 + float(sn), tip=r["tip"].strip()))
    return out


def sentez(cizelge_yolu, ad):
    cikti = os.path.join(Z, f"anlatim_{ad}_piper.json")
    if not os.path.isfile(cikti):
        t = time.time()
        subprocess.run([PIPER_PY, os.path.abspath(__file__), "--_piper-sentez", cizelge_yolu, os.path.join(Z, f"wav_{ad}"), cikti], check=True)
        print(f"  sentez {ad}: {time.time() - t:.1f} sn", flush=True)
    return json.load(open(cikti, encoding="utf-8"))


def hata_olc(cz, lab, olaylar):
    """Anlatilan her olay (birlesik pasta her pas ayri) -> ayni tip etiket, |olay - etiket| <= 1 sn (en yakin, bire bir)."""
    adaylar = []
    for x in cz:
        if x.get("tur") not in ("olay", "olay_grup") or x.get("anahtar_ofset_sn") is None:
            continue
        kt = x["t_sn"] + x["anahtar_ofset_sn"]
        for oid in x.get("kaynak_olay_ids") or []:
            r = olaylar.get(oid)
            if r:
                adaylar.append(dict(cumle=x["id"], olay=oid, tip=r["tip"], olay_t=r["zaman_sn"], kelime_t=kt, tur=x["tur"]))
    ciftler = sorted(((abs(a["olay_t"] - l["t"]), ai, li) for ai, a in enumerate(adaylar) for li, l in enumerate(lab)
                      if a["tip"] == l["tip"] and abs(a["olay_t"] - l["t"]) <= ESLEME_TOL))
    ka, kl, es = set(), set(), []
    for _, ai, li in ciftler:
        if ai in ka or li in kl:
            continue
        ka.add(ai)
        kl.add(li)
        a = adaylar[ai]
        es.append(dict(a, etiket_t=lab[li]["t"], hata_sn=round(a["kelime_t"] - lab[li]["t"], 3)))
    h = [e["hata_sn"] for e in es]
    o = ozet(h)
    if h:
        o.update(abs_le_05=round(sum(abs(v) <= 0.5 for v in h) / len(h), 3), abs_le_10=round(sum(abs(v) <= 1.0 for v in h) / len(h), 3),
                 medyan_abs=round(st.median(abs(v) for v in h), 3))
    o.update(anlatilan_olay=len(adaylar), eslesen=len(es))
    return o, es


def main():
    os.makedirs(Z, exist_ok=True)
    olaylar = {r["id"]: r for r in json.load(open(os.path.join(HERE, "olaylar_zengin.json"), encoding="utf-8"))}
    sonuc = {"tarih": time.strftime("%Y-%m-%d %H:%M"), "not": "Sesler DINLENMEDI. Test seti (180-360) kullanilmadi. Piper kelime zaman bilgisi yok -> karakter_orani."}
    print("7a teknik...", flush=True)
    sonuc["7a_teknik"] = teknik()

    setler = {"gelistirme": (os.path.join(Z, "anlatim_dev.json"), os.path.join(HERE, "gercek_olaylar.csv"), 60.0, 180.0),
              "dogrulama": (os.path.join(Z, "anlatim_val.json"), os.path.join(HERE, "gercek_olaylar_val.csv"), 360.0, 420.0)}
    veri = {}
    for ad, (cy, ly, b, e) in setler.items():
        cz = sentez(cy, {"gelistirme": "dev", "dogrulama": "val"}[ad])
        lab = [l for l in etiketler(ly) if b <= l["t"] <= e + ESLEME_TOL]
        veri[ad] = (cz, lab, b)

    # (i) baslangic (gecikme 0.8, hizalama yok)
    for ad, (cz, lab, b) in veri.items():
        h, _ = hz.hizala(cz, "baslangic", 0.0, bas=b, olaylar=olaylar, girdi_dizini=HERE)
        o, es = hata_olc(h, lab, olaylar)
        sonuc.setdefault("7d_nesnel", {})[f"{ad}_baslangic"] = dict(ozet=o, eslesmeler=es, etiket_sayisi=len(lab))

    # (ii) kalibrasyon: pay izgarasi YALNIZ gelistirme
    cz, lab, b = veri["gelistirme"]
    izgara = []
    for k in range(-5, 16):
        pay = round(k / 10, 1)
        h, itilen = hz.hizala(cz, "anahtar", pay, bas=b, olaylar=olaylar, girdi_dizini=HERE)
        o, _ = hata_olc(h, lab, olaylar)
        izgara.append(dict(pay=pay, itilen=itilen, **{k2: o.get(k2) for k2 in ("n", "medyan", "medyan_abs", "ort", "abs_le_05", "abs_le_10")}))
    # olcut: |hata|<=0.5 orani en yuksek; esitlikte medyan |hata| en kucuk; sonra pay'i 0'a yakin (gereksiz kaydirma yok)
    sec = max(izgara, key=lambda r: (r["abs_le_05"] or 0, -(r["medyan_abs"] or 9), -abs(r["pay"])))
    P = sec["pay"]
    sonuc["7e_kalibrasyon"] = dict(olcut="max |hata|<=0.5 orani; esitlikte min medyan|hata|; sonra |pay| kucuk", secilen_pay=P, izgara=izgara)
    for ad, (cz2, lab2, b2) in veri.items():
        h, itilen = hz.hizala(cz2, "anahtar", P, bas=b2, olaylar=olaylar, girdi_dizini=HERE)
        o, es = hata_olc(h, lab2, olaylar)
        sonuc["7d_nesnel"][f"{ad}_anahtar_pay{P}"] = dict(ozet=o, eslesmeler=es, itilen=itilen, etiket_sayisi=len(lab2))
        if ad == "gelistirme":
            yol = os.path.join(Z, f"anlatim_dev_hizali_pay{P}.json")
            json.dump(h, open(yol, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            sonuc["hizali_gelistirme_cizelgesi"] = rel(yol)
    json.dump(sonuc, open(os.path.join(HERE, "zamanlama_sonuc.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    t = sonuc["7a_teknik"]
    print(json.dumps(dict(demo=t["silencedetect_demo"]["fark"], yalniz=t["silencedetect_yalniz_anlatim"]["fark"],
                          yalniz_eksi_sessizlik=t["silencedetect_yalniz_anlatim"]["fark_eksi_sessizlik"],
                          lead_piper=t["wav_sessizlik_piper"], lead_cb=t["wav_sessizlik_chatterbox"],
                          kare={k: (v["kayma_kare"], v["psnr_db"]) for k, v in t["kare_dogrulugu"]["kontrol"].items()}), ensure_ascii=False), flush=True)
    for k, v in sonuc["7d_nesnel"].items():
        print(k, v["ozet"], flush=True)
    print("secilen pay", P, flush=True)
    for r in izgara:
        print(r, flush=True)


if __name__ == "__main__":
    main()
