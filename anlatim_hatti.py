"""anlatim_hatti.py - analiz.py ciktisindan anlatimli video: olaylar -> korumali spiker -> telaffuz -> Piper -> altyazili mp4.

analiz.py --anlatim bu modulun uret() fonksiyonunu cagirir; tek basina da calisir:
  .venv\\Scripts\\python.exe anlatim_hatti.py <analiz_cikti_klasoru> [--mod korumali|sablon] [--model gemma3:4b]
                                             [--takim-adlari "İngiltere,Japonya"] [--uzerine]
Adimlar (mevcut betikler, ayarlari DEGISMEDI; yalniz girdi/cikti yollari ve takim adlari verilir):
  1 olay_zenginlestir.py  events.csv + oyuncu/top/homografi -> anlatim/olaylar_zengin.json
  2 spiker_ozet.py        10 sn pencere ozetleri            -> anlatim/pencere_ozet.json
  3 spiker_akis.py        sablon v3 (olay-once) + korumali LLM (Ollama), varsayilan gecikme/grup zamani -> anlatim/anlatim_zaman_cizelgesi.json
  4 tts_uret.py           telaffuz_sozlugu.json + Piper (tr_TR-dfki-medium, CPU) -> anlatim/tts_cikti_piper/, anlatim_zaman_cizelgesi_piper.json
  5 video_birlestir.py    aralik kesimi + ses karisimi + .vtt -> anlatim/anlatim_ham.mp4, anlatim_ham.vtt
  6 ffmpeg subtitles      altyaziyi videoya yakar             -> anlatim/anlatimli.mp4
Takim adlari: --takim-adlari verilmezse kurulum json'undaki takim_A/takim_B ("A = Ingiltere (beyaz)" -> "Ingiltere").
Ad dosyasi anlatim/takimlar.json; spiker/olgu kontrolu MN_TAKIM_CONFIG ile bunu kullanir (takim_config.py).
TEST KILIDI: aralik kilitli araliga degerse hicbir sey okunmadan durur (test_kilidi.kilit_kontrol).
Sonuc ozeti: anlatim/anlatim_bilgi.json.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
ADIM = 6


def takim_adi(metin, harf):
    """'A = Ingiltere (beyaz)' -> 'Ingiltere'; bicim tutmazsa metnin kendisi (bossa harf)."""
    m = re.match(r"\s*[AB]\s*=\s*([^()]+)", metin or "")
    ad = (m.group(1) if m else (metin or "")).strip()
    return ad or harf


def calistir(no, ad, komut, log, env=None):
    print(f"[ANLATIM {no}/{ADIM}] {ad}", flush=True)
    t = time.time()
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(f"\n$ {' '.join(komut)}\n")
        fh.flush()
        p = subprocess.Popen(komut, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env=dict(env or os.environ, PYTHONIOENCODING="utf-8"))
        for satir in iter(p.stdout.readline, b""):
            s = satir.decode("utf-8", errors="replace")
            fh.write(s)
            fh.flush()
            print("    " + s.rstrip(), flush=True)
        kod = p.wait()
    if kod != 0:
        raise SystemExit(f"HATA: anlatim adimi {no} ({ad}) cikis kodu {kod} (bkz. {log})")
    return round(time.time() - t, 1)


def uret(cikti, mod="korumali", model="gemma3:4b", takim_adlari=None, uzerine=False):
    cikti = os.path.abspath(cikti)
    meta = json.load(open(os.path.join(cikti, "meta.json"), encoding="utf-8"))
    bilgi_a = json.load(open(os.path.join(cikti, "analiz_bilgi.json"), encoding="utf-8"))
    video = bilgi_a["video"]
    fps = float(meta["fps"])
    bas, bit = meta["start_frame"] / fps, meta["end_frame"] / fps
    from test_kilidi import kilit_kontrol
    kilit_kontrol(video, bas, bit, "anlatim_hatti.py")
    if abs(fps - 25.0) > 1e-6:
        raise SystemExit(f"HATA: anlatim hatti 25 fps varsayar (olay_zenginlestir/spiker_ozet FPS sabiti); video {fps} fps")
    if bas != int(bas) or bit != int(bit):
        raise SystemExit("HATA: anlatim icin aralik tam saniye olmali (10 sn pencere ozetleri)")
    try:
        rel = os.path.relpath(cikti, HERE)
    except ValueError:
        raise SystemExit("HATA: cikti klasoru proje ile ayni surucude olmali (betikler proje-goreli yol bekliyor)")
    if ":" in rel:
        raise SystemExit(f"HATA: cikti yolunda ':' olamaz: {rel}")

    ad = os.path.join(cikti, "anlatim")
    if os.path.isdir(ad) and os.listdir(ad) and not uzerine:
        raise SystemExit(f"HATA: {ad} bos degil (--uzerine ile ustune yazilir)")
    os.makedirs(ad, exist_ok=True)
    log = os.path.join(ad, "anlatim_log.txt")
    open(log, "w", encoding="utf-8").close()

    if takim_adlari:
        a_ad, b_ad = [x.strip() for x in takim_adlari.split(",")]
    else:
        k = json.load(open(bilgi_a["m3"]["kurulum"], encoding="utf-8"))
        a_ad, b_ad = takim_adi(k.get("takim_A"), "A"), takim_adi(k.get("takim_B"), "B")
    takimlar = os.path.join(ad, "takimlar.json")
    json.dump({"A": a_ad, "B": b_ad}, open(takimlar, "w", encoding="utf-8"), ensure_ascii=False)
    env = dict(os.environ, MN_TAKIM_CONFIG=takimlar)

    zengin = os.path.join(ad, "olaylar_zengin.json")
    pencere = os.path.join(ad, "pencere_ozet.json")
    cizelge = os.path.join(ad, "anlatim_zaman_cizelgesi.json")
    cizelge_tts = os.path.join(ad, "anlatim_zaman_cizelgesi_piper.json")
    ham = os.path.join(ad, "anlatim_ham.mp4")
    son = os.path.join(ad, "anlatimli.mp4")
    b, e = f"{bas:g}", f"{bit:g}"
    t0 = time.time()
    sure = {}
    sure["1_olay_zenginlestir"] = calistir(1, "olay_zenginlestir.py", [PY, "olay_zenginlestir.py", "--config", takimlar, "--out", zengin,
                                                                     "--kaynak", f"analiz:{rel}"], log, env)
    sure["2_spiker_ozet"] = calistir(2, "spiker_ozet.py", [PY, "spiker_ozet.py", "--olaylar", zengin, "--config", takimlar, "--cikti", pencere,
                                                          "--kaynak", f"analiz:{rel}:{int(bas)}:{int(bit)}"], log, env)
    sure["3_spiker_akis"] = calistir(3, f"spiker_akis.py ({mod}, sablon v3, {model})",
                                     [PY, "spiker_akis.py", "--bas", b, "--bit", e, "--mod", mod, "--model", model, "--sablon", "v3",
                                      "--olaylar", zengin, "--pencere", pencere, "--kaynak", "analiz", "--cikti", cizelge], log, env)
    sure["4_tts_uret"] = calistir(4, "tts_uret.py (piper)", [PY, "tts_uret.py", "--backend", "piper", "--girdi", cizelge, "--cikti-dir", ad],
                                  log, env)
    sure["5_video_birlestir"] = calistir(5, "video_birlestir.py", [PY, "video_birlestir.py", "--girdi", cizelge_tts, "--video", video,
                                                                  "--bas", b, "--bit", e, "--cikti", ham, "--etiket", "piper",
                                                                  "--log-dir", ad, "--kuyruk", "3"], log, env)
    vtt = os.path.splitext(ham)[0] + ".vtt"
    if not os.path.exists(vtt):
        raise SystemExit("HATA: video_birlestir .vtt uretmedi")
    print(f"[ANLATIM 6/{ADIM}] altyazi videoya yakiliyor -> {son}", flush=True)
    t = time.time()
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", os.path.basename(ham),
                        "-vf", f"subtitles={os.path.basename(vtt)}:force_style='FontSize=20,Outline=2'",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "copy", os.path.basename(son)],
                       cwd=ad, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"HATA: ffmpeg altyazi yakma basarisiz: {r.stderr.strip()[-500:]}")
    sure["6_altyazi"] = round(time.time() - t, 1)

    ciz = json.load(open(cizelge, encoding="utf-8"))
    ozet = json.load(open(os.path.splitext(cizelge)[0] + "_ozet.json", encoding="utf-8"))
    vb = json.load(open(os.path.join(ad, "video_birlestir_piper_log.json"), encoding="utf-8"))
    bilgi = dict(tarih=datetime.datetime.now().isoformat(timespec="seconds"), analiz_cikti=cikti, video=video, aralik_sn=[bas, bit],
                 takimlar={"A": a_ad, "B": b_ad}, mod=mod, model=model if mod == "korumali" else None, sablon="v3",
                 cumle=len(ciz), kaynak_dagilimi=ozet.get("kaynak_dagilimi"), tur_dagilimi=ozet.get("tur_dagilimi"),
                 videoya_giren_cumle=len(vb.get("kabul_ids") or []), atilan_cumle=vb.get("atilan"),
                 cikti=dict(video=son, ham_video=ham, altyazi=vtt, cizelge=cizelge_tts), sure_sn=dict(sure, toplam=round(time.time() - t0, 1)),
                 git=subprocess.run(["git", "-C", HERE, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip())
    json.dump(bilgi, open(os.path.join(ad, "anlatim_bilgi.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"ANLATIM BITTI: {son} | {len(ciz)} cumle | {bilgi['sure_sn']['toplam']:.0f} sn", flush=True)
    return bilgi


def main():
    ap = argparse.ArgumentParser(description="analiz.py ciktisindan anlatimli, altyazili mp4")
    ap.add_argument("cikti", help="analiz.py --cikti klasoru (olaylar.csv, meta.json, analiz_bilgi.json)")
    ap.add_argument("--mod", choices=["korumali", "sablon"], default="korumali")
    ap.add_argument("--model", default="gemma3:4b", help="korumali modda Ollama modeli")
    ap.add_argument("--takim-adlari", default=None, help='"A_adi,B_adi" (vars. kurulum json takim_A/takim_B)')
    ap.add_argument("--uzerine", action="store_true", help="dolu anlatim/ klasorunun ustune yaz")
    a = ap.parse_args()
    uret(a.cikti, a.mod, a.model, a.takim_adlari, a.uzerine)


if __name__ == "__main__":
    main()
