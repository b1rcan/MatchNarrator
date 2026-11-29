"""
tts_uret.py - Uctan uca hattin 2. adimi: anlatim zaman cizelgesindeki her cumleyi seslendir.
  --backend chatterbox : C:\\Users\\gorur\\tts_venv (Chatterbox Multilingual, GPU, language_id="tr", varsayilan HAZIR ses; ses klonlama YOK)
  --backend piper      : <proje>\\piper_venv (piper-tts, CPU, varsayilan model piper_modelleri/tr_TR-dfki-medium.onnx)
Betik hangi yorumlayiciyla baslatilirsa baslatilsin, dogru venv'de kendini yeniden calistirir (--_ic bayragi).
Cikti: tts_cikti_<backend>/NNN.wav, anlatim_zaman_cizelgesi_<backend>.json (sure_sn, wav, uretim_sn eklenmis), tts_uret_<backend>_log.json
"""
import argparse
import json
import os
import subprocess
import sys
import time
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
VENV = {"chatterbox": r"C:\Users\gorur\tts_venv\Scripts\python.exe",
        "piper": os.path.join(HERE, "piper_venv", "Scripts", "python.exe")}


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


def wav_suresi(yol):
    try:
        import soundfile as sf
        i = sf.info(yol)
        return i.frames / i.samplerate
    except Exception:
        with wave.open(yol) as w:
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

    def yaz(self, metin, yol):
        import torchaudio as ta
        self.torch.manual_seed(42)
        wav = self.m.generate(metin, language_id="tr")          # audio_prompt_path YOK: hazir varsayilan ses
        self.torch.cuda.synchronize()
        ta.save(yol, wav.cpu(), self.sr)


class Piper:
    def __init__(self, a):
        from piper import PiperVoice
        model = a.piper_model if os.path.isabs(a.piper_model) else os.path.join(HERE, a.piper_model)
        try:
            self.v = PiperVoice.load(model, use_cuda=False)
        except TypeError:
            self.v = PiperVoice.load(model)
        self.sr = getattr(getattr(self.v, "config", None), "sample_rate", None)

    def yaz(self, metin, yol):
        with wave.open(yol, "wb") as wf:
            if hasattr(self.v, "synthesize_wav"):           # piper-tts >= 1.3: synthesize_wav(text, Wave_write)
                self.v.synthesize_wav(metin, wf)
            else:                                           # yedek: synthesize(text) -> Iterable[AudioChunk]
                ilk = True
                for ch in self.v.synthesize(metin):
                    if ilk:
                        wf.setnchannels(getattr(ch, "sample_channels", 1))
                        wf.setsampwidth(getattr(ch, "sample_width", 2))
                        wf.setframerate(getattr(ch, "sample_rate", self.sr or 22050))
                        ilk = False
                    wf.writeframes(ch.audio_int16_bytes)


def ic(a):
    girdi = a.girdi if os.path.isabs(a.girdi) else os.path.join(HERE, a.girdi)
    cizelge = json.load(open(girdi, encoding="utf-8"))
    out_dir = os.path.join(HERE, f"tts_cikti_{a.backend}")
    os.makedirs(out_dir, exist_ok=True)
    if a.backend == "chatterbox":
        ollama_ps_uyari()
    g0 = nvsmi()
    t = time.time()
    motor = (Chatterbox if a.backend == "chatterbox" else Piper)(a)
    yukleme = time.time() - t
    g_yuk = nvsmi()
    print(f"[{a.backend}] model yuklendi {yukleme:.1f} sn, GPU {g0} -> {g_yuk} MiB, sr={motor.sr}", flush=True)
    kayit, g_tepe = [], g_yuk or 0
    for n, c in enumerate(cizelge, 1):
        yol = os.path.join(out_dir, f"{n:03d}.wav")
        t = time.time()
        motor.yaz(c["metin"], yol)
        dt = time.time() - t
        sure = wav_suresi(yol)
        g = nvsmi()
        g_tepe = max(g_tepe, g or 0)
        c.update(sure_sn=round(sure, 3), wav=os.path.relpath(yol, HERE).replace("\\", "/"), uretim_sn=round(dt, 3))
        kayit.append(dict(no=n, id=c.get("id"), uretim_sn=round(dt, 3), sure_sn=round(sure, 3), rtf=round(dt / sure, 3) if sure else None, gpu_mib=g))
        print(f"  {n:03d} {dt:6.2f} sn uretim, {sure:5.2f} sn ses, RTF {dt / max(sure, 1e-9):.2f} | {c['metin']}", flush=True)
    u = [k["uretim_sn"] for k in kayit]
    log = dict(backend=a.backend, python=sys.executable, model=("ChatterboxMultilingualTTS tr (varsayilan ses)" if a.backend == "chatterbox" else a.piper_model),
               sample_rate=motor.sr, girdi=os.path.basename(girdi), cumle=len(kayit), yukleme_sn=round(yukleme, 2),
               uretim_ort_sn=round(sum(u) / len(u), 3) if u else None, uretim_ort_ilk_haric_sn=round(sum(u[1:]) / len(u[1:]), 3) if len(u) > 1 else None,
               uretim_maks_sn=max(u) if u else None, uretim_toplam_sn=round(sum(u), 2),
               ses_toplam_sn=round(sum(k["sure_sn"] for k in kayit), 2),
               rtf_ort=round(sum(u) / max(sum(k["sure_sn"] for k in kayit), 1e-9), 3),
               tepe_ram_mib=tepe_ram_mib(), gpu_once_mib=g0, gpu_model_yuklu_mib=g_yuk, gpu_tepe_mib=g_tepe, gpu_sonra_mib=nvsmi(), cumleler=kayit)
    json.dump(cizelge, open(os.path.join(HERE, f"anlatim_zaman_cizelgesi_{a.backend}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(log, open(os.path.join(HERE, f"tts_uret_{a.backend}_log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in log.items() if k != "cumleler"}, ensure_ascii=False), flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser(description="Anlatim cizelgesini seslendir (chatterbox | piper)")
    ap.add_argument("--backend", choices=["chatterbox", "piper"], required=True)
    ap.add_argument("--girdi", default="anlatim_zaman_cizelgesi.json")
    ap.add_argument("--piper-model", default=os.path.join("piper_modelleri", "tr_TR-dfki-medium.onnx"))
    ap.add_argument("--_ic", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    hedef = VENV[a.backend]
    if not a._ic:
        if not os.path.exists(hedef):
            print(f"HATA: {a.backend} icin yorumlayici yok: {hedef}", file=sys.stderr)
            return 2
        if os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(os.path.abspath(hedef)):
            args = [hedef, os.path.abspath(__file__)] + [x for x in sys.argv[1:]] + ["--_ic"]
            env = dict(os.environ, PYTHONIOENCODING="utf-8")
            return subprocess.call(args, env=env)
    return ic(a)


if __name__ == "__main__":
    sys.exit(main())
