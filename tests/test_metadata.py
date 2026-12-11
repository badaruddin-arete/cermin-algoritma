"""Lisensi, metadata sitasi, dan kebersihan teks repositori."""

import json
import os
import re
import tomllib
from pathlib import Path

import pytest

import cermin

AKAR = Path(__file__).resolve().parents[1]
VERSI = "1.0.0"

# Direktori yang tidak dipindai: data kendali versi dan artefak hasil jalan.
DILEWATI = {".git", "__pycache__", ".pytest_cache", ".venv", "build", "dist"}

# Dirangkai dari potongan agar berkas uji ini tidak mencocoki dirinya sendiri.
NAMA_TERLARANG = tuple(
    a + b
    for a, b in (
        ("cla", "ude"),
        ("anthro", "pic"),
        ("open", "ai"),
        ("chat", "gpt"),
        ("gem", "ini"),
        ("co-authored", "-by"),
    )
)

BERKAS_IMPERSONAL = ("README.md", "CITATION.cff", "codemeta.json", "_site/index.html")
KATA_GANTI = re.compile(r"\b(saya|kami|kita|ku|mu)\b", re.IGNORECASE)


def _baca(nama: str) -> str:
    return (AKAR / nama).read_text(encoding="utf-8")


def _semua_berkas():
    for pangkal, direktori, berkas in os.walk(AKAR):
        direktori[:] = [
            d for d in direktori if d not in DILEWATI and not d.endswith(".egg-info")
        ]
        for nama in berkas:
            yield Path(pangkal) / nama


def test_tidak_ada_nama_terlarang():
    temuan = []
    for berkas in _semua_berkas():
        isi = berkas.read_bytes().lower()
        for nama in NAMA_TERLARANG:
            if nama.encode() in isi:
                temuan.append(f"{berkas.relative_to(AKAR)}: {nama}")
    assert temuan == []


@pytest.mark.parametrize("nama", BERKAS_IMPERSONAL)
def test_teks_impersonal(nama):
    assert KATA_GANTI.findall(_baca(nama)) == []


def test_pyproject_dan_paket_selaras():
    proyek = tomllib.loads(_baca("pyproject.toml"))["project"]
    assert proyek["version"] == VERSI
    assert proyek["license"] == {"text": "MIT"}
    assert cermin.__version__ == VERSI


def test_lisensi_ganda():
    mit = _baca("LICENSE")
    assert mit.startswith("MIT License")
    assert "Copyright (c) 2026 M. Badaruddin" in mit
    assert "Permission is hereby granted, free of charge" in mit
    konten = _baca("LICENSE-CONTENT")
    assert "Attribution 4.0 International" in konten
    assert "Section 8 -- Interpretation." in konten
    assert "docs/kepekaan.json" in konten


def test_citation_cff():
    teks = _baca("CITATION.cff")
    for baris in (
        "cff-version: 1.2.0",
        'title: "Cermin Algoritma: Simulasi Pembobotan Umpan untuk Menelaah Politik Artefak"',
        'family-names: "Badaruddin"',
        'given-names: "M."',
        f'version: "{VERSI}"',
        'date-released: "2026-12-11"',
        'repository-code: "https://github.com/badaruddin-arete/cermin-algoritma"',
        'url: "https://badaruddin-arete.github.io/cermin-algoritma/"',
        "preferred-citation:",
        "abstract:",
    ):
        assert baris in teks
    assert re.search(r"^license: MIT$", teks, re.MULTILINE)
    for kunci in (
        "algorithmic-fairness",
        "philosophy-of-technology",
        "langdon-winner",
        "recommender-systems",
        "computational-social-science",
        "indonesia",
    ):
        assert f"- {kunci}" in teks


def test_codemeta_selaras_dengan_citation():
    meta = json.loads(_baca("codemeta.json"))
    cff = _baca("CITATION.cff")
    assert meta["@context"] == "https://doi.org/10.5063/schema/codemeta-2.0"
    assert meta["version"] == VERSI
    assert meta["datePublished"] == "2026-12-11"
    assert f'title: "{meta["name"]}"' in cff
    assert meta["codeRepository"] in cff
    assert meta["url"] in cff
    assert meta["author"] == [
        {"@type": "Person", "givenName": "M.", "familyName": "Badaruddin"}
    ]
    assert set(meta["license"]) == {
        "https://spdx.org/licenses/MIT",
        "https://spdx.org/licenses/CC-BY-4.0",
    }
    for kunci in meta["keywords"]:
        assert f"- {kunci}" in cff
