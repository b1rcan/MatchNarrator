"""
olay_etiket_test.py - Ingiltere-Japonya KILITLI nihai test araliklari icin INSAN olay etiketleme araci.

AMAC
  TEST_KILIDI.md'deki iki kilitli aralikta (T1 = 3600-3780 sn, T2 = 4800-4980 sn, video zaman ekseni,
  yari acik) gercek olaylari (pas / top kaybi) insan olarak etiketler. Cikti: gercek_olaylar_engjpn_test.csv
  (sutunlar: zaman,tip,aralik,sec). zaman = video saati m:ss.ss (mutlak; dakika 59'u gecebilir, orn. 60:01.04),
  sec = mutlak video saniyesi (3601.04), aralik = T1/T2. Etiketleme araci (etiketleme.py) ile ayni tanimlar.
  Ayrica OYUN DISI kesitleri (gol sevinci, sakatlik, uzun duraklama vb.) ayri dosyaya: oyun_disi_engjpn_test.csv
  (sutunlar: bas_zaman,bit_zaman,aralik,bas_sec,bit_sec; kesit [bas, bit] kapali). bit bos = kesit henuz kapatilmadi
  (nihai testten once acik kesit kalmamali; TEST_KILIDI_PUANLAMA.md).

TANIMLAR (etiketleme.py ile AYNEN)
  PAS        : alici oyuncunun topa ILK temas ettigi an
  TOP KAYBI  : rakip oyuncunun topa ILK temas ettigi an
  Zaman VIDEO saatinden alinir (skorborddaki mac saatinden degil).

TUSLAR
  bosluk : oynat / duraklat
  p      : PAS
  k      : TOP KAYBI
  z      : bu aralikta son etiketi geri al (yalniz PAS / TOP KAYBI)
  o      : OYUN DISI baslangic / bitis (ilk basis baslatir, ikinci basis o anda kapatir)
  x      : bu aralikta son oyun disi kesitini geri al (aciksa acik olani)
  a / d  : 2 sn geri / ileri (aralik disina tasmaz)
  s / f  : yavaslat / hizlandir (0.25x - 2x)
  n / b  : sonraki / onceki aralik (yalniz --aralik hepsi)
  q      : kaydet ve cik
  Her etiketten sonra CSV kaydedilir; yarida birakip tekrar acarsan kaldigin yerden devam eder.

KULLANIM
  python olay_etiket_test.py --insan-etiketi --aralik T2   (TEST_ONKAYIT_EK1.md: T1 kilitli, yalniz T2)
  python olay_etiket_test.py --ozet            (GUI/video acmadan aralik basina PAS / TOP KAYBI / oyun disi)

KILIT GEREKCESI
  TEST_KILIDI kural 1: kilitli araliklarda OTOMATIK islem (tespit, olcum, kare kaydi) yasaktir.
  Kural 2: nihai testten once etiketler dondurulmalidir; bunun icin etiketi bir INSAN girmelidir.
  Bu arac sistem ciktisi gostermez ve okumaz (model, tespit, events.csv, ball_track, olcum ciktisi, baska
  etiket dosyasi YOK); yalniz cv2 + pandas + test_kilidi kullanir. Ekranda yalniz video karesi, ust bilgi seridi
  ve tus satiri vardir. Diske kare/goruntu/kucuk resim/log YAZILMAZ; yalniz iki CSV (olaylar, oyun disi) ve
  olay CSV'siyle ayni adli .ilerleme.json (son konum) yazilir. Video yolu ve araliklar sabittir (araliklar test_kilidi'nden alinir ve dogrulanir);
  baska video/aralik parametresi kabul edilmez. --insan-etiketi bayragi olmadan calismaz.

  Etiketleme bitip CSV commit'lenmeden sistem bu araliklarda calistirilmaz.
"""
import argparse
import json
import math
import os

import pandas as pd

from test_kilidi import _kimlik, kilitli_araliklar

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.join(HERE, "videolar", "england_japan_tactical_1080p.mp4")   # sabit, parametre degil
OUT = os.path.join(HERE, "gercek_olaylar_engjpn_test.csv")                     # sabit, parametre degil
BEKLENEN = [(3600.0, 3780.0), (4800.0, 4980.0)]
SPEEDS = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
TIPLER = ("PAS", "TOP KAYBI")
SUTUNLAR = ["zaman", "tip", "aralik", "sec"]
OUT_OD = os.path.join(HERE, "oyun_disi_engjpn_test.csv")                       # sabit, parametre degil
SUTUNLAR_OD = ["bas_zaman", "bit_zaman", "aralik", "bas_sec", "bit_sec"]


def aralik_tablosu():
    """Kilitli araliklari test_kilidi'nden alir, beklenenle assert eder: {'T1': (bas, bit), 'T2': ...}."""
    a = kilitli_araliklar(VIDEO)
    if a != BEKLENEN:                            # assert degil: python -O ile de calissin
        raise SystemExit(f"HATA: kilitli araliklar beklenenden farkli: {a}")
    return {f"T{i + 1}": x for i, x in enumerate(a)}


def video_dogrula():
    from test_kilidi import KILITLER
    if _kimlik(VIDEO) != "england_japan":
        raise SystemExit(f"HATA: video Ingiltere-Japonya kilit kaydiyla taninmadi: {VIDEO}")
    if not os.path.exists(VIDEO) or os.path.getsize(VIDEO) != KILITLER["england_japan"]["boyut"]:
        raise SystemExit(f"HATA: video boyutu kilit kaydindaki boyutla ayni degil: {VIDEO}")


ON_KAYIT_KOD = ("analiz.py", "events_v2.py", "TOP_MODEL_SECIM_KURALI.md", "ANALIZ_HATTI.md",
                "TEST_KILIDI_PUANLAMA.md", "nihai_test.py", "puanla_test.py", "test_kilidi.py", "degerlendir.py",
                "TEST_ONKAYIT_EK1.md")


# ---- TEST_ONKAYIT_EK1.md: T2 etiketsiz donduruldu (F0); T1 kilitli, yalniz T2 etiketlenir, sonra yeniden dondurulur (F1)
EK1_BELGE = "TEST_ONKAYIT_EK1.md"
F0 = "daf8d7942e28ae2366cdf30e8a4128aad39d4929"          # ilk dondurma: T1 40 olay + 2 oyun disi kesit, T2 0
DONMUS_ADLAR = ("gercek_olaylar_engjpn_test.csv", "oyun_disi_engjpn_test.csv", "TEST_ETIKET_HASH.txt")
KORUNAN_KALIP = ("*.py", "*.json", "*.yaml", "*.yml", "TEST_KILIDI*.md", "TEST_ONKAYIT*.md",
                 "TOP_MODEL_SECIM_KURALI*.md", "ANALIZ_HATTI.md", "TAKIM_YONTEM_KILIDI.md")
SONUC_KLASORU = "kilitli_test/"


def _git(*a):
    import subprocess
    return subprocess.run(["git", "-c", "core.quotepath=false", "-C", HERE, *a], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def git_commitleri(ad):
    """Dosyaya dokunan butun commit'ler (butun dallar), yeniden eskiye."""
    return [c for c in _git("log", "--all", "--format=%H", "--", ad).stdout.split() if c]


def korunan(yol):
    import fnmatch
    if yol.startswith(SONUC_KLASORU):
        return False
    return any(fnmatch.fnmatchcase(yol.rsplit("/", 1)[-1], k) for k in KORUNAN_KALIP)


def ek1_commit():
    """P1 = TEST_ONKAYIT_EK1.md'yi ILK ekleyen commit (yoksa None)."""
    p = _git("log", "--diff-filter=A", "--format=%H", "--", EK1_BELGE).stdout.split()
    return p[-1] if p else None


def f0_etiketleri(tablo):
    """F0'daki (ilk dondurma) iki CSV'yi okur: (olaylar, kesitler)."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        yollar = []
        for ad in DONMUS_ADLAR[:2]:
            r = _git("show", f"{F0}:{ad}")
            if r.returncode != 0:
                raise SystemExit(f"HATA: F0 ({F0[:7]}) icinde {ad} okunamadi")
            y = os.path.join(d, ad)
            open(y, "w", encoding="utf-8", newline="").write(r.stdout)
            yollar.append(y)
        return yukle(yollar[0], tablo), yukle_od(yollar[1], tablo)


def t1_degismedi(labels, kesit, tablo):
    """T1 olaylari ve T1 oyun disi kesitleri F0'dakiyle birebir ayni mi."""
    l0, k0 = f0_etiketleri(tablo)
    return ([x for x in labels if x[2] == "T1"] == [x for x in l0 if x[2] == "T1"]
            and [x for x in kesit if x[2] == "T1"] == [x for x in k0 if x[2] == "T1"])


def on_kayit_dogrula(aralik):
    """TEST_ONKAYIT_EK1.md: etiketleme yalniz su durumda acilir:
      - P1 (EK1'i ilk ekleyen commit) var ve P1'den bu yana korunan dosya (kod/veri/on kayit belgesi) degismemis;
      - etiketler F0'da dondurulmus ve henuz yeniden dondurulmamis (TEST_ETIKET_HASH.txt yalniz F0'da);
      - yalniz --aralik T2 (T1 kilitli; T1 olaylari ve kesitleri F0'dakiyle ayni kalmali);
      - ON_KAYIT_KOD commit'li ve degistirilmemis."""
    p1 = ek1_commit()
    if p1 is None:
        raise SystemExit(f"HATA: {EK1_BELGE} commit'li degil (on kayit eki yok)")
    yasak = [x for x in _git("diff", "--name-only", p1, "HEAD").stdout.split() if korunan(x)]
    if yasak:
        raise SystemExit(f"HATA: on kayit ekinden ({p1[:7]}) sonra degisen kod/veri/belge: {yasak}")
    if aralik != "T2":
        raise SystemExit("HATA: TEST_ONKAYIT_EK1.md: T1 kilitli (F0'da donmus); yalniz --aralik T2 etiketlenebilir")
    for ad in DONMUS_ADLAR:
        if git_commitleri(ad) != [F0]:
            raise SystemExit(f"HATA: {ad} git gecmisinde yalniz F0'da ({F0[:7]}) olmali; etiketler yeniden "
                             f"dondurulmus ya da elle commit'lenmis olabilir. Etiketleme araci acilmaz.")
    for ad in ON_KAYIT_KOD:
        izli = _git("ls-files", "--error-unmatch", ad).returncode == 0
        kirli = _git("status", "--porcelain", "--", ad).stdout.strip()
        if not izli or kirli:
            raise SystemExit(f"HATA: {ad} commit'li degil ya da degistirilmis. Etiketlemeden once analiz hatti "
                             f"commit'lenmeli (TEST_KILIDI_ETIKET.md).")


def fmt(sec):
    """Mutlak video saati -> 'm:ss.ss' (dakika > 59 olabilir). Santisaniyeye yuvarlar, '60:60.00' uretmez."""
    cs = int(round(float(sec) * 100))
    return f"{cs // 6000}:{(cs % 6000) / 100:05.2f}"


def to_sec(v):
    m, s = str(v).split(":")
    return int(m) * 60 + float(s)


def aralik_bul(sec, tablo):
    for ad, (a, b) in tablo.items():
        if a <= sec < b:
            return ad
    return None


def kaydet(labels, yol):
    """labels: [(sec, tip, aralik)]. Sirali yazar (atomik)."""
    satir = sorted(labels, key=lambda x: (x[0], x[1]))
    df = pd.DataFrame(
        {"zaman": [fmt(s) for s, _, _ in satir], "tip": [t for _, t, _ in satir],
         "aralik": [a for _, _, a in satir], "sec": [f"{s:.2f}" for s, _, _ in satir]},
        columns=SUTUNLAR)
    tmp = yol + ".tmp"
    df.to_csv(tmp, index=False)
    os.replace(tmp, yol)


def yukle(yol, tablo):
    """Varsa kendi onceki ciktisini okur ve dogrular; yoksa []."""
    if not os.path.exists(yol):
        return []
    df = pd.read_csv(yol, dtype=str)
    if list(df.columns) != SUTUNLAR:
        raise SystemExit(f"HATA: {yol} sutunlari {SUTUNLAR} olmali, bulunan {list(df.columns)}")
    out = []
    for z, t, a, s in zip(df["zaman"], df["tip"], df["aralik"], df["sec"]):
        sec = round(float(s), 2)
        if t not in TIPLER:
            raise SystemExit(f"HATA: bilinmeyen tip '{t}' ({yol})")
        if aralik_bul(sec, tablo) != a:
            raise SystemExit(f"HATA: {z} etiketi {a} araligina uymuyor ({yol})")
        if abs(to_sec(z) - sec) > 0.011:
            raise SystemExit(f"HATA: zaman/sec tutarsiz: {z} / {s} ({yol})")
        out.append((sec, t, a))
    return sorted(out, key=lambda x: (x[0], x[1]))


def kaydet_od(kesit, yol):
    """kesit: [(bas, bit|None, aralik)]. Sirali yazar (atomik). bit None -> bos (acik kesit)."""
    satir = sorted(kesit, key=lambda x: (x[0], x[2]))
    df = pd.DataFrame(
        {"bas_zaman": [fmt(b) for b, _, _ in satir], "bit_zaman": ["" if e is None else fmt(e) for _, e, _ in satir],
         "aralik": [a for _, _, a in satir], "bas_sec": [f"{b:.2f}" for b, _, _ in satir],
         "bit_sec": ["" if e is None else f"{e:.2f}" for _, e, _ in satir]},
        columns=SUTUNLAR_OD)
    tmp = yol + ".tmp"
    df.to_csv(tmp, index=False)
    os.replace(tmp, yol)


def yukle_od(yol, tablo):
    """Oyun disi CSV'sini okur ve dogrular; yoksa []. Aralik basina en fazla bir acik kesit, o da en sonda."""
    if not os.path.exists(yol):
        return []
    df = pd.read_csv(yol, dtype=str, keep_default_na=False)
    if list(df.columns) != SUTUNLAR_OD:
        raise SystemExit(f"HATA: {yol} sutunlari {SUTUNLAR_OD} olmali, bulunan {list(df.columns)}")
    out = []
    for bz, ez, a, bs, es in zip(df["bas_zaman"], df["bit_zaman"], df["aralik"], df["bas_sec"], df["bit_sec"]):
        b = round(float(bs), 2)
        if aralik_bul(b, tablo) != a or abs(to_sec(bz) - b) > 0.011:
            raise SystemExit(f"HATA: oyun disi baslangici {bz} / {bs} gecersiz ({yol})")
        if (ez == "") != (es == ""):
            raise SystemExit(f"HATA: oyun disi bitisi yarim: {bz} ({yol})")
        e = None
        if es != "":
            e = round(float(es), 2)
            lo, hi = tablo[a]
            if not (b < e <= hi) or abs(to_sec(ez) - e) > 0.011:
                raise SystemExit(f"HATA: oyun disi bitisi {ez} / {es} gecersiz ({yol})")
        out.append((b, e, a))
    out = sorted(out, key=lambda x: (x[0], x[2]))
    for ad in tablo:
        ic = [x for x in out if x[2] == ad]
        for x, y in zip(ic, ic[1:]):
            if x[1] is None or y[0] <= x[1]:
                raise SystemExit(f"HATA: {ad} araliginda cakisan oyun disi kesitleri: {fmt(x[0])} / {fmt(y[0])} ({yol})")
        aciklar = [x for x in ic if x[1] is None]
        if len(aciklar) > 1 or (aciklar and ic[-1][1] is not None):
            raise SystemExit(f"HATA: {ad} araliginda birden fazla ya da sonda olmayan acik oyun disi kesiti ({yol})")
    return out


def od_acik(kesit, aralik):
    """Aralikta acik (bitisi girilmemis) kesit varsa onu, yoksa None."""
    return next((x for x in kesit if x[2] == aralik and x[1] is None), None)


def od_bas(kesit, t, aralik):
    """Yeni kesit baslat. Acik kesit varsa ya da t kapali bir kesitin icindeyse None (reddedildi)."""
    t = round(t, 2)
    if od_acik(kesit, aralik) or any(x[2] == aralik and x[0] <= t <= x[1] for x in kesit):
        return None
    kesit.append((t, None, aralik))
    return kesit[-1]


def od_bit(kesit, t, aralik):
    """Acik kesiti t'de kapat. t <= baslangic ise ya da [bas, t] kayitli bir kesitle cakisiyorsa None (reddedildi)."""
    acik = od_acik(kesit, aralik)
    t = round(t, 2)
    if acik is None or t <= acik[0]:
        return None
    if any(x[2] == aralik and x[1] is not None and x[0] <= t and acik[0] <= x[1] for x in kesit):
        return None
    kesit[kesit.index(acik)] = (acik[0], t, aralik)
    return (acik[0], t, aralik)


def od_geri_al(kesit, aralik):
    """Aralikta acik kesit varsa onu, yoksa baslangici en buyuk kesiti siler; silineni dondurur."""
    ic = [x for x in kesit if x[2] == aralik]
    if not ic:
        return None
    son = od_acik(kesit, aralik) or max(ic, key=lambda x: x[0])
    kesit.remove(son)
    return son


def sayilar(labels, aralik=None):
    sel = [x for x in labels if aralik is None or x[2] == aralik]
    return sum(1 for x in sel if x[1] == "PAS"), sum(1 for x in sel if x[1] == "TOP KAYBI")


def etiket_ekle(labels, t, tip, aralik):
    labels.append((round(t, 2), tip, aralik))
    return labels[-1]


def geri_al(labels, aralik):
    """Verilen aralikta zamani en buyuk etiketi siler; silineni dondurur (yoksa None)."""
    ic = [x for x in labels if x[2] == aralik]
    if not ic:
        return None
    son = max(ic, key=lambda x: (x[0], x[1]))
    labels.remove(son)
    return son


def ilerleme_yukle(yol):
    p = yol + ".ilerleme.json"
    if os.path.exists(p):
        try:
            d = json.load(open(p, encoding="utf-8"))
            return {k: float(v) for k, v in d.items()}
        except (ValueError, OSError):
            return {}
    return {}


def ilerleme_yaz(yol, d):
    with open(yol + ".ilerleme.json", "w", encoding="utf-8") as f:
        json.dump(d, f)


def baslangic_sn(ad, tablo, labels, ilerleme):
    """Aralik icin acilis konumu (sn): kayitli konum ya da son etiket, 2 sn geriden; aralik icine kisitli."""
    a, b = tablo[ad]
    adaylar = [s for s, _, ar in labels if ar == ad]
    if ad in ilerleme:
        adaylar.append(ilerleme[ad])
    if not adaylar:
        return a
    return min(max(a, max(adaylar) - 2), b - 0.1)


def ozet_yaz(yol, tablo, yol_od=OUT_OD):
    labels = yukle(yol, tablo)
    kesit = yukle_od(yol_od, tablo)
    print(f"Dosya: {yol}" + ("" if os.path.exists(yol) else "  (YOK - henuz etiket yok)"))
    print(f"Dosya: {yol_od}" + ("" if os.path.exists(yol_od) else "  (YOK - oyun disi kesit yok)"))
    for ad, (a, b) in tablo.items():
        p, k = sayilar(labels, ad)
        ic = [x for x in kesit if x[2] == ad]
        sure = sum(e - s for s, e, _ in ic if e is not None)
        acik = " | ACIK KESIT VAR (bitis girilmedi)" if od_acik(kesit, ad) else ""
        print(f"  {ad} [{fmt(a)} - {fmt(b)})  PAS {p}  TOP KAYBI {k}  | oyun disi {len(ic)} kesit, {sure:.1f} sn{acik}")
    p, k = sayilar(labels)
    print(f"  TOPLAM  PAS {p}  TOP KAYBI {k}  | oyun disi {len(kesit)} kesit")


def gui(tablo, adlar, labels, yol, kesit, yol_od):
    """Etiketleme dongusu. Yalniz adlar'daki araliklarin karelerini okur/gosterir (aralik disina tasmaz)."""
    import cv2                                   # yalniz GUI icin; --ozet cv2'ye ihtiyac duymaz
    cap = cv2.VideoCapture(VIDEO)
    if not cap.isOpened():
        raise SystemExit(f"HATA: video acilamadi: {VIDEO}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps <= 0:
        raise SystemExit("HATA: video fps okunamadi")
    ilerleme = ilerleme_yukle(yol)

    def sinirlar(ad):
        a, b = tablo[ad]
        return math.ceil(a * fps - 1e-9), math.ceil(b * fps - 1e-9)   # [bas, bit) kare

    idx = 0
    state = {}

    def aralik_ac(i):
        ad = adlar[i]
        bas, bit = sinirlar(ad)
        f0 = int(baslangic_sn(ad, tablo, labels, ilerleme) * fps)
        f0 = min(max(bas, f0), bit - 2)
        cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
        state.update(ad=ad, bas=bas, bit=bit, f=f0 - 1, frame=None)      # f = son gosterilen kare; ilk okuma f0

    aralik_ac(idx)
    speed_i, playing, flash, flash_left = 1, True, "", 0
    print("Tuslar: bosluk oynat/duraklat | p PAS | k TOP KAYBI | z geri al | o oyun disi bas/bit | x oyun disi geri al | "
          "a/d -/+2sn | s/f hiz | n/b aralik | q cik")
    print("PAS = alici ilk temas; TOP KAYBI = rakip ilk temas. Zaman video saatinden alinir.")
    while True:
        ad, bas, bit = state["ad"], state["bas"], state["bit"]
        f, frame = state["f"], state["frame"]
        if playing or frame is None:
            if f + 1 < bit and bas <= f + 1:     # okunacak kare (f + 1) her zaman aralik icinde
                ok, fr = cap.read()
                if ok:
                    frame, f = fr, f + 1
                else:
                    playing = False
            else:
                playing = False
                flash, flash_left = "ARALIK SONU" + ("  (n: sonraki aralik)" if idx < len(adlar) - 1 else ""), 60
            if frame is None:
                break
            state.update(f=f, frame=frame)
        t = f / fps
        view = frame.copy()
        sc = min(1600 / view.shape[1], 860 / view.shape[0], 1.0)
        if sc < 1.0:
            view = cv2.resize(view, None, fx=sc, fy=sc)
        h, w = view.shape[:2]
        cv2.rectangle(view, (0, 0), (w, 50), (0, 0, 0), -1)
        durum = "OYNATILIYOR" if playing else "DURAKLATILDI"
        n_pas, n_kay = sayilar(labels, ad)
        acik = od_acik(kesit, ad)
        od_yazi = f" | OYUN DISI ACIK ({fmt(acik[0])})" if acik else ""
        cv2.putText(view, f"Video saati {fmt(t)} | {ad} | {durum} {SPEEDS[speed_i]}x | PAS {n_pas}  TOP KAYBI {n_kay}{od_yazi}",
                    (12, 33), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255) if acik else (255, 255, 255), 2)
        cv2.putText(view, "bosluk:oynat p:PAS k:TOP KAYBI z:geri al o:oyun disi bas/bit x:od geri al a/d:-/+2sn s/f:hiz n/b q",
                    (12, h - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        if flash_left > 0:
            cv2.putText(view, flash, (12, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 3)
            flash_left -= 1
        cv2.imshow("Olay etiketleme (insan)", view)

        delay = max(1, int(1000 / (fps * SPEEDS[speed_i]))) if playing else 30
        key = cv2.waitKey(delay) & 0xFF
        if key == ord("q"):
            break
        elif key == ord(" "):
            playing = not playing
        elif key in (ord("p"), ord("k")):
            tip = "PAS" if key == ord("p") else "TOP KAYBI"
            etiket_ekle(labels, t, tip, ad)
            kaydet(labels, yol)
            ilerleme[ad] = t
            ilerleme_yaz(yol, ilerleme)
            flash, flash_left = f"+ {tip}  {fmt(t)}", 25
            print(f"  {ad} {fmt(t)}  {tip}")
        elif key == ord("z"):
            son = geri_al(labels, ad)
            if son:
                kaydet(labels, yol)
                flash, flash_left = f"geri alindi: {son[1]} {fmt(son[0])}", 25
                print(f"  geri alindi: {ad} {fmt(son[0])} {son[1]}")
        elif key == ord("o"):
            if od_acik(kesit, ad):
                k_ = od_bit(kesit, t, ad)
                msg = f"oyun disi BITTI {fmt(k_[0])} - {fmt(k_[1])}" if k_ else "RED: bitis baslangictan sonra olmali, baska kesitle cakismamali"
            else:
                k_ = od_bas(kesit, t, ad)
                msg = f"oyun disi BASLADI {fmt(t)}" if k_ else "RED: bu an kayitli bir oyun disi kesitinin icinde"
            if k_:
                kaydet_od(kesit, yol_od)
                ilerleme[ad] = t
                ilerleme_yaz(yol, ilerleme)
            flash, flash_left = msg, 25
            print(f"  {ad} {fmt(t)}  {msg}")
        elif key == ord("x"):
            son = od_geri_al(kesit, ad)
            if son:
                kaydet_od(kesit, yol_od)
                bit_ = "acik" if son[1] is None else fmt(son[1])
                flash, flash_left = f"oyun disi geri alindi: {fmt(son[0])} - {bit_}", 25
                print(f"  oyun disi geri alindi: {ad} {fmt(son[0])} - {bit_}")
        elif key in (ord("a"), ord("d")):
            nf = f + (-2 if key == ord("a") else 2) * int(round(fps))
            nf = min(max(bas, nf), bit - 2)
            cap.set(cv2.CAP_PROP_POS_FRAMES, nf)
            ok, fr = cap.read()
            if ok:
                state.update(f=nf, frame=fr)
        elif key == ord("s"):
            speed_i = max(0, speed_i - 1)
        elif key == ord("f"):
            speed_i = min(len(SPEEDS) - 1, speed_i + 1)
        elif key in (ord("n"), ord("b")):
            yeni = idx + (1 if key == ord("n") else -1)
            if 0 <= yeni < len(adlar):
                ilerleme[ad] = t
                ilerleme_yaz(yol, ilerleme)
                idx = yeni
                aralik_ac(idx)
                playing = False
                flash, flash_left = f"aralik {adlar[idx]}", 25
    ilerleme[state["ad"]] = state["f"] / fps
    ilerleme_yaz(yol, ilerleme)
    cap.release()
    cv2.destroyAllWindows()


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Ingiltere-Japonya kilitli test araliklari icin INSAN olay etiketleme araci (bkz. TEST_KILIDI_ETIKET.md)")
    ap.add_argument("--insan-etiketi", action="store_true",
                    help="etiketlemeyi insanin yaptigini onaylar; GUI icin zorunlu")
    ap.add_argument("--aralik", choices=["T1", "T2", "hepsi"], default="hepsi", help="varsayilan hepsi")
    ap.add_argument("--ozet", action="store_true", help="GUI/video acmadan aralik basina sayilari yazar")
    a = ap.parse_args(argv)
    tablo = aralik_tablosu()
    if a.ozet:
        ozet_yaz(OUT, tablo)
        return
    if not a.insan_etiketi:
        raise SystemExit("HATA: --insan-etiketi verilmeden calismaz. Bu arac kilitli (TEST_KILIDI.md) araliklarin "
                         "karelerini yalniz BIR INSANIN gormesi ve etiketlemesi icindir; otomatik islem yasaktir. "
                         "Bkz. TEST_KILIDI_ETIKET.md")
    video_dogrula()
    on_kayit_dogrula(a.aralik)
    adlar = [a.aralik]                                   # EK1: yalniz T2; T1 kareleri okunmaz, T1 etiketleri degismez
    labels = yukle(OUT, tablo)
    kesit = yukle_od(OUT_OD, tablo)
    if not t1_degismedi(labels, kesit, tablo):
        raise SystemExit("HATA: T1 etiketleri/kesitleri F0'dakinden farkli; etiketleme acilmaz (TEST_ONKAYIT_EK1.md)")
    if labels or kesit:
        print(f"{len(labels)} mevcut etiket, {len(kesit)} oyun disi kesit yuklendi (T1 kilitli, yalniz T2 acik)")
    gui(tablo, adlar, labels, OUT, kesit, OUT_OD)
    if not t1_degismedi(labels, kesit, tablo):           # gui yalniz T2'ye yazar; yine de kaydetmeden once denetle
        raise SystemExit("HATA: T1 etiketleri degismis gorunuyor; kaydedilmedi (TEST_ONKAYIT_EK1.md)")
    kaydet(labels, OUT)
    kaydet_od(kesit, OUT_OD)
    print(f"Kaydedildi: {OUT} ({len(labels)} etiket), {OUT_OD} ({len(kesit)} oyun disi kesit)")
    if any(e is None for _, e, _ in kesit):
        print("UYARI: kapatilmamis oyun disi kesiti var (o ile kapat ya da x ile sil); nihai testten once acik kesit kalmamali")
    ozet_yaz(OUT, tablo)


if __name__ == "__main__":
    main()
