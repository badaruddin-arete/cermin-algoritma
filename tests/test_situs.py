"""Situs statis: kelengkapan, keselarasan dengan sumber, dan kalkulator peramban."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from cermin.data import KELOMPOK, buat_dataset
from cermin.metrik import tayangan_per_pembuat, ukur
from cermin.situs import GAMBAR, bangun_html
from cermin.umpan import JUMLAH_UMPAN, SKEMA, buat_konteks, susun_umpan

AKAR = Path(__file__).resolve().parents[1]
HALAMAN = AKAR / "_site" / "index.html"


@pytest.fixture(scope="module")
def html():
    return HALAMAN.read_text(encoding="utf-8")


def test_halaman_selaras_dengan_pembangkit(html):
    # Bila gagal: jalankan `python -m cermin.situs`.
    assert html == bangun_html(AKAR / "docs" / "kepekaan.json")


@pytest.mark.parametrize("nama", GAMBAR)
def test_gambar_tersalin_dan_dirujuk(html, nama):
    salinan = AKAR / "_site" / "docs" / nama
    assert salinan.read_bytes() == (AKAR / "docs" / nama).read_bytes()
    assert f'src="docs/{nama}"' in html


def test_dataset_tersalin():
    a = (AKAR / "_site" / "docs" / "kepekaan.json").read_text(encoding="utf-8")
    assert a == (AKAR / "docs" / "kepekaan.json").read_text(encoding="utf-8")


def test_tabel_lengkap_tanpa_javascript(html):
    tanpa_skrip = re.sub(r"<script\b.*?</script>", "", html, flags=re.DOTALL)
    for id_tabel in ("tabel-seed-2026", "tabel-50-seed", "tabel-sapuan"):
        tabel = re.search(rf'<table id="{id_tabel}">.*?</table>', tanpa_skrip, re.DOTALL)
        assert tabel, id_tabel
        for nama in SKEMA:
            assert f"<code>{nama}</code>" in tabel.group(0)


def test_angka_tabel_utama(html):
    baris = re.search(
        r'<table id="tabel-seed-2026">.*?<code>campuran</code>(.*?)</tr>', html, re.DOTALL
    ).group(1)
    assert re.findall(r">([^<>]+)</td>", baris) == ["71,1%", "28,9%", "0,0%", "0,79", "21"]


def test_gaya_sesuai_batasan(html):
    gaya = re.search(r"<style>(.*?)</style>", html, re.DOTALL).group(1)
    for terlarang in ("gradient(", "box-shadow", "backdrop-filter", "@keyframes", "transition", "animation"):
        assert terlarang not in gaya
    for radius in re.findall(r"border-radius:\s*([^;}]+)", gaya):
        assert radius.strip() in ("0", "1px", "2px")


def test_tidak_ada_sumber_daya_luar(html):
    assert not re.search(r'(?:src|href)="https?://[^"]+\.(?:js|css|woff2?|png|jpg)"', html)
    assert "@import" not in html


# --- Kalkulator JavaScript dibandingkan dengan perhitungan Python ---

PELARI = """
const fs = require("fs"), vm = require("vm");
const html = fs.readFileSync(process.argv[1], "utf8");
const ambil = (re) => html.match(re)[1];
const data = JSON.parse(ambil(/<script type="application\\/json" id="data-simulasi">([\\s\\S]*?)<\\/script>/));
const kotak = {};
vm.createContext(kotak);
vm.runInContext(ambil(/<script id="inti">([\\s\\S]*?)<\\/script>/), kotak);
const kasus = JSON.parse(fs.readFileSync(0, "utf8"));
console.log(JSON.stringify(kasus.map(([nama, bobot]) => kotak.CerminInti.hitung(data, nama, bobot))));
"""

BOBOT_BAKU = [0.4, 0.3, 0.3]
BOBOT_UJI = [
    [1.0, 0.0, 0.0],
    [0.0, 1.0, 0.0],
    [0.0, 0.0, 1.0],
    [0.0, 0.0, 0.0],
    [0.25, 0.7, 0.05],
    [0.85, 0.15, 0.55],
]


def _umpan_campuran(c, bobot):
    w_sama, w_suka, w_baru = bobot
    skala = __import__("math").log1p

    def skor(u, k):
        return (
            w_sama * c.minat[u.id][k.topik] / 0.5
            + w_suka * skala(c.sinyal[k.id].suka) / skala(c.maks_suka)
            + w_baru * (1.0 - k.umur_jam / 72.0)
        )

    return {
        u.id: [
            k.id
            for k in sorted(c.ds.kiriman, key=lambda k: (-skor(u, k), k.id))[:JUMLAH_UMPAN]
        ]
        for u in c.ds.pengguna
    }


@pytest.mark.skipif(shutil.which("node") is None, reason="node tidak tersedia")
def test_kalkulator_peramban_sama_dengan_python():
    ds = buat_dataset()
    c = buat_konteks(ds)
    kasus = [[nama, BOBOT_BAKU] for nama in SKEMA]
    harapan = [susun_umpan(c, nama) for nama in SKEMA]
    for bobot in BOBOT_UJI:
        kasus.append(["campuran", bobot])
        harapan.append(_umpan_campuran(c, bobot))

    keluaran = subprocess.run(
        ["node", "-e", PELARI, str(HALAMAN)],
        input=json.dumps(kasus),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    for kasus_ini, hasil, umpan in zip(kasus, json.loads(keluaran), harapan):
        p = ukur(ds, umpan)
        per_pembuat = tayangan_per_pembuat(ds, umpan)
        assert hasil["perPembuat"] == [per_pembuat[x.id] for x in ds.pembuat], kasus_ini
        assert hasil["porsi"] == pytest.approx([p.porsi_tayangan[k] for k in KELOMPOK])
        assert hasil["gini"] == pytest.approx(p.gini_pembuat)
        assert hasil["takTampil"] == p.pembuat_tak_tampil
