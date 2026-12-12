"""
olcum24/cizim.py - Videodan kare okuma (cv2, dogrudan; kullanici bu analiz icin izin verdi) ve uzerine cizim.
Yalniz okuma: video ve kilitli_test CSV'leri. Cizim: oyuncu kutulari (takim rengi), top izi konumu,
en yakin uygun oyuncu ve normalize mesafesi (nd), etiket ve sistem olayi metni.
"""
import cv2
import numpy as np

from ortak import VIDEO

RENK = {0: (255, 255, 255), 1: (200, 80, 0), "gk": (0, 255, 255), "hakem": (255, 0, 255), "?": (128, 128, 128)}
# BGR: A (Ingiltere, beyaz) beyaz; B (Japonya, lacivert) mavi; kaleci sari; M3 hakem mor


class Video:
    def __init__(self):
        self.cap = cv2.VideoCapture(VIDEO)

    def kare(self, f):
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, int(f))
        ok, img = self.cap.read()
        if not ok:
            raise RuntimeError(f"kare okunamadi: {f}")
        return img


def ciz(img, r, f, nd=None, yazilar=(), vurgu=(), fs=0.65):
    """r: ortak.kosu('v3',..) + ozellik.hazirla ciktilari. f: kare. nd: o karenin nd tablosu (opsiyonel)."""
    out = img.copy()
    pl = r["pl"][r["pl"].frame == f]
    for p in pl.itertuples():
        tid = int(p.track_id)
        if p.class_id == 2:
            c, ad = RENK["hakem"], "H"
        else:
            t = r["team"].get(tid)
            c = RENK["?"] if t is None else (RENK["gk"] if p.class_id == 1 else RENK[int(t)])
            ad = "?" if t is None else "AB"[int(t)] + ("k" if p.class_id == 1 else "")
        kal = 3 if tid in vurgu else 1
        cv2.rectangle(out, (int(p.x1), int(p.y1)), (int(p.x2), int(p.y2)), c, kal)
        cv2.putText(out, f"{tid}{ad}", (int(p.x1), int(p.y1) - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.4, c, 1, cv2.LINE_AA)
    # top adaylari (ince gri daire), top izi (kirmizi/turuncu)
    c = r["cand"][r["cand"].frame == f]
    for x in c.itertuples():
        cv2.circle(out, (int((x.x1 + x.x2) / 2), int((x.y1 + x.y2) / 2)), 9, (160, 160, 160), 1)
    bt = r["bt"]
    if f in bt.index and not np.isnan(bt.at[f, "bx"]):
        bx, by = int(bt.at[f, "bx"]), int(bt.at[f, "by"])
        det = bool(bt.at[f, "detected"])
        col = (0, 0, 255) if det else (0, 165, 255)
        cv2.circle(out, (bx, by), 14, col, 2)
        cv2.line(out, (bx - 22, by), (bx + 22, by), col, 1)
        cv2.line(out, (bx, by - 22), (bx, by + 22), col, 1)
        ey = r["ey_uygun"]
        if f in ey.index:
            e = ey.loc[f]
            fx, fy = int(e.fx), int(e.fy)
            cv2.line(out, (bx, by), (fx, fy), (0, 255, 0), 1)
            cv2.putText(out, f"nd={e.nd:.2f}", ((bx + fx) // 2 + 5, (by + fy) // 2), cv2.FONT_HERSHEY_SIMPLEX,
                        0.55, (0, 255, 0), 2, cv2.LINE_AA)
    # ust bant
    lh = int(37 * fs)
    cv2.rectangle(out, (0, 0), (out.shape[1], int(lh * 0.4) + lh * len(yazilar)), (0, 0, 0), -1)
    for k, s in enumerate(yazilar):
        cv2.putText(out, s, (10, lh * (k + 1) - 4), cv2.FONT_HERSHEY_SIMPLEX, fs, (255, 255, 255), 1 if fs < 0.8 else 2,
                    cv2.LINE_AA)
    return out


def kirp(img, cx, cy, w=640, h=400):
    H, W = img.shape[:2]
    x0 = int(np.clip(cx - w / 2, 0, W - w))
    y0 = int(np.clip(cy - h / 2, 0, H - h))
    return img[y0:y0 + h, x0:x0 + w]
