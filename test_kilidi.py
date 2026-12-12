"""
test_kilidi.py - Nihai olay test araliklarinin kod duzeyinde kilidi (bkz. TEST_KILIDI.md).

Kilitli araliklarda HICBIR cikti uretilmez, kare okunmaz/kaydedilmez, olcum yapilmaz.
Video kimligi dosya adina VE dosya boyutuna gore belirlenir (yeniden adlandirma kilidi acmaz).

Kullanim:
    from test_kilidi import kilit_kontrol, kare_kilitli
    kilit_kontrol(video_yolu, bas_sn, bit_sn)      # aralik kilide degerse SystemExit
    kare_kilitli(video_yolu, kare_no, fps)          # True/False

NIHAI TEST IZNI (TEST_KILIDI_PUANLAMA.md): kilit YALNIZ nihai_test.py'nin, kosullari denetledikten sonra yazdigi
izin dosyasiyla ve yalniz o dosyadaki TEK kilitli aralik icin acilir. Gerekenler: ortamda NIHAI_TEST_IZIN (izin
dosyasi yolu, kilitli_test/<sistem>_<aralik>/izin.json) ve NIHAI_TEST_NONCE; dosyada durum "calisiyor", ayni nonce,
ayni video kimligi ve boyutu, aralik kilitli araliklardan biri. nihai_test.py kosu bitince (ya da yarida kalinca)
durumu degistirir; izin bir daha kullanilamaz. Bu bir yordam kilididir (kaza onler), kotu niyete karsi degildir.
"""
import json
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


IZIN_ORTAM, NONCE_ORTAM = "NIHAI_TEST_IZIN", "NIHAI_TEST_NONCE"
IZIN_KLASOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kilitli_test")


def izinli_aralik(video):
    """Gecerli nihai test izni varsa izin verilen (bas, bit) kilitli araligi, yoksa None."""
    yol, nonce = os.environ.get(IZIN_ORTAM), os.environ.get(NONCE_ORTAM)
    if not yol or not nonce:
        return None
    yol = os.path.normcase(os.path.abspath(yol))
    kok = os.path.normcase(IZIN_KLASOR)
    if os.path.basename(yol) != "izin.json" or os.path.dirname(os.path.dirname(yol)) != kok:
        return None
    try:
        d = json.load(open(yol, encoding="utf-8"))
        boyut = os.path.getsize(video)
    except (OSError, ValueError):
        return None
    k = _kimlik(video)
    aralik = tuple(float(x) for x in d.get("aralik", ()))
    if (d.get("durum") != "calisiyor" or d.get("nonce") != nonce or k is None or d.get("kimlik") != k
            or d.get("video_boyut") != boyut or aralik not in KILITLER[k]["araliklar"]):
        return None
    return aralik


def aralik_kilitli(video, bas_sn, bit_sn):
    """[bas_sn, bit_sn) herhangi bir kilitli aralikla kesisiyor mu? bit_sn None = video sonu."""
    bit = float("inf") if bit_sn is None else float(bit_sn)
    return any(bas_sn < b and a < bit for a, b in kilitli_araliklar(video))


def kilit_kontrol(video, bas_sn, bit_sn, kaynak=""):
    if aralik_kilitli(video, bas_sn, bit_sn):
        iz = izinli_aralik(video)
        if iz is not None and bit_sn is not None and iz[0] <= bas_sn and bit_sn <= iz[1]:
            print(f"TEST KILIDI: NIHAI TEST IZNIYLE ACIK [{iz[0]}, {iz[1]}) {kaynak}", flush=True)
            return
        raise SystemExit(f"TEST KILIDI: {os.path.basename(str(video))} [{bas_sn}, {bit_sn}) sn kilitli araliga "
                         f"degiyor {kilitli_araliklar(video)} {kaynak}. Bkz. TEST_KILIDI.md")


def kare_kilitli(video, kare_no, fps):
    t = kare_no / float(fps)
    if not any(a <= t < b for a, b in kilitli_araliklar(video)):
        return False
    iz = izinli_aralik(video)
    return not (iz is not None and iz[0] <= t < iz[1])


def _izin_oz_test():
    """Izin mantigi: gecici klasorde sahte video (ayni ad) ve sahte izin; gercek video ve repo dosyalari kullanilmaz."""
    import tempfile
    global IZIN_KLASOR
    eski_klasor, eski_ortam = IZIN_KLASOR, {k: os.environ.get(k) for k in (IZIN_ORTAM, NONCE_ORTAM)}
    with tempfile.TemporaryDirectory() as tmp:
        try:
            IZIN_KLASOR = os.path.join(tmp, "kilitli_test")
            vid = os.path.join(tmp, "england_japan_tactical_1080p.mp4")
            open(vid, "wb").write(b"x" * 10)
            os.makedirs(os.path.join(IZIN_KLASOR, "v3_T1"))
            izin = os.path.join(IZIN_KLASOR, "v3_T1", "izin.json")
            yaz = lambda **k: json.dump(dict(dict(durum="calisiyor", nonce="n1", kimlik="england_japan",  # noqa: E731
                                                  aralik=[3600.0, 3780.0], video_boyut=10), **k), open(izin, "w"))
            for k in (IZIN_ORTAM, NONCE_ORTAM):
                os.environ.pop(k, None)
            yaz()
            assert izinli_aralik(vid) is None and kare_kilitli(vid, 90000, 25)          # ortam yok
            os.environ[IZIN_ORTAM], os.environ[NONCE_ORTAM] = izin, "n1"
            assert izinli_aralik(vid) == (3600.0, 3780.0)
            assert not kare_kilitli(vid, 90000, 25) and not kare_kilitli(vid, 94499, 25)
            assert kare_kilitli(vid, 120000, 25)                                         # T2 kapali
            kilit_kontrol(vid, 3600.0, 3780.0)
            for bas, bit in ((3599.96, 3780.0), (3600.0, 3780.04), (4800.0, 4980.0), (3600.0, 4980.0), (3600.0, None)):
                try:
                    kilit_kontrol(vid, bas, bit)
                    raise AssertionError(f"acilmamali: {bas}-{bit}")
                except SystemExit:
                    pass
            for bozuk in (dict(durum="kapali"), dict(nonce="n2"), dict(video_boyut=11), dict(aralik=[3600.0, 3700.0]),
                          dict(kimlik="baska")):
                yaz(**bozuk)
                assert izinli_aralik(vid) is None and kare_kilitli(vid, 90000, 25), bozuk
            yaz()
            os.environ[IZIN_ORTAM] = os.path.join(tmp, "izin.json")                      # klasor disi yol
            open(os.environ[IZIN_ORTAM], "w").write(open(izin).read())
            assert izinli_aralik(vid) is None
        finally:
            IZIN_KLASOR = eski_klasor
            for k, v in eski_ortam.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


if __name__ == "__main__":       # oz-test
    v = "videolar/england_japan_tactical_1080p.mp4"
    assert aralik_kilitli(v, 3700, 3710) and aralik_kilitli(v, 3500, 3601) and aralik_kilitli(v, 4000, None)
    assert not aralik_kilitli(v, 3780, 3800) and not aralik_kilitli(v, 0, 2788.08)
    assert kare_kilitli(v, 90000, 25) and not kare_kilitli(v, 94500, 25)
    assert not aralik_kilitli("barca_tactical.mp4", 3600, 3700)
    _izin_oz_test()
    print("test_kilidi oz-test OK:", kilitli_araliklar(v))
