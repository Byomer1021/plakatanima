r"""Capraz dogrulamanin bolmesi, istatistikleri ve yayindaki sayilar.

Sayilarin testi `results/capraz.csv` ve `capraz_kirpma.csv` uzerinden calisiyor.
Ikisinde de plaka metni yok, yani herkes yeniden hesaplayabilir.

Calistirmak icin:
    python -m pytest tests/test_capraz.py
"""

from __future__ import annotations

import csv
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import capraz as c  # noqa: E402

CSV = ROOT / "results" / "capraz.csv"
KIRPMA = ROOT / "results" / "capraz_kirpma.csv"


# --------------------------------------------------------------------------
# Bolme
# --------------------------------------------------------------------------

def test_her_plaka_bir_kez_test_kumesinde():
    plakalar = [f"P{i:03d}" for i in range(272)]
    bolmeler = list(c.turlar(plakalar * 3))          # bir plakanin cok kirpmasi olabilir
    assert [(len(e), len(s), len(t)) for e, s, t in bolmeler] == [(204, 34, 34)] * 8
    assert Counter(p for _, _, t in bolmeler for p in t) == Counter(plakalar)
    for egitim, secim, test in bolmeler:
        assert not (egitim & secim or egitim & test or secim & test)
        assert egitim | secim | test == set(plakalar)


def test_bolme_etiket_dosyasinin_sirasina_bagli_degil():
    plakalar = [f"P{i:03d}" for i in range(100)]
    assert list(c.turlar(plakalar)) == list(c.turlar(reversed(plakalar)))


# --------------------------------------------------------------------------
# Istatistik
# --------------------------------------------------------------------------

def test_ilk_raporun_istatistikleri_yeniden_cikiyor():
    """Gunluk bolum 18: 18/34 icin %37-69, yedi kayip uc kazanc icin p = 0.34."""
    alt, ust = c.wilson(18, 34)
    assert (round(alt, 2), round(ust, 2)) == (0.37, 0.69)
    assert c.mcnemar(7, 3) == pytest.approx(0.34375)
    assert c.mcnemar(0, 0) == 1.0 and c.mcnemar(5, 5) == 1.0


def test_kose_hatasi_plaka_genisliginin_orani():
    import numpy as np
    elle = np.array([[0, 0], [200, 0], [200, 50], [0, 50]], float)
    assert c.kose_hatasi(elle + [3, 4], elle) == pytest.approx(5 / 200)


# --------------------------------------------------------------------------
# Sonuc dosyalari
# --------------------------------------------------------------------------

def test_plaka_ve_kirpma_tablolari_ayni_kosudan():
    plakalar, kirpmalar = c.oku(CSV), c.oku(KIRPMA)
    assert (len(plakalar), len(kirpmalar)) == (272, 811)
    kare = Counter((k["tur"], k["plaka"]) for k in kirpmalar)
    assert kare == {(p["tur"], p["plaka"]): int(p["kirpma"]) for p in plakalar}
    tek = {(k["tur"], k["plaka"]): k for k in kirpmalar if kare[k["tur"], k["plaka"]] == 1}
    for p in plakalar:                               # tek kareli plakada oylama bir sey degistiremez
        k = tek.get((p["tur"], p["plaka"]))
        assert k is None or all(k[ad] == p[ad] for ad in c.KURULUMLAR)


def test_json_tablolardan_yeniden_hesaplaniyor():
    import json
    assert json.loads(CSV.with_suffix(".json").read_text(encoding="utf-8")) == \
        json.loads(json.dumps(c.ozetle(c.oku(CSV), c.oku(KIRPMA))))


def test_readme_sayilari_tablolardan():
    """README'nin sonuc tablosu ve kose cumlesi, Turkcesi de Ingilizcesi de."""
    ozet, metin = c.ozetle(c.oku(CSV), c.oku(KIRPMA)), (ROOT / "README.md").read_text(encoding="utf-8")
    for ad in c.KURULUMLAR:
        kalin, (alt, ust) = "**" if ad == "tam" else "", (100 * v for v in ozet["aralik"][ad])
        for aralik in (f"%{alt:.0f} ile %{ust:.0f}", f"{alt:.0f} to {ust:.0f}%"):
            assert f"| {kalin}{ozet['dogru'][ad]} / 272{kalin} | {kalin}{aralik}{kalin} |" in metin, (ad, aralik)
    kose = ozet["kose_modelinin_bedeli"]
    assert f"{kose['kayip']} plaka kaybediliyor, {kose['kazanc']} plaka kazanılıyor" in metin
    assert f"loses {kose['kayip']} plates and gains {kose['kazanc']}" in metin


# --------------------------------------------------------------------------
# Mahremiyet
# --------------------------------------------------------------------------

#: Belgelerde ornek diye gecen, uydurulmus plakalar.
UYDURMA = {"34ABC123", "34AB123", "34ABC12"}
PLAKA = re.compile(r"(?<![0-9A-Za-z])(0[1-9]|[1-7][0-9]|8[01])\s?([A-Z]{1,3})\s?([0-9]{2,5})(?![0-9A-Za-z])")


def test_depoda_plaka_yok():
    """Belgeye ornek yazarken elin altindaki gercek plakayi koymak kolay. Burada takiliyor."""
    izlenen = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    bulunan = []
    for ad in izlenen.decode("utf-8").split("\0"):
        yol = ROOT / ad
        if not yol.is_file():
            continue
        try:
            metin = yol.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        # Dizginin kendisi yazilmiyor: hata mesaji da bir yere kopyalanabilir.
        bulunan += [f"{ad}:{metin.count(chr(10), 0, m.start()) + 1}" for m in PLAKA.finditer(metin)
                    if "".join(m.groups()) not in UYDURMA]
    assert not bulunan


def test_sonuc_tablolarinda_kimlik_yok():
    """Plaka metni, dosya adi ve zaman tablolara girmiyor."""
    for yol, alanlar in ((CSV, c.PLAKA_ALANLARI), (KIRPMA, c.KIRPMA_ALANLARI)):
        with yol.open(encoding="utf-8", newline="") as f:
            satirlar = list(csv.reader(f))
        assert satirlar[0] == alanlar
    assert {p["kayit"] for p in c.oku(CSV)} == {"maltepe", "istabul_yagmur", "istanbul_gece"}
