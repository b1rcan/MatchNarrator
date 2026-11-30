"""
test_kilidi.py - Nihai olay test araliklarinin kod duzeyinde kilidi (bkz. TEST_KILIDI.md).

Kilitli araliklarda HICBIR cikti uretilmez, kare okunmaz/kaydedilmez, olcum yapilmaz.
Video kimligi dosya adina VE dosya boyutuna gore belirlenir (yeniden adlandirma kilidi acmaz).

Kullanim:
    from test_kilidi import kilit_kontrol, kare_kilitli
    kilit_kontrol(video_yolu, bas_sn, bit_sn)      # aralik kilide degerse SystemExit
    kare_kilitli(video_yolu, kare_no, fps)          # True/False
"""
import os

# video kimligi -> kilitli araliklar [bas, bit) saniye (video zaman ekseni)
KILITLER = {
    "england_japan": {
        "adlar": {"england_japan_tactical_1080p.mp4",
                  "england vs japan tactical cam _ full match 0-1 upset (31_03_2026).mp4"},
        "boyut": 1847978840,
        "araliklar": [(3600.0, 3780.0), (4800.0, 4980.0)],
    },
}


def _kimlik(video):
    ad = os.path.basename(str(video)).lower()
    try:
        boyut = os.path.getsize(video)
    except OSError:
        boyut = None
    for k, v in KILITLER.items():
        if ad in v["adlar"] or (boyut is not None and boyut == v["boyut"]):
            return k
    return None


def kilitli_araliklar(video):
    k = _kimlik(video)
    return list(KILITLER[k]["araliklar"]) if k else []


def aralik_kilitli(video, bas_sn, bit_sn):
    """[bas_sn, bit_sn) herhangi bir kilitli aralikla kesisiyor mu? bit_sn None = video sonu."""
    bit = float("inf") if bit_sn is None else float(bit_sn)
    return any(bas_sn < b and a < bit for a, b in kilitli_araliklar(video))


def kilit_kontrol(video, bas_sn, bit_sn, kaynak=""):
    if aralik_kilitli(video, bas_sn, bit_sn):
        raise SystemExit(f"TEST KILIDI: {os.path.basename(str(video))} [{bas_sn}, {bit_sn}) sn kilitli araliga "
                         f"degiyor {kilitli_araliklar(video)} {kaynak}. Bkz. TEST_KILIDI.md")


def kare_kilitli(video, kare_no, fps):
    t = kare_no / float(fps)
    return any(a <= t < b for a, b in kilitli_araliklar(video))


if __name__ == "__main__":       # oz-test
    v = "videolar/england_japan_tactical_1080p.mp4"
    assert aralik_kilitli(v, 3700, 3710) and aralik_kilitli(v, 3500, 3601) and aralik_kilitli(v, 4000, None)
    assert not aralik_kilitli(v, 3780, 3800) and not aralik_kilitli(v, 0, 2788.08)
    assert kare_kilitli(v, 90000, 25) and not kare_kilitli(v, 94500, 25)
    assert not aralik_kilitli("barca_tactical.mp4", 3600, 3700)
    print("test_kilidi oz-test OK:", kilitli_araliklar(v))
