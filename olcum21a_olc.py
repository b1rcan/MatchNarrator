"""
olcum21a_olc.py - OLCUM_21a: mevcut (v2.1) hattin yeni bir macta calisip calismadigini olcer.

HICBIR esik/parametre degismez. extract_v2.py yalnizca VIDEO satiri degistirilerek (bellekte)
calistirilir; saha_kalibrasyon.py ve events_v2.py oldugu gibi --out-dir/--in-dir ile calisir.
Etiket dosyalarina dokunulmaz (events_v2 --in-dir verilince etiket degerlendirmesini atlar).

Kullanim:
  python olcum21a_olc.py --video videolar/X.mp4 --start 300 --dur 20 --tag yeni_300
Cikti: olcum21a/<tag>/ (players.csv, ball_candidates.csv, homography.csv, teams.csv, ...),
       olcum21a/<tag>/ozet.json, olcum21a_gorseller/<tag>.jpg
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

import cv2
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--video", required=True)
ap.add_argument("--start", type=float, required=True)
ap.add_argument("--dur", type=float, required=True)
ap.add_argument("--tag", required=True)
a = ap.parse_args()
from test_kilidi import kilit_kontrol  # TEST_KILIDI.md: kilitli araliklar islenmez
kilit_kontrol(os.path.join(HERE, a.video), a.start, a.start + a.dur, "olcum21a_olc")
OUT = os.path.join(HERE, "olcum21a", a.tag)
os.makedirs(OUT, exist_ok=True)
PY = sys.executable

# extract_v2.py: yalniz VIDEO satiri degistirilir, gerisi birebir
RUNNER = r'''
import sys, os
src = open(os.path.join(sys.argv[1], "extract_v2.py"), encoding="utf-8").read()
old = 'VIDEO = "barca_tactical.mp4"'
assert src.count(old) == 1, "VIDEO satiri bulunamadi"
src = src.replace(old, "VIDEO = " + repr(sys.argv[2]))
script = os.path.join(sys.argv[1], "extract_v2.py")
sys.argv = [script] + sys.argv[3:]
g = {"__name__": "__main__", "__file__": script}
exec(compile(src, script, "exec"), g)
'''


def run(cmd, logname):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.time() - t0
    open(os.path.join(OUT, logname), "w", encoding="utf-8").write(p.stdout + "\n--- STDERR ---\n" + p.stderr)
    if p.returncode != 0:
        print(p.stdout[-3000:], p.stderr[-3000:])
        raise SystemExit(f"HATA: {cmd[1] if len(cmd) > 1 else cmd}")
    return p.stdout, dt


ozet = {"video": a.video, "start_sec": a.start, "dur_sec": a.dur}
seg = ["--start-sec", str(a.start), "--duration-sec", str(a.dur)]

# 1) oyuncu + top tespiti
out1, dt1 = run([PY, "-c", RUNNER, HERE, a.video] + seg + ["--out-dir", OUT], "log_extract.txt")
speeds = [float(x) for x in re.findall(r"\| ([\d.]+) kare/sn", out1)]
meta = json.load(open(os.path.join(OUT, "meta.json")))
n_frames = meta["end_frame"] - meta["start_frame"]
ozet["extract_kare_sn_betik"] = speeds[-1] if speeds else None   # betigin kumulatif ortalamasi
# kararli hiz: ilk 250 kare (isinma) haric, son iki kumulatif olcumden
done_pts = [int(x) for x in re.findall(r"(\d+)/\d+ kare \|", out1)]
if len(speeds) >= 2:
    n1, n2, s1, s2 = done_pts[0], done_pts[-1], speeds[0], speeds[-1]
    ozet["extract_kare_sn_kararli(ilk250_haric)"] = round((n2 - n1) / (n2 / s2 - n1 / s1), 2)
ozet["extract_duvar_sn"] = round(dt1, 1)
ozet["extract_kare_sn_duvar_dahil_yukleme"] = round(n_frames / dt1, 2)

# 2) saha anahtar nokta + homografi
out2, dt2 = run([PY, "saha_kalibrasyon.py", "--out-dir", OUT], "log_saha.txt")
ozet["saha_duvar_sn"] = round(dt2, 1)
ozet["saha_kare_sn_duvar_dahil_yukleme"] = round(n_frames / dt2, 2)
m = re.search(r"Reddedilme nedenleri: (\{.*\})", out2)
ozet["saha_red_nedenleri"] = eval(m.group(1)) if m else None
m = re.search(r"Cizgi inceltmesi: .*", out2)
ozet["saha_cizgi_satiri"] = m.group(0) if m else None

# 3) takim kumeleme (events_v2, varsayilan K-means) - olay ciktilari bu olcumde kullanilmaz
out3, dt3 = run([PY, "events_v2.py", "--in-dir", OUT, "--out-dir", OUT], "log_events.txt")
for pat, key in [(r"Takim ayrimi: .*", "takim_satiri"), (r"Hakem duzeltmesi: .*", "hakem_satiri"),
                 (r"Takip kalitesi: .*", "takip_satiri")]:
    m = re.search(pat, out3)
    ozet[key] = m.group(0) if m else None
ozet["takim_renk_satirlari"] = re.findall(r"Takim [AB] renginde.*", out3)

# ---------------- olcumler ----------------
pl = pd.read_csv(os.path.join(OUT, "players.csv"))
bc = pd.read_csv(os.path.join(OUT, "ball_candidates.csv"))
frames = np.arange(meta["start_frame"], meta["end_frame"])


def per_frame(df):
    return df.groupby("frame").size().reindex(frames, fill_value=0)


def q(s):
    s = np.asarray(s, float)
    if len(s) == 0:
        return None
    return {"medyan": round(float(np.median(s)), 1), "p10": round(float(np.percentile(s, 10)), 1),
            "p90": round(float(np.percentile(s, 90)), 1), "ort": round(float(np.mean(s)), 2)}


ozet["kare"] = int(n_frames)
ozet["tespit_kare_basina"] = {
    "toplam(oyuncu+kaleci+hakem)": q(per_frame(pl)),
    "oyuncu(0)": q(per_frame(pl[pl.class_id == 0])),
    "kaleci(1)": q(per_frame(pl[pl.class_id == 1])),
    "hakem(2)": q(per_frame(pl[pl.class_id == 2])),
}
ozet["benzersiz_iz"] = int(pl.track_id.nunique())
oh = pl.y2 - pl.y1
ozet["oyuncu_kutu_yukseklik_px"] = q(oh)

nb = per_frame(bc)
ozet["top_aday_orani(>=1 aday)"] = round(float((nb > 0).mean()), 3)
ozet["top_aday_kare_basina"] = q(nb)
best = bc.loc[bc.groupby("frame")["conf"].idxmax()] if len(bc) else bc
bw, bh = best.x2 - best.x1, best.y2 - best.y1
ozet["top_kutu_px(en_guvenli_aday)"] = {"genislik": q(bw), "yukseklik": q(bh), "kenar_ort": q((bw + bh) / 2)}
ozet["top_conf(en_guvenli_aday)"] = q(best.conf)
ozet["top_conf>=0.5_orani"] = round(float(per_frame(bc[bc.conf >= 0.5]).gt(0).mean()), 3)

bt_path = os.path.join(OUT, "ball_track.csv")
if os.path.exists(bt_path):
    bt = pd.read_csv(bt_path)
    col = "bx" if "bx" in bt.columns else bt.columns[1]
    ozet["top_izi_orani(events_v2 secimi)"] = round(float(bt[col].notna().mean()), 3)
    if "detected" in bt.columns:
        ozet["top_izi_tespit_orani(detected, ara-doldurma haric)"] = round(
            float(bt["detected"].astype(str).str.lower().eq("true").mean()), 3)

hd = pd.read_csv(os.path.join(OUT, "homography.csv"))
err = hd.hata_m.dropna()
ozet["homografi"] = {
    "durum1_bu_karede": round(float((hd.durum == 1).mean()), 3),
    "durum2_onceki": round(float((hd.durum == 2).mean()), 3),
    "durum0_yok": round(float((hd.durum == 0).mean()), 3),
    "model_kabul_kare(hata<=2m)": int((err <= 2.0).sum()),
    "model_hata_hesaplanan_kare": int(len(err)),
    "hata_m_kabul_edilen": q(err[err <= 2.0]),
    "hata_m_tum_hesaplanan": q(err),
    "nokta_sayisi": q(hd.nokta_sayisi),
    "cizgi_kapsama_sonra": q(hd.kapsama_sonra.dropna()),
}

# ---------------- gorsel: kesitin orta karesi ----------------
teams = pd.read_csv(os.path.join(OUT, "teams.csv")).set_index("track_id")["team"].to_dict()
pf = pd.read_csv(os.path.join(OUT, "players_fixed.csv"))
fmid = int(frames[len(frames) // 2])
# topun gorundugu en yakin kareyi sec (gorsel icin)
if os.path.exists(bt_path):
    bt = pd.read_csv(bt_path)
    fcol = "frame" if "frame" in bt.columns else bt.columns[0]
    okf = bt[bt[col].notna()][fcol].to_numpy()
    if len(okf):
        fmid = int(okf[np.argmin(np.abs(okf - fmid))])
cap = cv2.VideoCapture(os.path.join(HERE, meta["video"]))
cap.set(cv2.CAP_PROP_POS_FRAMES, fmid)
ok, img = cap.read()
cap.release()
lab = pf.groupby("track_id")[["L", "A", "B"]].median()
team_bgr = {}
for t in (0, 1):
    ids = [k for k, v in teams.items() if v == t and k in lab.index]
    if ids:
        L, A, B = lab.loc[ids].median().to_numpy()
        c = cv2.cvtColor(np.uint8([[[L, A, B]]]), cv2.COLOR_LAB2BGR)[0, 0].tolist()
        team_bgr[t] = tuple(int(v) for v in c)
ozet["takim_ort_renk_bgr"] = {str(k): v for k, v in team_bgr.items()}
EDGE = {0: (255, 255, 0), 1: (255, 0, 255)}     # takim A: camgobegi cerceve, B: mor
for r in pf[pf.frame == fmid].itertuples():
    cls = int(r.class_id)
    if cls == 0 and r.track_id in teams:
        t = teams[r.track_id]
        col_e, txt = EDGE[t], "AB"[t]
    elif cls == 1:
        col_e, txt = (0, 165, 255), "GK"
    elif cls == 2:
        col_e, txt = (0, 0, 255), "REF"
    else:
        col_e, txt = (128, 128, 128), "?"
    cv2.rectangle(img, (int(r.x1), int(r.y1)), (int(r.x2), int(r.y2)), col_e, 2)
    cv2.putText(img, f"{txt}{int(r.track_id)}", (int(r.x1), int(r.y1) - 4), 0, 0.5, col_e, 2)
for _, r in bc[bc.frame == fmid].iterrows():
    cv2.rectangle(img, (int(r.x1) - 3, int(r.y1) - 3), (int(r.x2) + 3, int(r.y2) + 3), (0, 255, 0), 2)
    cv2.putText(img, f"top {r.conf:.2f}", (int(r.x2) + 5, int(r.y1)), 0, 0.5, (0, 255, 0), 2)
# lejant: takim ortalama forma rengi
y = 30
for t, c in team_bgr.items():
    cv2.rectangle(img, (10, y - 20), (40, y + 5), c, -1)
    cv2.rectangle(img, (10, y - 20), (40, y + 5), EDGE[t], 3)
    n = sum(1 for v in teams.values() if v == t)
    cv2.putText(img, f"Takim {'AB'[t]} ({n} iz) ort. forma rengi", (50, y), 0, 0.7, (255, 255, 255), 2)
    y += 35
cv2.putText(img, f"{a.tag} kare {fmid} ({fmid / meta['fps']:.1f} sn) | GK turuncu, REF kirmizi, top yesil",
            (10, y + 5), 0, 0.7, (255, 255, 255), 2)
os.makedirs(os.path.join(HERE, "olcum21a_gorseller"), exist_ok=True)
gp = os.path.join(HERE, "olcum21a_gorseller", f"{a.tag}.jpg")
cv2.imwrite(gp, img, [cv2.IMWRITE_JPEG_QUALITY, 88])
ozet["gorsel"] = os.path.relpath(gp, HERE)
ozet["gorsel_kare"] = fmid

json.dump(ozet, open(os.path.join(OUT, "ozet.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(json.dumps(ozet, indent=2, ensure_ascii=False))
