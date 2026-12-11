"""Pembangkit situs statis satu halaman di _site/.

Seluruh angka pada halaman berasal dari simulasi seed 2026 dan dari
docs/kepekaan.json, sehingga halaman tidak ditulis dengan tangan. Gaya,
skrip, dan data disisipkan ke satu berkas HTML.
"""

from __future__ import annotations

import json
import shutil
from html import escape
from pathlib import Path
from string import Template

from .data import JUMLAH_PEMBUAT, KELOMPOK, TOPIK, Dataset, buat_dataset
from .kepekaan import BERKAS_BUKTI, muat
from .metrik import Paparan, tayangan_per_pembuat, ukur
from .umpan import JUMLAH_UMPAN, SKEMA, Konteks, buat_konteks, susun_umpan

WEB = Path(__file__).parent / "web"
GAMBAR = (
    "porsi-tayangan.png",
    "rentang-seed.png",
    "kepekaan-koefisien.png",
    "gini-per-putaran.png",
)
SKEMA_AWAL = "campuran"

DESKRIPSI = {
    "acak": "Urutan acak, sebagai pembanding umpan yang tidak memihak.",
    "kronologis": "Kiriman terbaru lebih dulu.",
    "suka": "Jumlah suka mutlak.",
    "suka_rasio": "Suka per penonton awal, dengan penghalus (suka + 1) / (penonton + 10).",
    "waktu_tonton": "Total detik tonton.",
    "kesamaan": "Hanya kecocokan topik kiriman dengan minat pengguna.",
    "campuran": "Gabungan berbobot kesamaan minat, suka (skala log), dan kebaruan.",
}

# Gambar, judul, keterangan metodologis, teks alternatif.
GALERI = (
    (
        "porsi-tayangan.png",
        "Porsi tayangan per skema, seed 2026",
        "Porsi tayangan tiap kelompok pembuat pada satu dataset. Garis putus-putus menandai porsi kiriman kelompok; batang di atas garis berarti kelompok memperoleh tayangan melebihi porsi kirimannya. Satu seed merupakan satu undian.",
        "Diagram batang porsi tayangan kelompok besar, menengah, dan baru untuk tujuh skema.",
    ),
    (
        "rentang-seed.png",
        "Ketahanan terhadap seed",
        "Porsi tayangan pembuat baru pada seed 1 sampai 50. Penanda menunjukkan rata-rata, garis tegak menunjukkan nilai terendah sampai tertinggi. Rentang lebar pada kronologis berarti hasilnya bergantung pada umur kiriman yang kebetulan terbentuk.",
        "Diagram rentang porsi pembuat baru untuk tujuh skema pada 50 seed.",
    ),
    (
        "kepekaan-koefisien.png",
        "Kepekaan terhadap penonton awal",
        "Asumsi utama model diuji dengan menyapu koefisien penonton awal per pengikut dari 0 sampai 1,0 (penonton dasar 20, rata-rata 20 seed). Pada koefisien 0 seluruh kiriman mulai dengan jumlah penonton yang sama.",
        "Diagram garis porsi pembuat baru menurut koefisien penonton awal.",
    ),
    (
        "gini-per-putaran.png",
        "Umpan balik lima putaran",
        "Indeks Gini antarpembuat ketika tayangan menambah suka dan waktu tonton, lalu umpan disusun ulang. Skema tanpa sinyal keterlibatan tidak berubah. Percobaan memakai satu dataset dan satu seed, sehingga tidak digunakan untuk menyimpulkan arah umum.",
        "Diagram garis indeks Gini antarpembuat selama lima putaran umpan balik.",
    ),
)


def _desimal(nilai: float, angka: int = 2) -> str:
    return f"{nilai:.{angka}f}".replace(".", ",")


def _persen(nilai: float, angka: int = 1) -> str:
    return _desimal(nilai * 100, angka) + "%"


def _bulat(nilai: float) -> float:
    # Pembulatan menjaga keluaran tetap sama antarversi Python.
    return round(nilai, 10)


def data_simulasi(ds: Dataset, c: Konteks) -> dict:
    """Data seed 2026 dalam bentuk ringkas untuk kalkulator di peramban."""
    nomor_pembuat = {p.id: i for i, p in enumerate(ds.pembuat)}
    nomor_kiriman = {k.id: i for i, k in enumerate(ds.kiriman)}
    acak = susun_umpan(c, "acak")
    return {
        "seed": ds.seed,
        "jumlahUmpan": JUMLAH_UMPAN,
        "maksSuka": c.maks_suka,
        "pembuat": [KELOMPOK.index(p.kelompok) for p in ds.pembuat],
        "minat": [[_bulat(u.minat[t]) for t in TOPIK] for u in ds.pengguna],
        # pembuat, topik, umur (jam), penonton awal, suka, detik tonton
        "kiriman": [
            [
                nomor_pembuat[k.pembuat_id],
                TOPIK.index(k.topik),
                k.umur_jam,
                c.sinyal[k.id].dilihat,
                c.sinyal[k.id].suka,
                _bulat(c.sinyal[k.id].tonton_detik),
            ]
            for k in ds.kiriman
        ],
        # Urutan acak ditarik oleh pembangkit Python lalu disimpan apa adanya.
        "acak": [[nomor_kiriman[i] for i in acak[u.id]] for u in ds.pengguna],
    }


def _tombol() -> str:
    return "\n".join(
        f'<button type="button" data-skema="{nama}" data-deskripsi="{escape(DESKRIPSI[nama])}"'
        f' aria-pressed="{str(nama == SKEMA_AWAL).lower()}"><code>{nama}</code></button>'
        for nama in SKEMA
    )


def _batang_porsi(p: Paparan) -> str:
    return "".join(
        f'<span class="isi-{k}" data-kelompok="{k}" style="flex-grow:{_bulat(p.porsi_tayangan[k])}"'
        f'{" hidden" if p.porsi_tayangan[k] == 0 else ""}></span>'
        for k in KELOMPOK
    )


def _baris_porsi(p: Paparan) -> str:
    return "\n".join(
        f'<tr><th scope="row"><span class="kunci isi-{k}"></span>{k.capitalize()}</th>'
        f'<td data-porsi="{k}">{_persen(p.porsi_tayangan[k])}</td>'
        f"<td>{_persen(p.porsi_kiriman[k])}</td></tr>"
        for k in KELOMPOK
    )


def _strip(ds: Dataset, umpan: dict[str, list[str]]) -> str:
    """Satu batang per pembuat; pembuat tanpa tayangan ditandai kotak kosong."""
    tayangan = tayangan_per_pembuat(ds, umpan)
    maks = max(tayangan.values())
    batang = []
    for i, p in enumerate(ds.pembuat):
        n = tayangan[p.id]
        tinggi = round(n / maks * 170, 2) if n else 5
        kelas = f"isi-{p.kelompok}" if n else "nihil"
        batang.append(
            f'<rect x="{i * 20 + 3}" y="{round(178 - tinggi, 2)}" width="14" height="{tinggi}"'
            f' class="{kelas}" data-kelompok="{p.kelompok}" data-id="{p.id}">'
            f"<title>{p.id}: {n} tayangan</title></rect>"
        )
    pemisah = "".join(
        f'<line x1="{x}" y1="0" x2="{x}" y2="178" class="pemisah"/>'
        for x in (
            JUMLAH_PEMBUAT["besar"] * 20,
            (JUMLAH_PEMBUAT["besar"] + JUMLAH_PEMBUAT["menengah"]) * 20,
        )
    )
    return (
        f'<svg id="strip" viewBox="0 0 800 180" role="img" aria-labelledby="judul-strip">'
        f"{pemisah}"
        f'<line x1="0" y1="178.5" x2="800" y2="178.5" class="dasar"/>'
        f"{''.join(batang)}</svg>"
    )


def _tabel(id_tabel: str, judul: str, kepala: list[str], baris: list[list[str]]) -> str:
    th = "".join(f'<th scope="col">{k}</th>' for k in kepala)
    isi = "\n".join(
        f'<tr><th scope="row">{b[0]}</th>' + "".join(f"<td>{s}</td>" for s in b[1:]) + "</tr>"
        for b in baris
    )
    return (
        f'<div class="gulung" tabindex="0" role="region" aria-label="{judul}">'
        f'<table id="{id_tabel}"><caption>{judul}</caption>'
        f"<thead><tr>{th}</tr></thead>\n<tbody>\n{isi}\n</tbody></table></div>"
    )


def _tabel_utama(hasil: dict[str, Paparan]) -> str:
    baris = [
        [f"<code>{nama}</code>"]
        + [_persen(p.porsi_tayangan[k]) for k in KELOMPOK]
        + [_desimal(p.gini_pembuat), str(p.pembuat_tak_tampil)]
        for nama, p in hasil.items()
    ]
    patokan = next(iter(hasil.values())).porsi_kiriman
    baris.append(["porsi kiriman"] + [_persen(patokan[k]) for k in KELOMPOK] + ["", ""])
    return _tabel(
        "tabel-seed-2026",
        "Porsi tayangan per kelompok, seed 2026",
        ["Skema", "Besar", "Menengah", "Baru", "Gini antarpembuat", "Pembuat tanpa tayangan (dari 40)"],
        baris,
    )


def _rentang_persen(r: dict) -> str:
    return f"{_persen(r['rata'])} <span>({r['minimum'] * 100:.0f} sampai {r['maksimum'] * 100:.0f})</span>"


def _tabel_seed(seed_banyak: dict) -> str:
    baris = []
    for nama in SKEMA:
        r = seed_banyak[nama]
        g = r["gini"]
        baris.append(
            [
                f"<code>{nama}</code>",
                _rentang_persen(r["porsi_baru"]),
                _rentang_persen(r["porsi_besar"]),
                f"{_desimal(g['rata'])} <span>({_desimal(g['minimum'])} sampai {_desimal(g['maksimum'])})</span>",
            ]
        )
    return _tabel(
        "tabel-50-seed",
        "Ringkasan seed 1 sampai 50: rata-rata (terendah sampai tertinggi)",
        ["Skema", "Porsi pembuat baru", "Porsi pembuat besar", "Gini antarpembuat"],
        baris,
    )


def _tabel_sapuan(sapuan: dict) -> str:
    koefisien = sorted(sapuan, key=float)
    baris = [
        [f"<code>{nama}</code>"]
        + [_persen(sapuan[k][nama]["porsi_baru"]["rata"]) for k in koefisien]
        for nama in SKEMA
    ]
    kepala = ["Skema"] + [f"koef. {f'{float(k):g}'.replace('.', ',')}" for k in koefisien]
    return _tabel(
        "tabel-sapuan",
        "Porsi tayangan pembuat baru menurut koefisien penonton awal, rata-rata 20 seed",
        kepala,
        baris,
    )


def _galeri() -> str:
    return "\n".join(
        f"<figure><h3>{judul}</h3>"
        f'<a href="docs/{berkas}"><img src="docs/{berkas}" alt="{escape(alt)}"'
        f' width="2160" height="1248" loading="lazy"></a>'
        f"<figcaption>{ket}</figcaption></figure>"
        for berkas, judul, ket, alt in GALERI
    )


def bangun_html(bukti: Path = BERKAS_BUKTI) -> str:
    ds = buat_dataset()
    c = buat_konteks(ds)
    umpan = {nama: susun_umpan(c, nama) for nama in SKEMA}
    hasil = {nama: ukur(ds, umpan[nama]) for nama in SKEMA}
    seed_banyak, sapuan = muat(bukti)
    awal = hasil[SKEMA_AWAL]

    def baca(nama: str) -> str:
        return (WEB / nama).read_text(encoding="utf-8")

    return Template(baca("templat.html")).substitute(
        gaya=baca("gaya.css"),
        inti=baca("inti.js"),
        antarmuka=baca("antarmuka.js"),
        data=json.dumps(data_simulasi(ds, c), separators=(",", ":")),
        tombol=_tombol(),
        deskripsi_awal=escape(DESKRIPSI[SKEMA_AWAL]),
        batang_porsi=_batang_porsi(awal),
        baris_porsi=_baris_porsi(awal),
        gini_awal=_desimal(awal.gini_pembuat),
        tak_tampil_awal=str(awal.pembuat_tak_tampil),
        maks_awal=str(max(tayangan_per_pembuat(ds, umpan[SKEMA_AWAL]).values())),
        strip=_strip(ds, umpan[SKEMA_AWAL]),
        tabel_utama=_tabel_utama(hasil),
        berbobot_suka=_persen(hasil["suka"].porsi_berbobot["baru"]),
        berbobot_waktu=_persen(hasil["waktu_tonton"].porsi_berbobot["baru"]),
        berbobot_campuran=_persen(hasil["campuran"].porsi_berbobot["baru"]),
        berbobot_rasio=_persen(hasil["suka_rasio"].porsi_berbobot["baru"]),
        berbobot_kronologis=_persen(hasil["kronologis"].porsi_berbobot["baru"]),
        tabel_seed=_tabel_seed(seed_banyak),
        tabel_sapuan=_tabel_sapuan(sapuan),
        galeri=_galeri(),
    )


def main(keluaran: Path = Path("_site"), docs: Path = Path("docs")) -> None:
    (keluaran / "docs").mkdir(parents=True, exist_ok=True)
    for nama in (*GAMBAR, BERKAS_BUKTI.name):
        shutil.copyfile(docs / nama, keluaran / "docs" / nama)
    (keluaran / "index.html").write_text(
        bangun_html(docs / BERKAS_BUKTI.name), encoding="utf-8", newline="\n"
    )
    print(f"situs ditulis ke {keluaran}/")


if __name__ == "__main__":
    main()
