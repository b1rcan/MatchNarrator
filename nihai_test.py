"""
nihai_test.py - Ingiltere-Japonya KILITLI olay testi: etiket dondurma + iki sistemin TEK SEFER calistirilmasi.
On kayit: TEST_KILIDI_PUANLAMA.md (bu betik, puanla_test.py ve kural o belgeyle birlikte commit'lenir).

    python nihai_test.py --dondur      # insan etiketlerini dogrula, TEST_ETIKET_HASH.txt yaz (sonra commit)
    python nihai_test.py --denetle     # kilit acma kosullarini yalniz denetle (hicbir sey calistirmaz)
    python nihai_test.py --calistir [--sistem v21|v3|hepsi] [--aralik T1|T2|hepsi]
    python nihai_test.py --durum       # kosu durumlari

Sistemler (ikisi de parametre degistirmeden):
  v21 : eski hat - extract_v2.py (best.pt oyuncu + top; VIDEO satiri bellekte bu videoyla degistirilir, OLCUM_21a
        yontemi) -> saha_kalibrasyon.py -> events_v2.py (varsayilanlar: Lab K-means takim, yerlesik top izi).
  v3  : analiz.py (M3 takim/rol + --m3-roller, cozunurluk kurali -> B2, Aday A).
Cikti: kilitli_test/<sistem>_<aralik>/ (olaylar.csv, durum.json, log.txt, ara dosyalar). Puanlama: puanla_test.py.

P1 (on kayit commit'i) = TEST_ONKAYIT_EK1.md'yi ILK ekleyen commit (sabit; belge sonradan degisirse K1 yakalar).
TEST_ONKAYIT_EK1.md: ilk dondurma F0 (daf8d79) T2'yi etiketsiz dondurdu; T1 F0'da kilitli kalir, T2 etiketlenip
etiketler F1'de yeniden dondurulur; iki aralik icin kosular bastan, tek sefer. Puanlama kurali degismedi.
Kilit acma kosullari (hepsi; biri tutmazsa hicbir kare okunmaz; HER kosudan once yeniden denetlenir):
  K1 P'den HEAD'e kod/veri/on kayit belgesi degismemis (*.py, *.json, *.yaml, *.yml, TEST_KILIDI*.md,
     TOP_MODEL_SECIM_KURALI*.md, ANALIZ_HATTI.md, TAKIM_YONTEM_KILIDI.md; kilitli_test/ haric). Izli dosyalarda
     calisma agaci temiz (kilitli_test/ haric). Kok dizinde izlenmeyen botsort.yaml yok.
  K2 gercek_olaylar_engjpn_test.csv, oyun_disi_engjpn_test.csv ve TEST_ETIKET_HASH.txt: izli ve degismemis; her
     birinin git gecmisi (butun dallar) tam olarak [F1, F0]: F0 ilk dondurma (sabit), F1 --dondur'un ek commit'i ve
     P1'in torunu. T1 olaylari ve T1 oyun disi kesitleri F0'dakiyle ayni. Etiketler gecerli, acik kesit yok, HER
     aralikta en az 1 olay. kilitli_test/ altinda P1'den baska bir on kayitla yapilmis kosu yok.
  K3 Hash dosyasi iki CSV'nin SHA-256'sini (LF normalize) tutuyor; onceki kosularin durum.json'larindaki etiket
     SHA'lariyla ayni (butun kosular ayni etiketlerle).
  K4 video ve model agirliklarinin SHA-256'si on kayitli degerlerle ayni; test_kilidi araliklari T1/T2.
  K5 kilitli_test/puanlama.json yok ve git gecmisinde hic olmamis (puanlamadan sonra kosu yok).
  Kosu sonrasi: korunan dosya kosu sirasinda degistiyse kosu "gecersiz" (kalici). Ayni anda tek --calistir (.kilit).
  K6 (sistem, aralik) basina tek kosu. Durum "bitti" ya da "gecersiz" ise (diskte ya da git gecmisinde) yeniden
     calistirilmaz. Yalniz "yarim" (cikis kodu != 0 ve olay ciktisi olusmamis) kosu ayni kodla yeniden denenir;
     onceki deneme klasoru silinmez, <sistem>_<aralik>_denemeK/ olarak saklanir.
"""
import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import test_kilidi                                                  # noqa: E402

VIDEO_GORELI = "videolar/england_japan_tactical_1080p.mp4"
VIDEO = os.path.join(HERE, VIDEO_GORELI)
KURULUM = os.path.join(HERE, "olcum_setleri", "kurulum_eng_jpn.json")
ETIKET = os.path.join(HERE, "gercek_olaylar_engjpn_test.csv")
OYUN_DISI = os.path.join(HERE, "oyun_disi_engjpn_test.csv")
HASH_DOSYA = os.path.join(HERE, "TEST_ETIKET_HASH.txt")
DONMUS = (ETIKET, OYUN_DISI, HASH_DOSYA)
KLASOR_AD = "kilitli_test"
KLASOR = os.path.join(HERE, KLASOR_AD)
PUANLAMA = os.path.join(KLASOR, "puanlama.json")
ON_KAYIT_BELGE = "TEST_ONKAYIT_EK1.md"                # P1; ilk on kayit TEST_KILIDI_PUANLAMA.md (7b11ec8)
KORUNAN_KALIP = ("*.py", "*.json", "*.yaml", "*.yml", "TEST_KILIDI*.md", "TEST_ONKAYIT*.md",
                 "TOP_MODEL_SECIM_KURALI*.md", "ANALIZ_HATTI.md", "TAKIM_YONTEM_KILIDI.md")
ARALIKLAR = {"T1": (3600.0, 3780.0), "T2": (4800.0, 4980.0)}
SISTEMLER = ("v21", "v3")
SHA = {                                                             # on kayitli (2026-12-12)
    VIDEO_GORELI: "550e9b24a1c46190a9e46f475760c6dac987443996e127c80582bc40eb88e779",
    "best.pt": "e0593b8c24434336677bcb5ce46d86974adad991749afb48546f180f8e43fa90",
    "runs/top_b/egitim_b2/weights/best.pt": "a314d4a642ceeffe37adc34ebb6084ddc23a5f215dc5f8e39ae14dd257c4812e",
    "football-pitch-detection.pt": "28f68f7c4056d6d9b137efd2e7ab5f3c494039380c63831649126ced25628b36",
}
EXTRACT_VIDEO_ESKI = 'VIDEO = "barca_tactical.mp4"'
KAPALI_DURUMLAR = ("bitti", "gecersiz")


def git(*a, kontrol=True):
    r = subprocess.run(["git", "-c", "core.quotepath=false", "-C", HERE, *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if kontrol and r.returncode != 0:
        raise SystemExit(f"HATA: git {' '.join(a)}: {r.stderr.strip()}")
    return r


def dosya_sha(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def sha_lf(yol):
    from etiket_ortak import sha256
    return sha256(yol)


def korunan(yol):
    """P'den sonra degismesi yasak dosya mi (kilitli_test/ altindakiler haric)."""
    if yol.startswith(KLASOR_AD + "/"):
        return False
    ad = yol.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatchcase(ad, k) for k in KORUNAN_KALIP)


def kirli_izli():
    """Izli dosyalardaki degisiklikler (kilitli_test/ altindakiler haric)."""
    satir = git("status", "--porcelain", "--untracked-files=no").stdout.splitlines()
    return [s for s in satir if s.strip() and not s[3:].strip('"').startswith(KLASOR_AD + "/")]


def izli_ve_temiz(ad):
    izli = git("ls-files", "--error-unmatch", ad, kontrol=False).returncode == 0
    kirli = git("status", "--porcelain", "--", ad).stdout.strip()
    return izli and not kirli


def commitleri(ad):
    """Dosyaya dokunan butun commit'ler (butun dallar), yeniden eskiye."""
    return [c for c in git("log", "--all", "--format=%H", "--", ad).stdout.split() if c]


def ilk_commit(ad):
    out = git("log", "--diff-filter=A", "--format=%H", "--", ad).stdout.split()
    return out[-1] if out else None


def torun_mu(ata, c):
    """c, ata'nin kesin torunu mu (c != ata ve ata c'nin atasi)."""
    return c is not None and c != ata and git("merge-base", "--is-ancestor", ata, c, kontrol=False).returncode == 0


def gecmiste_var(ad):
    return bool(commitleri(ad))


def goreli(yol):
    return os.path.relpath(yol, HERE).replace(os.sep, "/")


def hash_oku():
    d = {}
    for s in open(HASH_DOSYA, encoding="utf-8"):
        if s.strip():
            h, ad = s.split()
            d[ad] = h
    return d


def etiketleri_yukle():
    """olay_etiket_test dogrulamasiyla iki CSV'yi okur (gecersizse SystemExit)."""
    import olay_etiket_test as oet
    tablo = oet.aralik_tablosu()
    if tablo != ARALIKLAR:
        raise SystemExit(f"HATA: araliklar on kayittan farkli: {tablo}")
    return oet.yukle(ETIKET, tablo), oet.yukle_od(OYUN_DISI, tablo)


def on_kayit_commit():
    p = ilk_commit(ON_KAYIT_BELGE)
    if p is None:
        raise SystemExit(f"HATA: {ON_KAYIT_BELGE} commit'li degil (on kayit yok)")
    return p


def durum_yolu(sistem, ar):
    return os.path.join(KLASOR, f"{sistem}_{ar}", "durum.json")


def durum_oku(sistem, ar):
    yol = durum_yolu(sistem, ar)
    if os.path.exists(yol):
        return json.load(open(yol, encoding="utf-8"))
    return None


def kosullar(video_sha=True):
    """K1-K5. Hata listesi ve bilgi sozlugu doner."""
    h, bilgi = [], {}
    p = on_kayit_commit()
    bilgi["on_kayit_commit"] = p
    bilgi["head"] = git("rev-parse", "HEAD").stdout.strip()
    # K1
    degisen = [x for x in git("diff", "--name-only", p, "HEAD").stdout.split() if x]
    yasak = [x for x in degisen if korunan(x)]
    if yasak:
        h.append(f"K1: on kayittan ({p[:7]}) sonra degisen kod/veri/belge: {yasak}")
    kirli = kirli_izli()
    if kirli:
        h.append("K1: calisma agaci temiz degil:\n    " + "\n    ".join(kirli))
    if os.path.exists(os.path.join(HERE, "botsort.yaml")):
        h.append("K1: kok dizinde botsort.yaml var (izleyici ayarini ezebilir)")
    # K2 (TEST_ONKAYIT_EK1.md: gecmis tam olarak [F1, F0])
    import olay_etiket_test as oet
    f_commit = set()
    for yol in DONMUS:
        ad = os.path.basename(yol)
        cs = commitleri(ad)
        if not os.path.exists(yol) or not izli_ve_temiz(ad):
            h.append(f"K2: {ad} yok, izli degil ya da degistirilmis")
        elif len(cs) != 2 or cs[1] != oet.F0:
            h.append(f"K2: {ad} git gecmisi [F1, F0={oet.F0[:7]}] olmali, bulunan {[c[:7] for c in cs]}")
        else:
            f_commit.add(cs[0])
    if len(f_commit) > 1:
        h.append("K2: iki etiket CSV'si ve TEST_ETIKET_HASH.txt ayni F1 commit'inde degil")
    elif len(f_commit) == 1 and not torun_mu(p, next(iter(f_commit))):
        h.append(f"K2: etiketler on kayit ekinden ({p[:7]}) once ya da onunla birlikte yeniden dondurulmus")
    bilgi["etiket_commit"] = next(iter(f_commit)) if len(f_commit) == 1 else None
    bilgi["etiket_commit_f0"] = oet.F0
    for s_ in SISTEMLER:
        for t_ in ARALIKLAR:
            d_ = durum_oku(s_, t_)
            if d_ and d_.get("on_kayit_commit") != p:
                h.append(f"K2: kilitli_test/{s_}_{t_} baska bir on kayitla ({str(d_.get('on_kayit_commit'))[:7]}) "
                         f"yapilmis; P1'den once ya da baska kurguyla. Tasinmali (TEST_ONKAYIT_EK1.md)")
    if os.path.exists(ETIKET) and os.path.exists(OYUN_DISI):
        try:
            olay, kesit = etiketleri_yukle()
            for t_ in ARALIKLAR:
                if not any(x[2] == t_ for x in olay):
                    h.append(f"K2: {t_} araliginda hic olay etiketi yok")
            if not oet.t1_degismedi(olay, kesit, oet.aralik_tablosu()):
                h.append("K2: T1 olaylari ya da T1 oyun disi kesitleri F0'dakinden farkli")
            if any(e is None for _, e, _ in kesit):
                h.append("K2: kapatilmamis oyun disi kesiti var")
            bilgi["etiket_sayisi"] = {t: sum(1 for x in olay if x[2] == t) for t in ARALIKLAR}
            bilgi["oyun_disi_kesit"] = len(kesit)
        except SystemExit as e:
            h.append(f"K2: etiket dogrulamasi: {e}")
    # K3
    if os.path.exists(HASH_DOSYA):
        kayit = hash_oku()
        for yol in (ETIKET, OYUN_DISI):
            ad = os.path.basename(yol)
            if os.path.exists(yol) and kayit.get(ad) != sha_lf(yol):
                h.append(f"K3: {ad} SHA-256 TEST_ETIKET_HASH.txt ile ayni degil")
        for s in SISTEMLER:
            for t in ARALIKLAR:
                d = durum_oku(s, t)
                if d and d.get("etiket_sha256_lf") and d["etiket_sha256_lf"] != kayit:
                    h.append(f"K3: {s}_{t} kosusu farkli etiket SHA'lariyla yapilmis")
        bilgi["etiket_sha256_lf"] = kayit
    else:
        h.append("K3: TEST_ETIKET_HASH.txt yok (once --dondur, sonra commit)")
    # K4
    for ad, beklenen in SHA.items():
        if ad == VIDEO_GORELI and not video_sha:
            continue
        yol = os.path.join(HERE, ad)
        if not os.path.exists(yol) or dosya_sha(yol) != beklenen:
            h.append(f"K4: {ad} yok ya da SHA-256 on kayittan farkli")
    if test_kilidi.kilitli_araliklar(VIDEO) != list(ARALIKLAR.values()):
        h.append("K4: test_kilidi araliklari on kayittan farkli")
    # K5
    if os.path.exists(PUANLAMA) or gecmiste_var(goreli(PUANLAMA)):
        h.append("K5: puanlama yapilmis; kosu artik yapilamaz")
    try:
        import torch
        import ultralytics
        bilgi["surum"] = dict(python=sys.version.split()[0], torch=torch.__version__, ultralytics=ultralytics.__version__)
    except Exception as e:                                          # bilgi amacli; kosul degil
        bilgi["surum"] = dict(python=sys.version.split()[0], hata=str(e))
    return h, bilgi


def kapali_mi(sistem, ar):
    """Durum 'bitti' ya da 'gecersiz' (diskte ya da herhangi bir commit'te) -> yeniden calistirilmaz."""
    d = durum_oku(sistem, ar)
    if d and d.get("durum") in KAPALI_DURUMLAR:
        return True
    g = goreli(durum_yolu(sistem, ar))
    for c in commitleri(g):
        try:
            if json.loads(git("show", f"{c}:{g}", kontrol=False).stdout).get("durum") in KAPALI_DURUMLAR:
                return True
        except ValueError:
            pass
    return False


def akit(komut, log, env):
    """Komutu calistir; stdout+stderr hem konsola hem log'a. Cikis kodu doner."""
    log.write(f"\n$ {' '.join(komut)}\n")
    log.flush()
    pr = subprocess.Popen(komut, cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace")
    for satir in pr.stdout:
        sys.stdout.write(satir)
        log.write(satir)
    return pr.wait()


def kosu_v21(d, a, b, log, env):
    kod = ("import os,sys; p=sys.argv.pop(1); s=open(p,encoding='utf-8').read(); e=%r; "
           "assert s.count(e)==1, 'extract_v2 VIDEO satiri bulunamadi'; s=s.replace(e,%r); sys.argv[0]=p; "
           "sys.path.insert(0,os.path.dirname(p)); exec(compile(s,p,'exec'),{'__name__':'__main__','__file__':p})"
           % (EXTRACT_VIDEO_ESKI, f'VIDEO = "{VIDEO_GORELI}"'))
    adimlar = [
        [sys.executable, "-c", kod, os.path.join(HERE, "extract_v2.py"),
         "--start-sec", repr(a), "--duration-sec", repr(b - a), "--out-dir", d],
        [sys.executable, os.path.join(HERE, "saha_kalibrasyon.py"), "--out-dir", d],
        [sys.executable, os.path.join(HERE, "events_v2.py"), "--in-dir", d, "--out-dir", d],
    ]
    for k in adimlar:
        rc = akit(k, log, env)
        if rc != 0:
            return rc
    shutil.copyfile(os.path.join(d, "events.csv"), os.path.join(d, "olaylar.csv"))   # events*.csv gitignore'da
    return 0


def kosu_v3(d, a, b, log, env):
    return akit([sys.executable, os.path.join(HERE, "analiz.py"), VIDEO, "--kurulum", KURULUM,
                 "--aralik", repr(a), repr(b), "--cikti", d, "--uzerine"], log, env)


def korunan_degisen(head):
    """Kosu basindaki HEAD'den bu yana (commit'li ya da commit'siz) degisen KORUNAN dosyalar."""
    adlar = set(git("diff", "--name-only", head).stdout.split())                 # head..calisma agaci (izli)
    adlar |= set(git("diff", "--name-only", head, "HEAD").stdout.split())
    return sorted(x for x in adlar if korunan(x))


def kosu_dogrula(sistem, d, a, b, head):
    """Kosu ciktisi on kayitli kurgu mu: kareler, sistem bayraklari, korunan dosyalar. (hatalar, uyarilar) doner.
    Korunmayan izli dosyalardaki degisiklik ya da HEAD degisimi yalniz uyaridir (sonraki kosudan once K1 yine
    denetlenir)."""
    h, u = [], []
    meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
    fps = meta["fps"]
    if (meta["start_frame"], meta["end_frame"]) != (int(round(a * fps)), int(round(b * fps))):
        h.append(f"kareler beklenenden farkli: {meta['start_frame']}-{meta['end_frame']}")
    if sistem == "v3":
        bi = json.load(open(os.path.join(d, "analiz_bilgi.json"), encoding="utf-8"))
        kirli = [s[3:].strip('"') for s in bi.get("git_kirli", [])]
        if not bi.get("events_v2_m3_roller") or bi["top_modeli"]["ad"] != "B2":
            h.append("v3 kosusu on kayitli kurguda degil (m3_roller / B2)")
        if any(korunan(x) for x in kirli):
            h.append(f"v3 kosusu sirasinda korunan dosya degismisti: {[x for x in kirli if korunan(x)]}")
    else:
        log = open(os.path.join(d, "log.txt"), encoding="utf-8").read()
        if "[--teams]" in log or "[--m3-roller]" in log or "[--set]" in log:
            h.append("v21 kosusu varsayilan events_v2 ile yapilmamis")
    kd = korunan_degisen(head)
    if kd:
        h.append(f"kosu sirasinda korunan dosyalar degisti: {kd}")
    if git("rev-parse", "HEAD").stdout.strip() != head:
        u.append("kosu sirasinda HEAD degisti (korunan dosya degismedi)")
    if kirli_izli():
        u.append("kosu sirasinda korunmayan izli dosyalar degisti")
    return h, u


def kalinti_kapat():
    """Sert kapanmadan kalan 'calisiyor' izin/durum dosyalarini kapat (yeniden kullanilamasin)."""
    for s in SISTEMLER:
        for t in ARALIKLAR:
            d = os.path.dirname(durum_yolu(s, t))
            izin = os.path.join(d, "izin.json")
            if os.path.exists(izin):
                try:
                    acik = json.load(open(izin, encoding="utf-8")).get("durum") == "calisiyor"
                except ValueError:
                    acik = True
                if acik:
                    json.dump(dict(durum="kapali", nonce=None), open(izin, "w", encoding="utf-8"))
            k = durum_oku(s, t)
            if k and k.get("durum") == "calisiyor":
                cikti = os.path.exists(os.path.join(d, "events.csv"))
                k.update(durum="gecersiz" if cikti else "yarim", not_="sert kapanma sonrasi kapatildi")
                json.dump(k, open(durum_yolu(s, t), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
                print(f"[{s} {t}] yarida kalmis kosu kapatildi -> {k['durum']}")


def surec_kilidi():
    """kilitli_test/.kilit uzerinde OS kilidi: ayni anda tek --calistir/--dondur. Surec olunce kilit kendiliginden
    birakilir (sert kapanma kalintisi engel olmaz). Dondurulen dosya nesnesi surec boyunca tutulmali."""
    os.makedirs(KLASOR, exist_ok=True)
    f = open(os.path.join(KLASOR, ".kilit"), "a+")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise SystemExit("HATA: baska bir nihai_test.py --calistir/--dondur calisiyor (kilitli_test/.kilit). "
                         "Kosular paralel degil, sirayla calistirilir.")
    return f


def calistir(sistemler, araliklar):
    _kilit = surec_kilidi()                                         # noqa: F841 (surec boyunca tutulur)
    kalinti_kapat()
    for sistem in sistemler:
        for ar in araliklar:
            a, b = ARALIKLAR[ar]
            if kapali_mi(sistem, ar):
                print(f"[{sistem} {ar}] kapali ({(durum_oku(sistem, ar) or {}).get('durum', 'git gecmisinde')}); "
                      f"yeniden calistirilmaz (K6)")
                continue
            h, bilgi = kosullar()                                   # her kosudan once yeniden
            if h:
                raise SystemExit("KILIT ACILMADI:\n  - " + "\n  - ".join(h))
            d = os.path.dirname(durum_yolu(sistem, ar))
            onceki = durum_oku(sistem, ar)
            deneme = (onceki or {}).get("deneme", 0) + 1
            gecmis = list((onceki or {}).get("gecmis", []))
            if os.path.isdir(d):                                    # yarim kalan deneme: silinmez, saklanir
                sakla = f"{d}_deneme{deneme - 1}"
                if os.path.exists(sakla):
                    raise SystemExit(f"HATA: {sakla} zaten var")
                os.replace(d, sakla)
                ol = os.path.join(sakla, "olaylar.csv")
                gecmis.append(dict({k: v for k, v in (onceki or {}).items() if k != "gecmis"}, klasor=goreli(sakla),
                                   olaylar_sha256_lf=sha_lf(ol) if os.path.exists(ol) else None))
            os.makedirs(d)
            nonce = secrets.token_hex(16)
            izin = os.path.join(d, "izin.json")
            kayit = dict(sistem=sistem, aralik_adi=ar, aralik=[a, b], deneme=deneme, gecmis=gecmis,
                         baslangic=datetime.datetime.now().isoformat(timespec="seconds"), **bilgi)
            json.dump(dict(kayit, durum="calisiyor"), open(durum_yolu(sistem, ar), "w", encoding="utf-8"),
                      indent=1, ensure_ascii=False)
            json.dump(dict(durum="calisiyor", nonce=nonce, kimlik="england_japan", aralik=[a, b],
                           video_boyut=os.path.getsize(VIDEO), sistem=sistem), open(izin, "w", encoding="utf-8"))
            env = dict(os.environ, **{test_kilidi.IZIN_ORTAM: izin, test_kilidi.NONCE_ORTAM: nonce,
                                      "PYTHONIOENCODING": "utf-8"})
            print(f"\n===== [{sistem} {ar}] {a}-{b} sn | deneme {deneme} =====", flush=True)
            rc, dogrulama, uyari = 1, None, []
            try:
                with open(os.path.join(d, "log.txt"), "w", encoding="utf-8") as log:
                    rc = (kosu_v21 if sistem == "v21" else kosu_v3)(d, a, b, log, env)
                if rc == 0:
                    dogrulama, uyari = kosu_dogrula(sistem, d, a, b, bilgi["head"])
            finally:
                json.dump(dict(durum="kapali", nonce=None), open(izin, "w", encoding="utf-8"))
                cikti = os.path.exists(os.path.join(d, "events.csv"))
                if rc == 0 and dogrulama == []:
                    son = "bitti"
                elif cikti:
                    son = "gecersiz"                                # olay ciktisi olustu ama kosu gecerli degil
                else:
                    son = "yarim"
                kayit.update(durum=son, cikis_kodu=rc, dogrulama_hatalari=dogrulama, uyarilar=uyari,
                             bitis=datetime.datetime.now().isoformat(timespec="seconds"))
                ol = os.path.join(d, "olaylar.csv")
                if os.path.exists(ol):
                    kayit["olaylar_sha256_lf"] = sha_lf(ol)
                json.dump(kayit, open(durum_yolu(sistem, ar), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            if son == "gecersiz":
                raise SystemExit(f"[{sistem} {ar}] GECERSIZ (cikis kodu {rc}, dogrulama {dogrulama}). Olay ciktisi "
                                 f"olustugu icin yeniden denenemez; bu ön kayitla bu kosu tamamlanamaz (raporlanir).")
            if son == "yarim":
                raise SystemExit(f"[{sistem} {ar}] YARIM KALDI (cikis kodu {rc}; olay ciktisi yok). Kod degistirmeden "
                                 f"yeniden calistirilabilir.")
            print(f"[{sistem} {ar}] bitti. Cikti: {d}", flush=True)
    kalan = [(s, a) for s in SISTEMLER for a in ARALIKLAR if not kapali_mi(s, a)]
    if kalan:
        print(f"Kalan kosular: {kalan}")
    else:
        print("Dort kosu da kapandi. Simdi: git add kilitli_test/*/durum.json kilitli_test/*/olaylar.csv ve commit; "
              "sonra python puanla_test.py")


def dondur():
    """TEST_ONKAYIT_EK1.md: F0'daki ilk dondurmanin ardindan YALNIZ BIR KEZ yeniden dondurma (F1). T1 F0'dakiyle ayni,
    her aralikta en az 1 olay; uc dosya tek commit'te."""
    _kilit = surec_kilidi()                                         # noqa: F841
    import olay_etiket_test as oet
    on_kayit_commit()
    for y in DONMUS:
        cs = commitleri(os.path.basename(y))
        if cs != [oet.F0]:
            raise SystemExit(f"HATA: {os.path.basename(y)} git gecmisi yalniz F0 ({oet.F0[:7]}) olmali, bulunan "
                             f"{[c[:7] for c in cs]}. Etiketler yeniden dondurulmus olabilir; ikinci kez dondurulamaz. "
                             f"('git stash -u' kalintisi da olabilir: git stash list)")
    olay, kesit = etiketleri_yukle()
    for t in ARALIKLAR:
        if not any(x[2] == t for x in olay):
            raise SystemExit(f"HATA: {t} araliginda hic olay etiketi yok; dondurulamaz")
    if any(e is None for _, e, _ in kesit):
        raise SystemExit("HATA: kapatilmamis oyun disi kesiti var (olay_etiket_test.py: o ile kapat ya da x ile sil)")
    if not oet.t1_degismedi(olay, kesit, oet.aralik_tablosu()):
        raise SystemExit("HATA: T1 olaylari/kesitleri F0'dakinden farkli; dondurulamaz (TEST_ONKAYIT_EK1.md)")
    satir = [f"{sha_lf(y)}  {os.path.basename(y)}" for y in (ETIKET, OYUN_DISI)]
    open(HASH_DOSYA, "w", encoding="utf-8", newline="\n").write("\n".join(satir) + "\n")
    for t in ARALIKLAR:
        print(f"  {t}: {sum(1 for x in olay if x[2] == t)} olay, {sum(1 for x in kesit if x[2] == t)} oyun disi kesit")
    print("\n".join(satir))
    adlar = [os.path.basename(y) for y in DONMUS]
    git("add", "--", *adlar)
    olay_sayi = ", ".join(f"{t} {sum(1 for x in olay if x[2] == t)}" for t in ARALIKLAR)
    git("commit", "-m", f"Kilitli test etiketleri yeniden donduruldu (TEST_ONKAYIT_EK1.md; {olay_sayi} olay, "
                        f"{len(kesit)} oyun disi kesit; T1 F0 ile ayni)", "--", *adlar)
    print(f"Commit'lendi: {git('rev-parse', '--short', 'HEAD').stdout.strip()} (yalniz {', '.join(adlar)})\n"
          f"Sonra: python nihai_test.py --denetle")


def main():
    ap = argparse.ArgumentParser(description="Kilitli olay testi (TEST_KILIDI_PUANLAMA.md)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dondur", action="store_true")
    g.add_argument("--denetle", action="store_true")
    g.add_argument("--calistir", action="store_true")
    g.add_argument("--durum", action="store_true")
    ap.add_argument("--sistem", choices=["v21", "v3", "hepsi"], default="hepsi")
    ap.add_argument("--aralik", choices=["T1", "T2", "hepsi"], default="hepsi")
    a = ap.parse_args()
    if a.dondur:
        dondur()
    elif a.denetle:
        h, bilgi = kosullar()
        print(json.dumps(bilgi, indent=1, ensure_ascii=False))
        print("KOSULLAR TAMAM: kilit acilabilir" if not h else "KILIT ACILMAZ:\n  - " + "\n  - ".join(h))
        sys.exit(1 if h else 0)
    elif a.durum:
        for s in SISTEMLER:
            for t in ARALIKLAR:
                d = durum_oku(s, t)
                print(f"  {s} {t}: {(d or {}).get('durum', 'yok')} (deneme {(d or {}).get('deneme', 0)})"
                      f"{' [git gecmisinde kapali]' if kapali_mi(s, t) and (d or {}).get('durum') not in KAPALI_DURUMLAR else ''}")
    else:
        calistir(SISTEMLER if a.sistem == "hepsi" else (a.sistem,), list(ARALIKLAR) if a.aralik == "hepsi" else [a.aralik])


if __name__ == "__main__":
    main()
