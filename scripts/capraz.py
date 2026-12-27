"""Ayni olcum sekiz kez: 272 plakanin her biri bir kez test kumesinde.

Neden
-----
Ilk raporun sayisi (18/34) tek bir 34 plakalik kumeden geliyordu. Kume hicbir
karara girmemisti ama kucuktu: %95 araligi %37-69, ve elle isaretlenmis koseyle
modelin buldugu kose arasindaki fark (22'ye 18) sanstan ayrilamiyordu
(gunluk, bolum 18).

Nasil
-----
Plakalar sekiz parcaya bolunuyor. Her turda bir parca TEST, bir parca SECIM
(epoch ve guven egrisi), kalan altisi EGITIM: 204 / 34 / 34 plaka, yani ilk
bolmenin boyutlari. Her turda taniyici sentetik agirliktan yeniden ince
ayarlaniyor, kose modeli sifirdan egitiliyor. Bir plakayi okuyan modeller onu
ne egitimde ne secimde gormus oluyor.

Her plaka icin dort kurulum:

  sentetik     hic gercek plaka gormemis taniyici, duz cozum, cogunluk oyu
  ince         + gercek plakalarla ince ayar
  cozumleyici  + C++ kisitli cozumleyici, guven agirlikli oy
  tam          + koseleri elle isaretlemek yerine model buluyor

Neyi gidermiyor: ince ayarin ve kose modelinin hiperparametreleri (epoch
sayisi, ogrenme hizi, oylama yontemi) ilk bolmenin secim kumesine bakilarak
secilmisti ve o 34 plaka artik bir turda test. Karelerin plakaya gore
gruplanmasi da hala elde, yani takip hatasi dahil degil.

Ciktida plaka metni ve dosya adi YOK. `capraz.csv` plaka basina tur, kayit,
kirpma sayisi ve dort dogru/yanlis tutuyor, `capraz_kirpma.csv` ayni seyi
kirpma basina ve kose hatasiyla. Plakalar her turda karistirilip numaralanmis.

Kullanim (CPU'da tur basina saatler surer; yarim kalirsa kaldigi turdan devam eder):
    python scripts/capraz.py
    python scripts/capraz.py --turlar 1 2 --cekirdek 1     # birkacini ayri surecte
    python scripts/capraz.py --ozet          # egitmeden, results/capraz.csv'den
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from vote import s_cogunluk, s_guven_agirlikli  # noqa: E402

TUR_SAYISI = 8
KURULUMLAR = ["sentetik", "ince", "cozumleyici", "tam"]
PLAKA_ALANLARI = ["tur", "plaka", "kayit", "kirpma", *KURULUMLAR]
KIRPMA_ALANLARI = ["tur", "plaka", "kose_hatasi", *KURULUMLAR]
#: Kose hatasi araliklari (plaka genisliginin orani), gunluk bolum 18'deki gibi.
KOSE_KENARLARI = [0.0, 0.03, 0.05, 0.10, math.inf]


# --------------------------------------------------------------------------
# Bolme ve istatistik
# --------------------------------------------------------------------------

def turlar(plakalar, n=TUR_SAYISI, seed=0):
    """Her tur icin (egitim, secim, test) plaka kumeleri."""
    plakalar = sorted(set(plakalar))
    random.Random(seed).shuffle(plakalar)
    parca = [set(plakalar[i::n]) for i in range(n)]
    for i in range(n):
        secim = parca[(i + 1) % n]
        egitim = set().union(*(p for j, p in enumerate(parca) if j not in (i, (i + 1) % n)))
        yield egitim, secim, parca[i]


def wilson(k, n, z=1.96):
    """Oranin %95 araligi (Wilson)."""
    p = k / n
    orta = (p + z * z / (2 * n)) / (1 + z * z / n)
    yari = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return orta - yari, orta + yari


def mcnemar(b, c):
    """Ayrik ciftlerden iki yonlu kesin p: b yalniz ilkinde, c yalniz ikincisinde dogru."""
    n = b + c
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n) if n else 1.0


def ozetle(satirlar, kirpmalar=()):
    """results/capraz*.csv satirlarindan yayindaki butun sayilar."""
    n = len(satirlar)
    dogru = {k: sum(int(s[k]) for s in satirlar) for k in KURULUMLAR}
    out = {"plaka": n, "kirpma": sum(int(s["kirpma"]) for s in satirlar), "dogru": dogru,
           "aralik": {k: [round(v, 4) for v in wilson(dogru[k], n)] for k in KURULUMLAR}}
    for ad, (a, b) in {"cozumleyicinin_katkisi": ("ince", "cozumleyici"),
                       "kose_modelinin_bedeli": ("cozumleyici", "tam")}.items():
        kayip = sum(int(s[a]) > int(s[b]) for s in satirlar)
        kazanc = sum(int(s[b]) > int(s[a]) for s in satirlar)
        out[ad] = {"kayip": kayip, "kazanc": kazanc, "p": round(mcnemar(kayip, kazanc), 5)}
    for alan in ("kayit", "tur"):
        grup = defaultdict(list)
        for s in satirlar:
            grup[str(s[alan])].append(int(s["tam"]))
        out[f"tam_{alan}"] = {k: [sum(v), len(v)] for k, v in sorted(grup.items())}
    for ad, secici in (("tek_kare", lambda k: k == 1), ("iki_dort_kare", lambda k: 2 <= k <= 4),
                       ("bes_ve_ustu", lambda k: k >= 5)):
        v = [int(s["tam"]) for s in satirlar if secici(int(s["kirpma"]))]
        out[f"tam_{ad}"] = [sum(v), len(v)]
    out["kose_kaybi_tek_kareli"] = sum(int(s["cozumleyici"]) > int(s["tam"]) and int(s["kirpma"]) == 1 for s in satirlar)
    if kirpmalar:
        hata = np.array([float(k["kose_hatasi"]) for k in kirpmalar])
        tam = np.array([int(k["tam"]) for k in kirpmalar])
        out["kirpma_dogru"] = {k: sum(int(s[k]) for s in kirpmalar) for k in KURULUMLAR}
        out["kose_hatasi"] = {"ortanca": round(float(np.median(hata)), 4), "ortalama": round(float(hata.mean()), 4),
                              "yuzde_besi_asan": round(float((hata > 0.05).mean()), 4)}
        out["kose_hatasina_gore_tam"] = [
            [a, b if math.isfinite(b) else None, int(tam[m].sum()), int(m.sum())]
            for a, b in zip(KOSE_KENARLARI, KOSE_KENARLARI[1:]) for m in [(hata >= a) & (hata < b)]]
    return out


# --------------------------------------------------------------------------
# Bir tur
# --------------------------------------------------------------------------

def plaka_dogru(okumalar, metinler, oy):
    """{plaka: oylamadan cikan okuma dogru mu}"""
    grup = defaultdict(list)
    for o, m in zip(okumalar, metinler):
        grup[m].append(o)
    return {m: int(oy(v) == m) for m, v in grup.items()}


def tur_kos(no, bolme, kayitlar, paket, args):
    import torch

    import finetune
    import train_corners
    from calibrate import lojistik_uydur
    from end_to_end import cozumle, guvenle, kirp, kose_tahmin, taniyici_matrisleri
    from train_recognizer import coz_greedy, model_kur

    cihaz = torch.device("cpu")
    egitim, secim, test = bolme
    print(f"\n{'=' * 66}\nTUR {no}: egitim {len(egitim)}, secim {len(secim)}, test {len(test)} plaka\n{'=' * 66}")
    (sx, sy), (gx, gy) = paket
    gercek = [(gx[i], gy[i], gy[i]) for i in range(len(gy))]
    k = {ad: [r for r in kayitlar if r[2] in p] for ad, p in (("egitim", egitim), ("secim", secim), ("test", test))}

    tan = model_kur().to(memory_format=torch.channels_last)     # ayni hesap, CPU'da %15-20 daha hizli
    tan.load_state_dict(torch.load(args.baslangic, map_location=cihaz, weights_only=False)["model"])
    ham = model_kur()
    ham.load_state_dict(tan.state_dict())
    durum, _, _ = finetune.egit(tan, [g for g in gercek if g[2] in egitim], [g for g in gercek if g[2] in secim],
                                (sx, sy), cihaz, epoch=args.epoch_ince)
    tan.load_state_dict(durum["model"])

    kose = train_corners.model_kur()
    durum, _, _ = train_corners.egit(k["egitim"], k["secim"], cihaz, epoch=args.epoch_kose)
    kose.load_state_dict(durum["model"])

    gecici = args.gecici / f"tur{no}"          # turlar ayni anda kosabilir
    # Guven egrisi secim kumesinde, elle isaretlenmis koselerle (calibrate.py gibi).
    veri = kose_tahmin(kose, k["secim"], cihaz)
    coz = cozumle(taniyici_matrisleri(tan, [kirp(im, elle) for im, _, elle, _ in veri], cihaz), args.exe, gecici)
    w = lojistik_uydur(np.array([[marj, lp] for _, marj, lp in coz]),
                       np.array([t == r[3] for (t, _, _), r in zip(coz, veri)], float))
    egri = {"sabit": w[0], "marj": w[1], "lp": w[2]}

    veri = kose_tahmin(kose, k["test"], cihaz)
    metin = [r[3] for r in veri]
    elle = [kirp(im, e) for im, _, e, _ in veri]
    model = [kirp(im, t) for im, t, _, _ in veri]
    duz = lambda m, kirpmalar: [(coz_greedy(x), 1.0) for x in taniyici_matrisleri(m, kirpmalar, cihaz)]
    kisitli = lambda kirpmalar: guvenle(cozumle(taniyici_matrisleri(tan, kirpmalar, cihaz), args.exe, gecici), egri)
    okuma = {"sentetik": duz(ham, elle), "ince": duz(tan, elle), "cozumleyici": kisitli(elle), "tam": kisitli(model)}
    dogru = {ad: plaka_dogru(o, metin, s_cogunluk if ad in ("sentetik", "ince") else s_guven_agirlikli)
             for ad, o in okuma.items()}

    sira = sorted(test)
    random.Random(no).shuffle(sira)           # numara plakanin alfabetik yerini soylemesin
    kare = Counter(metin)
    kaynak = {r[2]: r[0].stem.rsplit("_", 2)[0] for r in k["test"]}
    plakalar = [{"tur": no, "plaka": i, "kayit": kaynak[p], "kirpma": kare[p], **{ad: dogru[ad][p] for ad in KURULUMLAR}}
                for i, p in enumerate(sira)]
    kirpmalar = [{"tur": no, "plaka": sira.index(m), "kose_hatasi": round(kose_hatasi(t, e), 4),
                  **{ad: int(okuma[ad][j][0] == m) for ad in KURULUMLAR}} for j, (_, t, e, m) in enumerate(veri)]
    return plakalar, sorted(kirpmalar, key=lambda s: (s["plaka"], s["kose_hatasi"]))


def kose_hatasi(tahmin, elle):
    """Dort kosenin ortalama uzakligi, plaka genisliginin orani olarak (end_to_end.py ile ayni tanim)."""
    return float(np.linalg.norm(tahmin - elle, axis=1).mean() / max(1e-6, np.linalg.norm(elle[1] - elle[0])))


def yaz(yol, satirlar, alanlar):
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, alanlar, lineterminator="\n")
        w.writeheader()
        w.writerows(satirlar)


def oku(yol):
    with yol.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ozet", action="store_true", help="egitme, var olan sonucu ozetle")
    ap.add_argument("--turlar", type=int, nargs="+", default=list(range(TUR_SAYISI)),
                    help="sadece bu turlari kos; sonuc hepsi bitince yaziliyor")
    ap.add_argument("--crops", type=Path, default=ROOT / "data" / "crops")
    ap.add_argument("--etiket", type=Path, default=ROOT / "data" / "labels.jsonl")
    ap.add_argument("--paket", type=Path, default=ROOT / "paket")
    ap.add_argument("--baslangic", type=Path, default=ROOT / "runs" / "taniyici" / "son.pt")
    ap.add_argument("--exe", type=Path, default=ROOT / "cpp" / "decode.exe")
    ap.add_argument("--epoch-ince", type=int, default=60)
    ap.add_argument("--epoch-kose", type=int, default=300)
    ap.add_argument("--cekirdek", type=int, default=0, help="torch is parcacigi (0: kendi secsin)")
    ap.add_argument("--gecici", type=Path, default=ROOT / "runs" / "capraz")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "capraz.csv")
    args = ap.parse_args(argv)
    kirpma_yolu = args.out.with_name(f"{args.out.stem}_kirpma.csv")

    if not args.ozet:
        import torch

        from train_corners import kayitlari_oku
        from train_recognizer import paketi_ac
        if args.cekirdek:
            torch.set_num_threads(args.cekirdek)
        kayitlar, paket = kayitlari_oku(args.crops, args.etiket), paketi_ac(args.paket)
        yer = lambda no: (args.gecici / f"tur{no}.csv", args.gecici / f"tur{no}_kirpma.csv")
        for no, bolme in enumerate(turlar(k[2] for k in kayitlar)):
            ara, ara_kirpma = yer(no)
            if no in args.turlar and not ara.is_file():
                p, k = tur_kos(no, bolme, kayitlar, paket, args)
                yaz(ara_kirpma, k, KIRPMA_ALANLARI)
                yaz(ara, p, PLAKA_ALANLARI)
                print(json.dumps({"tur": no, "dogru": ozetle(oku(ara))["dogru"]}), flush=True)
        eksik = [no for no in range(TUR_SAYISI) if not yer(no)[0].is_file()]
        if eksik:
            print(f"Kosulmamis turlar: {eksik}. Sonuc hepsi bitince yazilacak.")
            return 0
        satirlar, kirpmalar = ([s for no in range(TUR_SAYISI) for s in oku(yer(no)[i])] for i in (0, 1))
        yaz(args.out, satirlar, PLAKA_ALANLARI)
        yaz(kirpma_yolu, kirpmalar, KIRPMA_ALANLARI)

    o = ozetle(oku(args.out), oku(kirpma_yolu))
    print(json.dumps(o, indent=2, ensure_ascii=False))
    args.out.with_suffix(".json").write_text(json.dumps(o, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
