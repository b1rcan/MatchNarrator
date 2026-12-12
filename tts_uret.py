"""
tts_uret.py - Uctan uca hattin 2. adimi: anlatim zaman cizelgesindeki her cumleyi seslendir.
  --backend chatterbox : C:\\Users\\gorur\\tts_venv (Chatterbox Multilingual, GPU, language_id="tr", varsayilan HAZIR ses; ses klonlama YOK)
  --backend piper      : <proje>\\piper_venv (piper-tts, CPU, varsayilan model piper_modelleri/tr_TR-dfki-medium.onnx)
Betik hangi yorumlayiciyla baslatilirsa baslatilsin, dogru venv'de kendini yeniden calistirir (--_ic bayragi).
Telaffuz (OLCUM_17): DIS (baslatici) surecte telaffuz_sozlugu.json uygulanir -> her cumleye "konusma_metni" eklenir;
  SESLENDIRILEN = konusma_metni, cizelgedeki "metin" ORIJINAL kalir. Sozlukte olmayan buyuk harfli kelimeler loglanir.
Piper tekrarlanabilirlik: varsayilan noise_w_scale=0 (sure her calistirmada ayni); --piper-noise 0 ile ornekler de birebir ayni.
Cikti (etiket = --etiket; verilmezse sonek yok):
  tts_cikti_<backend>[_<etiket>]/NNN.wav, anlatim_zaman_cizelgesi_<backend>[_<etiket>].json (konusma_metni, sure_sn, wav, uretim_sn),
  tts_uret_<backend>[_<etiket>]_log.json, telaffuz_bilinmeyen_<backend>[_<etiket>].json. Tum yollar proje klasorune GORELI.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
VENV = {"chatterbox": r"C:\Users\gorur\tts_venv\Scripts\python.exe",
        "piper": os.path.join(HERE, "piper_venv", "Scripts", "python.exe")}


def goreli(p):
    """Proje klasorune goreli, '/' ayracli yol (mutlak yol loglanmaz)."""
    try:
        return os.path.relpath(os.path.abspath(p), HERE).replace("\\", "/")
    except ValueError:                       # farkli surucu
        return os.path.basename(p)


def yol(p):
    return p if os.path.isabs(p) else os.path.join(HERE, p)


def kok(a):
    """Cikti kok klasoru: --cikti-dir (verilirse) ya da proje klasoru (eski davranis)."""
    d = yol(a.cikti_dir) if getattr(a, "cikti_dir", None) else HERE
    os.makedirs(d, exist_ok=True)
    return d


def sonek(a):
    return f"_{a.etiket}" if a.etiket else ""


def nvsmi():
    try:
        return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                  capture_output=True, text=True).stdout.split()[0])
    except Exception:
        return None


def tepe_ram_mib():
    try:
        import psutil
        p = psutil.Process()
        mi = p.memory_info()
        return round(getattr(mi, "peak_wset", mi.rss) / 1048576, 1)
    except Exception:
        pass
    try:
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        c = PMC()
        c.cb = ctypes.sizeof(PMC)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        f = k32.K32GetProcessMemoryInfo
        f.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        f.restype = wintypes.BOOL
        if not f(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
            return None
        return round(c.PeakWorkingSetSize / 1048576, 1)
    except Exception:
        return None


def wav_suresi(p):
    try:
        import soundfile as sf
        i = sf.info(p)
        return i.frames / i.samplerate
    except Exception:
        with wave.open(p) as w:
            return w.getnframes() / w.getframerate()


def ollama_ps_uyari():
    try:
        r = subprocess.run(["ollama", "ps"], capture_output=True, text=True, timeout=20).stdout.strip().splitlines()
        if len(r) > 1:
            print("UYARI: Ollama'da yuklu model var (GPU paylasimi):", r[1:], "-> `ollama stop <model>` onerilir", flush=True)
    except Exception:
        pass


class Chatterbox:
    def __init__(self, a):
        import torch
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        self.torch = torch
        self.m = ChatterboxMultilingualTTS.from_pretrained(device="cuda")
        self.sr = self.m.sr
        self.ayar = {}

    def yaz(self, metin, p):
        import torchaudio as ta
        self.torch.manual_seed(42)
        wav = self.m.generate(metin, language_id="tr")          # audio_prompt_path YOK: hazir varsayilan ses
        self.torch.cuda.synchronize()
        ta.save(p, wav.cpu(), self.sr)


class Piper:
    def __init__(self, a):
        from piper import PiperVoice
        self.v = PiperVoice.load(yol(a.piper_model), use_cuda=False)
        cfg = getattr(self.v, "config", None)
        self.sr = getattr(cfg, "sample_rate", None)
        # Tekrarlanabilirlik: gurultu ONNX grafigi icinde (RandomNormal) uretildigi icin numpy/onnxruntime seed'i ETKILEMEZ.
        # Fonem sureleri noise_w_scale ile rastgelelesir -> 0 ise SURE sabit; noise_scale=0 ise ornekler de birebir ayni.
        self.ayar = dict(noise_scale=a.piper_noise if a.piper_noise is not None else getattr(cfg, "noise_scale", None),
                         noise_w_scale=a.piper_noise_w, length_scale=a.piper_length if a.piper_length is not None else getattr(cfg, "length_scale", None))
        self.syn = None
        try:
            from piper.config import SynthesisConfig
            self.syn = SynthesisConfig(noise_scale=self.ayar["noise_scale"], noise_w_scale=self.ayar["noise_w_scale"], length_scale=self.ayar["length_scale"])
        except Exception as e:                                   # eski surum: ayar uygulanamaz -> loga yaz
            self.ayar["uyari"] = f"SynthesisConfig yok: {e}"

    def yaz(self, metin, p):
        with wave.open(p, "wb") as wf:
            if hasattr(self.v, "synthesize_wav"):           # piper-tts >= 1.3: synthesize_wav(text, Wave_write, syn_config)
                self.v.synthesize_wav(metin, wf, syn_config=self.syn)
            else:                                           # yedek: synthesize(text) -> Iterable[AudioChunk]
                ilk = True
                for ch in self.v.synthesize(metin, syn_config=self.syn):
                    if ilk:
                        wf.setnchannels(getattr(ch, "sample_channels", 1))
                        wf.setsampwidth(getattr(ch, "sample_width", 2))
                        wf.setframerate(getattr(ch, "sample_rate", self.sr or 22050))
                        ilk = False
                    wf.writeframes(ch.audio_int16_bytes)


def hazirla(a):
    """DIS surec: cizelgeyi oku, telaffuz uygula (konusma_metni), bilinmeyen kelimeleri logla. Donus: (cizelge, sozluk_bilgisi)."""
    cizelge = json.load(open(yol(a.girdi), encoding="utf-8"))
    if a.sozluk_yok:
        for c in cizelge:
            c["konusma_metni"] = c["metin"]
        return cizelge, dict(sozluk=None)
    import telaffuz as tl
    sz = tl.sozluk_yukle(a.sozluk)
    bil = {}
    for c in cizelge:
        c["konusma_metni"] = tl.uygula(c["metin"], sz)
        for w, basta in tl.bilinmeyen_buyuk_harfli(c["metin"], sz):
            k = bil.setdefault(w, dict(kelime=w, kac_kez=0, ornek_id=c.get("id"), ornek_cumle=c["metin"], cumle_basi=True))
            k["kac_kez"] += 1
            k["cumle_basi"] = k["cumle_basi"] and basta          # yalniz cumle basinda gorulduyse True (buyuk harf yazim kuralindan olabilir)
    liste = sorted(bil.values(), key=lambda x: (x["cumle_basi"], -x["kac_kez"], x["kelime"]))
    bp = os.path.join(kok(a), f"telaffuz_bilinmeyen_{a.backend}{sonek(a)}.json")
    json.dump(dict(_aciklama="Sozlukte olmayan, buyuk harfle baslayan kelimeler (olasi yabanci/ozel ad). cumle_basi=True: yalniz cumle basinda goruldu "
                             "(cogunlukla siradan kelime). Gerekirse telaffuz_sozlugu.json 'kelimeler' ya da 'bilinen_ozel_adlar' alanina ekleyin.",
                   sozluk=goreli(yol(a.sozluk)), girdi=goreli(yol(a.girdi)), kelimeler=liste),
              open(bp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    degisen = sum(c["konusma_metni"] != c["metin"] for c in cizelge)
    print(f"[telaffuz] {degisen}/{len(cizelge)} cumle degisti; bilinmeyen buyuk harfli: "
          f"{[x['kelime'] for x in liste if not x['cumle_basi']]} (yalniz cumle basi: {[x['kelime'] for x in liste if x['cumle_basi']]}) -> {goreli(bp)}", flush=True)
    return cizelge, dict(sozluk=goreli(yol(a.sozluk)), degisen_cumle=degisen, bilinmeyen_kelime=len(liste), bilinmeyen_log=goreli(bp))


def ic(a, cizelge, tel_bilgi):
    out_dir = os.path.join(kok(a), f"tts_cikti_{a.backend}{sonek(a)}")
    os.makedirs(out_dir, exist_ok=True)
    if a.backend == "chatterbox":
        ollama_ps_uyari()
    g0 = nvsmi()
    t = time.time()
    motor = (Chatterbox if a.backend == "chatterbox" else Piper)(a)
    yukleme = time.time() - t
    g_yuk = nvsmi()
    print(f"[{a.backend}] model yuklendi {yukleme:.1f} sn, GPU {g0} -> {g_yuk} MiB, sr={motor.sr}, ayar={motor.ayar}", flush=True)
    kayit, g_tepe = [], g_yuk or 0
    for n, c in enumerate(cizelge, 1):
        p = os.path.join(out_dir, f"{n:03d}.wav")
        konusma = c.get("konusma_metni") or c["metin"]
        t = time.time()
        motor.yaz(konusma, p)
        dt = time.time() - t
        sure = wav_suresi(p)
        g = nvsmi()
        g_tepe = max(g_tepe, g or 0)
        c.update(sure_sn=round(sure, 3), wav=goreli(p), uretim_sn=round(dt, 3))
        kayit.append(dict(no=n, id=c.get("id"), uretim_sn=round(dt, 3), sure_sn=round(sure, 3), rtf=round(dt / sure, 3) if sure else None, gpu_mib=g))
        print(f"  {n:03d} {dt:6.2f} sn uretim, {sure:5.2f} sn ses, RTF {dt / max(sure, 1e-9):.2f} | {konusma}", flush=True)
    u = [k["uretim_sn"] for k in kayit]
    log = dict(backend=a.backend, etiket=a.etiket, python=goreli(sys.executable),
               model=("ChatterboxMultilingualTTS tr (varsayilan ses)" if a.backend == "chatterbox" else goreli(yol(a.piper_model))),
               ayar=motor.ayar, telaffuz=tel_bilgi, sample_rate=motor.sr, girdi=goreli(yol(a.girdi)), cumle=len(kayit), yukleme_sn=round(yukleme, 2),
               uretim_ort_sn=round(sum(u) / len(u), 3) if u else None, uretim_ort_ilk_haric_sn=round(sum(u[1:]) / len(u[1:]), 3) if len(u) > 1 else None,
               uretim_maks_sn=max(u) if u else None, uretim_toplam_sn=round(sum(u), 2),
               ses_toplam_sn=round(sum(k["sure_sn"] for k in kayit), 2),
               rtf_ort=round(sum(u) / max(sum(k["sure_sn"] for k in kayit), 1e-9), 3),
               tepe_ram_mib=tepe_ram_mib(), gpu_once_mib=g0, gpu_model_yuklu_mib=g_yuk, gpu_tepe_mib=g_tepe, gpu_sonra_mib=nvsmi(), cumleler=kayit)
    cp = os.path.join(kok(a), f"anlatim_zaman_cizelgesi_{a.backend}{sonek(a)}.json")
    lp = os.path.join(kok(a), f"tts_uret_{a.backend}{sonek(a)}_log.json")
    json.dump(cizelge, open(cp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(log, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in log.items() if k != "cumleler"}, ensure_ascii=False), flush=True)
    print("yazildi:", goreli(cp), "|", goreli(lp), flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser(description="Anlatim cizelgesini seslendir (chatterbox | piper)")
    ap.add_argument("--backend", choices=["chatterbox", "piper"], required=True)
    ap.add_argument("--girdi", default="anlatim_zaman_cizelgesi.json")
    ap.add_argument("--etiket", default=None, help="cikti adi soneki (mevcut ciktilari ezmemek icin): tts_cikti_<backend>_<etiket>/ ...")
    ap.add_argument("--cikti-dir", default=None, help="ciktilarin yazilacagi klasor (vars. proje klasoru); analiz.py --anlatim kullanir")
    ap.add_argument("--sozluk", default="telaffuz_sozlugu.json", help="telaffuz sozlugu (JSON)")
    ap.add_argument("--sozluk-yok", action="store_true", help="telaffuz katmanini kapat (konusma_metni = metin)")
    ap.add_argument("--piper-model", default=os.path.join("piper_modelleri", "tr_TR-dfki-medium.onnx"))
    ap.add_argument("--piper-noise", type=float, default=None, help="Piper noise_scale (vars.: model degeri 0.667; 0 -> ornekler birebir ayni)")
    ap.add_argument("--piper-noise-w", type=float, default=0.0, help="Piper noise_w_scale (vars. 0 -> sure tekrarlanabilir; model degeri 0.8)")
    ap.add_argument("--piper-length", type=float, default=None, help="Piper length_scale (vars. model degeri; <1 hizli)")
    ap.add_argument("--_ic", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--_hazir", default=None, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a._ic and a._hazir:                                   # ic surec: dis surecin hazirladigi cizelge
        paket = json.load(open(a._hazir, encoding="utf-8"))
        return ic(a, paket["cizelge"], paket["telaffuz"])
    cizelge, tel = hazirla(a)                                # DIS surec: telaffuz burada
    hedef = VENV[a.backend]
    if not os.path.exists(hedef):
        print(f"HATA: {a.backend} icin yorumlayici yok: {goreli(hedef)}", file=sys.stderr)
        return 2
    if os.path.normcase(os.path.abspath(sys.executable)) == os.path.normcase(os.path.abspath(hedef)):
        return ic(a, cizelge, tel)
    fd, tmp = tempfile.mkstemp(suffix=".json", prefix="tts_hazir_")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(dict(cizelge=cizelge, telaffuz=tel), f, ensure_ascii=False)
    try:
        args = [hedef, os.path.abspath(__file__)] + [x for x in sys.argv[1:]] + ["--_ic", "--_hazir", tmp]
        return subprocess.call(args, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    finally:
        os.remove(tmp)


if __name__ == "__main__":
    sys.exit(main())
