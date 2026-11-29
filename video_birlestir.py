"""
video_birlestir.py - Uctan uca hattin 3. adimi: videonun [bas, bit] araligini kes, anlatim wav'larini t_sn aninda baslatarak karistir.
Kural: siralanmis cumlelerde son KABUL edilen cumlenin sesi (t_sn + sure_sn) bir sonrakinin baslangicini asarsa SONRAKI atilir.
Orijinal ses varsa %25'e indirilir (volume=0.25). Karisim: amix normalize=0. Video: libx264 veryfast crf 23 (--nvenc ile h264_nvenc).
Cikti: --cikti mp4 ve video_birlestir_<etiket>_log.json (etiket: girdi adindaki backend ya da --etiket)
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def yol(p):
    return p if os.path.isabs(p) else os.path.join(HERE, p)


def ffprobe(p, *args):
    return subprocess.run(["ffprobe", "-v", "error", *args, "-of", "json", p], capture_output=True, text=True, encoding="utf-8").stdout


def ses_akisi_var(video):
    s = json.loads(ffprobe(video, "-select_streams", "a", "-show_entries", "stream=index,codec_name"))
    return bool(s.get("streams"))


def sec(cizelge, bas, bit):
    """Cakisma ve aralik kontrolu. Donus: kabul, atilan (sebep ile), bit'i asan (kabul edilmis ama sesi bit'i geciyor)."""
    kabul, atilan, tasan = [], [], []
    for c in sorted(cizelge, key=lambda x: x["t_sn"]):
        if c["t_sn"] < bas or c["t_sn"] >= bit:
            atilan.append(dict(id=c.get("id"), t_sn=c["t_sn"], sebep="aralik_disi"))
            continue
        if kabul and kabul[-1]["t_sn"] + kabul[-1]["sure_sn"] > c["t_sn"]:
            atilan.append(dict(id=c.get("id"), t_sn=c["t_sn"], sebep=f"cakisma: {kabul[-1].get('id')} sesi {kabul[-1]['t_sn'] + kabul[-1]['sure_sn']:.2f} sn'ye kadar suruyor"))
            continue
        kabul.append(c)
        if c["t_sn"] + c["sure_sn"] > bit:
            tasan.append(dict(id=c.get("id"), t_sn=c["t_sn"], bitis=round(c["t_sn"] + c["sure_sn"], 2), kesilen_sn=round(c["t_sn"] + c["sure_sn"] - bit, 2)))
    return kabul, atilan, tasan


def main():
    ap = argparse.ArgumentParser(description="Video araligi + anlatim seslerini birlestir (ffmpeg)")
    ap.add_argument("--girdi", required=True, help="anlatim_zaman_cizelgesi_<backend>.json (t_sn, sure_sn, wav)")
    ap.add_argument("--video", default="barca_tactical.mp4")
    ap.add_argument("--bas", type=float, default=60.0)
    ap.add_argument("--bit", type=float, default=180.0)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--orijinal-ses", type=float, default=0.25, help="orijinal ses carpani (varsa)")
    ap.add_argument("--nvenc", action="store_true", help="libx264 yerine h264_nvenc")
    ap.add_argument("--etiket", default=None, help="log adi icin; verilmezse girdi adindan cikarilir")
    ap.add_argument("--log-dir", default=None, help="log klasoru (verilmezse proje klasoru)")
    a = ap.parse_args()

    girdi, video, cikti = yol(a.girdi), yol(a.video), yol(a.cikti)
    cizelge = json.load(open(girdi, encoding="utf-8"))
    eksik = [c.get("id") for c in cizelge if "sure_sn" not in c or "wav" not in c]
    if eksik:
        print("HATA: sure_sn/wav alani olmayan cumleler (once tts_uret.py):", eksik, file=sys.stderr)
        return 2
    kabul, atilan, tasan = sec(cizelge, a.bas, a.bit)
    sure = a.bit - a.bas
    orij = ses_akisi_var(video)
    for c in atilan:
        print("ATILDI:", c, flush=True)
    for c in tasan:
        print("UYARI: ses bit'i asiyor (kesilecek):", c, flush=True)

    cmd = ["ffmpeg", "-hide_banner", "-y", "-ss", f"{a.bas:.3f}", "-to", f"{a.bit:.3f}", "-i", video]
    for c in kabul:
        cmd += ["-i", yol(c["wav"])]
    fmt = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
    satir, etiketler = [], []
    if orij:
        satir.append(f"[0:a]{fmt},volume={a.orijinal_ses}[orij]")
        etiketler.append("[orij]")
    for i, c in enumerate(kabul, 1):
        d = max(int(round((c["t_sn"] - a.bas) * 1000)), 0)
        satir.append(f"[{i}:a]{fmt},adelay={d}|{d}[a{i}]")
        etiketler.append(f"[a{i}]")
    if not etiketler:
        satir.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{sure}[aout]")
    elif len(etiketler) == 1:
        satir.append(f"{etiketler[0]}apad,atrim=0:{sure}[aout]")
    else:
        satir.append(f"{''.join(etiketler)}amix=inputs={len(etiketler)}:normalize=0:duration=longest:dropout_transition=0,apad,atrim=0:{sure}[aout]")
    fd, script = tempfile.mkstemp(suffix=".txt", prefix="filtre_")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(";\n".join(satir))
    venc = ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "23"] if a.nvenc else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23"]
    cmd += ["-/filter_complex", script,          # ffmpeg 7+: dosyadan okuma (-filter_complex_script kaldirildi)
"-map", "0:v:0", "-map", "[aout]", *venc, "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{sure:.3f}", "-movflags", "+faststart", cikti]
    t = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.time() - t
    os.remove(script)
    if r.returncode != 0:
        print(r.stderr[-3000:], file=sys.stderr)
        print("HATA: ffmpeg basarisiz", file=sys.stderr)
        return r.returncode
    p = json.loads(ffprobe(cikti, "-show_entries", "format=duration,size:stream=codec_type,codec_name"))
    etiket = a.etiket or os.path.splitext(os.path.basename(girdi))[0].replace("anlatim_zaman_cizelgesi_", "").replace("anlatim_zaman_cizelgesi", "genel")
    log = dict(girdi=os.path.basename(girdi), video=os.path.basename(video), bas=a.bas, bit=a.bit, orijinal_ses_var=orij,
               orijinal_ses_carpani=a.orijinal_ses if orij else None, toplam_cumle=len(cizelge), kabul=len(kabul),
               atilan=len([x for x in atilan if x["sebep"] != "aralik_disi"]), aralik_disi=len([x for x in atilan if x["sebep"] == "aralik_disi"]),
               atilan_ayrinti=atilan, bit_asan=tasan, kabul_ids=[c.get("id") for c in kabul],
               ses_baslangic_olay_farki_sn=[round(c["t_sn"] - c["olay_t_sn"], 2) for c in kabul if c.get("olay_t_sn") is not None],
               video_kodlayici=venc[1], ffmpeg_sn=round(dt, 1), cikti=os.path.relpath(cikti, HERE) if cikti.startswith(HERE) else cikti,
               cikti_mb=round(int(p["format"]["size"]) / 1048576, 2), cikti_sure_sn=round(float(p["format"]["duration"]), 2),
               cikti_akislar=[s["codec_type"] + ":" + s["codec_name"] for s in p.get("streams", [])])
    log_dir = yol(a.log_dir) if a.log_dir else HERE
    lp = os.path.join(log_dir, f"video_birlestir_{etiket}_log.json")
    json.dump(log, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in log.items() if k not in ("atilan_ayrinti", "kabul_ids", "ses_baslangic_olay_farki_sn")}, ensure_ascii=False))
    print("yazildi:", cikti, "|", lp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
