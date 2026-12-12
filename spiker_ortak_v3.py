"""spiker_ortak_v3.py - takvim v3: spiker_ortak_v2._segment ile AYNI mantik (4 sn kovalari, TOP KAYBI onceligi, birlesik pas,
>= MIN_ARA kurali, 10 sn pencere ozetleri) + iki ek:
  1) grup_zaman: 'son' = v2 davranisi (birlesik pas cumlesi = kovadaki SON olay + gecikme)
                 'ilk' = birlesik pas cumlesi = kovadaki ILK olay + gecikme
     DIKKAT: 'ilk' modda cumle, kovadaki sonraki paslar HENUZ OLMADAN baslayabilir. Canli yayinda kova [s, s+4) kapanmadan
     'N pas' bilinemez; yani 'ilk' zamanlamasi tam olarak canli uyumlu DEGILDIR (canli icin ancak ilk pas tek pas olarak anlatilabilir).
  2) olaylar (REC) ve pencere ozetleri (WIN) parametre olarak verilebilir (yeni segmentler icin; vars. spiker_ortak_v2.REC / WIN).
Her ogeye "zaman_referansi": olay | ilk_olay | son_olay | pencere eklenir.
spiker_ortak_v2.py DEGISMEDI (eski olcumlerin tekrarlanabilirligi); 'son' modda cikti v2 ile birebir aynidir.
"""
import spiker_ortak_v2 as so
from spiker_ortak import bolge_metni, olgu_olay, olgu_pencere

HERE, MIN_ARA = so.HERE, so.MIN_ARA


def segment(kaynak, t0, t1, gecikme, grup_zaman="son", rec=None, win=None):
    rec = so.REC if rec is None else rec
    win = so.WIN if win is None else win
    cfg = so.cfg
    ev = sorted([r for r in rec if r["kaynak"] == kaynak and t0 <= r["zaman_sn"] <= t1 and r["kimden"]["takim"] and r["kime"]["takim"]],
                key=lambda r: r["zaman_sn"])
    kumeler, cur = [], []
    for r in ev:
        if cur and r["zaman_sn"] < cur[0]["zaman_sn"] + MIN_ARA:
            cur.append(r)
        else:
            if cur:
                kumeler.append(cur)
            cur = [r]
    if cur:
        kumeler.append(cur)
    placed, onceki_t = [], -1e9
    for k in kumeler:
        tk = [r for r in k if r["tip"] == "TOP KAYBI"]
        ids = [r["id"] for r in k]
        if tk:
            r = max(tk, key=so.guven)
            t, tur, olgu, kaynak_, temsil, ref = r["zaman_sn"] + gecikme, "olay", olgu_olay(r), r, [r["id"]], "olay"
        else:
            takimlar = {r["kimden"]["takim"] for r in k}
            if len(k) >= 2 and len(takimlar) == 1:
                last = k[-1]
                if grup_zaman == "ilk":
                    t, ref = k[0]["zaman_sn"] + gecikme, "ilk_olay"
                else:
                    t, ref = last["zaman_sn"] + gecikme, "son_olay"
                tur, kaynak_, temsil = "olay_grup", k, ids
                olgu = {"tur": "olay_grup", "tip": "PAS", "takim": cfg[last["kimden"]["takim"]], "pas_sayisi": len(k), "bolge": bolge_metni(last["bolge_bitis"])}
            else:
                r = max(k, key=so.guven)
                t, tur, olgu, kaynak_, temsil, ref = r["zaman_sn"] + gecikme, "olay", olgu_olay(r), r, [r["id"]], "olay"
        t = max(t, onceki_t + MIN_ARA)
        placed.append((t, tur, temsil, olgu, kaynak_, ids, ref))
        onceki_t = t
    for w in [w for w in win if w["kaynak"] == kaynak and t0 <= w["baslangic_sn"] and w["bitis_sn"] <= t1]:
        t = w["bitis_sn"] + gecikme
        while t <= min(w["bitis_sn"] + 3.0, t1):
            if all(abs(t - p[0]) >= MIN_ARA for p in placed):
                placed.append((t, "pencere", list(w["olay_idleri"]), olgu_pencere(w), w, list(w["olay_idleri"]), "pencere"))
                break
            t += 0.5
    placed.sort(key=lambda p: p[0])
    return placed, ev, kumeler


def takvim_v3(segmentler, gecikme, grup_zaman="son", rec=None, win=None):
    items, tum_ev, tum_k = [], [], []
    for kaynak, t0, t1 in segmentler:
        placed, ev, kumeler = segment(kaynak, t0, t1, gecikme, grup_zaman, rec, win)
        for (t, tur, temsil, olgu, kaynak_, ids, ref) in placed:
            items.append(dict(id=f"v{len(items) + 1:02d}", kaynak=kaynak, zaman_sn=round(t, 2), zaman=f"{int(t // 60)}:{t % 60:05.2f}", tur=tur,
                              kaynak_olay_ids=temsil, kume_olay_ids=ids, olgu=olgu, zaman_referansi=ref, _kaynak=kaynak_))
        tum_ev += ev
        tum_k += kumeler
    return items, tum_ev, tum_k


def kapsama(items, ev):
    return so.kapsama(items, ev)
