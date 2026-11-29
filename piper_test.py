"""
piper_test.py - tts_chatterbox_test.py ile AYNI 10 sablon cumlesini Piper (tr_TR-dfki-medium, CPU) ile sentezle; sure, RTF, RAM, GPU olc.
AYRI venv'de calisir: <proje>\\piper_venv (piper-tts 1.8.0). Ana .venv ve tts_venv KULLANILMAZ.
Cikti: piper_ornekler/NN.wav, piper_olcum.json
"""
import ctypes
import ctypes.wintypes
import json
import os
import subprocess
import time
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "piper_ornekler")
MODEL = os.path.join(HERE, "piper_modelleri", "tr_TR-dfki-medium.onnx")
os.makedirs(OUT, exist_ok=True)

sablon = json.load(open(os.path.join(HERE, "spiker_sablon_v2.json"), encoding="utf-8"))
gor, cumleler = set(), []
for x in sablon:                       # tts_chatterbox_test.py ile ayni secim: ilk 10 BENZERSIZ sablon cumlesi
    if x["metin"] not in gor:
        gor.add(x["metin"])
        cumleler.append((x["id"], x["metin"]))
    if len(cumleler) == 10:
        break


class PMC(ctypes.Structure):
    _fields_ = [("cb", ctypes.wintypes.DWORD), ("PageFaultCount", ctypes.wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]


_k32, _psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
_k32.GetCurrentProcess.restype = ctypes.wintypes.HANDLE
_psapi.GetProcessMemoryInfo.argtypes = [ctypes.wintypes.HANDLE, ctypes.POINTER(PMC), ctypes.wintypes.DWORD]
_psapi.GetProcessMemoryInfo.restype = ctypes.wintypes.BOOL


def ram_mib():
    c = PMC()
    c.cb = ctypes.sizeof(PMC)
    _psapi.GetProcessMemoryInfo(_k32.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return round(c.WorkingSetSize / 1048576, 1), round(c.PeakWorkingSetSize / 1048576, 1)


def nvsmi():
    try:
        return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
    except Exception:
        return None


from piper import PiperVoice  # noqa: E402

v0, r0 = nvsmi(), ram_mib()
t = time.time()
voice = PiperVoice.load(MODEL, use_cuda=False)
yukleme = time.time() - t
v_yuk, r_yuk = nvsmi(), ram_mib()
print(f"model yuklendi: {yukleme:.2f} sn, RAM {r0[0]} -> {r_yuk[0]} MiB, VRAM {v0} -> {v_yuk} MiB", flush=True)

sonuc = []
for n, (sid, metin) in enumerate(cumleler, 1):
    fn = os.path.join(OUT, f"{n:02d}.wav")
    t = time.time()
    with wave.open(fn, "wb") as w:
        voice.synthesize_wav(metin, w)
    dt = time.time() - t
    with wave.open(fn) as w:
        sure, sr = w.getnframes() / w.getframerate(), w.getframerate()
    sonuc.append(dict(id=sid, metin=metin, uretim_sn=round(dt, 3), ses_suresi_sn=round(sure, 2), rtf=round(dt / sure, 3),
                      dosya=os.path.basename(fn), sr=sr, vram_nvsmi_mib=nvsmi(), ram_mib=ram_mib()[0]))
    print(sonuc[-1], flush=True)
meta = dict(model="piper-tts 1.8.0, tr_TR-dfki-medium (onnxruntime CPU, use_cuda=False)", dil="tr", yukleme_sn=round(yukleme, 2),
            ram_once_mib=r0[0], ram_model_yuklu_mib=r_yuk[0], ram_tepe_mib=ram_mib()[1],
            vram_once_mib=v0, vram_model_yuklu_mib=v_yuk, vram_tepe_nvsmi_mib=max(s["vram_nvsmi_mib"] or 0 for s in sonuc),
            ilk_cumle_sn=sonuc[0]["uretim_sn"], ort_uretim_sn=round(sum(s["uretim_sn"] for s in sonuc) / len(sonuc), 3),
            ort_uretim_sn_ilk_haric=round(sum(s["uretim_sn"] for s in sonuc[1:]) / max(len(sonuc) - 1, 1), 3),
            ort_rtf=round(sum(s["rtf"] for s in sonuc) / len(sonuc), 3), ort_ses_suresi_sn=round(sum(s["ses_suresi_sn"] for s in sonuc) / len(sonuc), 2),
            not_="Ses kalitesi DINLENMEDI.", cumleler=sonuc)
json.dump(meta, open(os.path.join(HERE, "piper_olcum.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("BITTI")
