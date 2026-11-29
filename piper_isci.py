"""piper_isci.py - piper_venv'de calisan kalici Piper isci sureci (eszamanli_olcum.py tarafindan baslatilir).
stdin: satir basina JSON {"id", "metin", "wav"} ; stdout: satir basina JSON {"id", "uretim_sn", "sure_sn"}. Bos satir = cikis.
CPU (use_cuda=False)."""
import json
import sys
import time
import wave

from piper import PiperVoice

t = time.time()
voice = PiperVoice.load(sys.argv[1], use_cuda=False)
print(json.dumps({"hazir": True, "yukleme_sn": round(time.time() - t, 3)}), flush=True)
for satir in sys.stdin:
    if not satir.strip():
        break
    g = json.loads(satir)
    t = time.time()
    with wave.open(g["wav"], "wb") as w:
        voice.synthesize_wav(g["metin"], w)
    dt = time.time() - t
    with wave.open(g["wav"]) as w:
        sure = w.getnframes() / w.getframerate()
    print(json.dumps({"id": g["id"], "uretim_sn": round(dt, 3), "sure_sn": round(sure, 3)}), flush=True)
