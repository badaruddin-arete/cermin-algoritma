"""Grafik perbandingan skema. Menulis berkas PNG; tidak menampilkan jendela."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .data import KELOMPOK, buat_dataset  # noqa: E402
from .metrik import Paparan  # noqa: E402
from .kepekaan import BERKAS_BUKTI, muat  # noqa: E402
from .simulasi import jalankan, jalankan_berulang  # noqa: E402
from .umpan import SKEMA  # noqa: E402

# Palet "Optik Sabak-Indigo & Kertas Graf".
KERTAS = "#F7F8FA"
GARIS = "#CBD5E1"
TINTA = "#111827"
TINTA_KEDUA = "#4B5563"
OKER = "#B45309"
KOBALT = "#1D4ED8"
TOSKA = "#0F766E"
SABAK = "#64748B"

DPI = 240
UKURAN = (9, 5.2)

WARNA = {"besar": OKER, "menengah": KOBALT, "baru": TOSKA}

# Warna menandai rumpun skema; gaya garis dan penanda membedakan anggotanya,
# sehingga identitas tidak bergantung pada warna saja.
GAYA_SKEMA = {
    "acak": (TOSKA, "-", "o"),
    "kronologis": (SABAK, "-", "s"),
    "suka": (OKER, "-", "^"),
    "suka_rasio": (KOBALT, "--", "D"),
    "waktu_tonton": (OKER, "--", "v"),
    "kesamaan": (TOSKA, "--", "P"),
    "campuran": (KOBALT, "-", "X"),
}

GAYA = {
    "figure.facecolor": KERTAS,
    "axes.facecolor": KERTAS,
    "savefig.facecolor": KERTAS,
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "text.color": TINTA,
    "axes.edgecolor": TINTA,
    "axes.linewidth": 0.8,
    "axes.labelcolor": TINTA_KEDUA,
    "axes.titlecolor": TINTA,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 14,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.grid.axis": "y",
    "axes.axisbelow": True,
    "grid.color": GARIS,
    "grid.linewidth": 0.7,
    "xtick.color": TINTA_KEDUA,
    "ytick.color": TINTA_KEDUA,
    "legend.frameon": False,
    "legend.fontsize": 9,
}


def _simpan(fig: plt.Figure, berkas: Path) -> None:
    fig.tight_layout()
    berkas.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(berkas, dpi=DPI)
    plt.close(fig)


def _legenda_bawah(ax: plt.Axes) -> None:
    """Legenda di bawah sumbu agar tidak menimpa data."""
    ax.legend(
        loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=4, handlelength=3.2,
    )


def _garis_skema(ax: plt.Axes, nama: str, x, y) -> None:
    warna, gaya, penanda = GAYA_SKEMA[nama]
    ax.plot(
        x, y, label=nama, color=warna, linestyle=gaya, linewidth=1.8,
        marker=penanda, markersize=6.5, markeredgecolor=KERTAS, markeredgewidth=0.8,
    )


def grafik_porsi(hasil: dict[str, Paparan], berkas: Path) -> None:
    """Porsi tayangan tiap kelompok per skema, dengan patokan porsi kiriman."""
    skema = list(hasil)
    with plt.rc_context(GAYA):
        fig, ax = plt.subplots(figsize=UKURAN)
        lebar = 0.27
        for j, kelompok in enumerate(KELOMPOK):
            nilai = [hasil[s].porsi_tayangan[kelompok] * 100 for s in skema]
            posisi = [i + (j - 1) * lebar for i in range(len(skema))]
            ax.bar(
                posisi, nilai, lebar, label=kelompok, color=WARNA[kelompok],
                edgecolor=KERTAS, linewidth=0.8,
            )
            patokan = next(iter(hasil.values())).porsi_kiriman[kelompok] * 100
            ax.hlines(
                patokan, -0.5, len(skema) - 0.5, color=WARNA[kelompok],
                linestyles=(0, (2, 3)), linewidth=1.1,
            )
        ax.set_xticks(range(len(skema)), skema)
        ax.set_xlim(-0.55, len(skema) - 0.45)
        ax.set_ylim(0, 105)
        ax.set_ylabel("porsi tayangan (%)")
        ax.set_title("Porsi tayangan per kelompok pembuat, mutu kiriman setara", pad=34)
        ax.legend(
            loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncol=3,
            title=None,
        )
        ax.text(
            1.0, 1.035, "garis putus-putus: porsi kiriman kelompok",
            transform=ax.transAxes, ha="right", va="bottom",
            fontsize=9, color=TINTA_KEDUA,
        )
        _simpan(fig, berkas)


def grafik_putaran(hasil: dict[str, list[Paparan]], berkas: Path) -> None:
    """Gini antarpembuat dari putaran ke putaran, satu garis per skema."""
    with plt.rc_context(GAYA):
        fig, ax = plt.subplots(figsize=UKURAN)
        for skema, daftar in hasil.items():
            x = range(1, len(daftar) + 1)
            _garis_skema(ax, skema, x, [p.gini_pembuat for p in daftar])
        ax.set_xlabel("putaran umpan balik")
        ax.set_ylabel("indeks Gini tayangan antarpembuat")
        ax.set_ylim(0, 1)
        ax.set_xticks(range(1, len(next(iter(hasil.values()))) + 1))
        ax.set_title("Ketimpangan paparan dari putaran ke putaran")
        _legenda_bawah(ax)
        _simpan(fig, berkas)


def grafik_kepekaan(sapuan: dict[str, dict[str, dict]], berkas: Path) -> None:
    """Porsi tayangan pembuat baru menurut koefisien penonton awal (dari docs/kepekaan.json)."""
    koefisien = sorted(sapuan, key=float)
    with plt.rc_context(GAYA):
        fig, ax = plt.subplots(figsize=UKURAN)
        for nama in SKEMA:
            y = [sapuan[k][nama]["porsi_baru"]["rata"] * 100 for k in koefisien]
            _garis_skema(ax, nama, [float(k) for k in koefisien], y)
        ax.set_xlabel("koefisien penonton awal per pengikut (0 = semua kiriman mulai sama)")
        ax.set_ylabel("porsi tayangan pembuat baru (%)")
        ax.set_ylim(-1.5, 45)
        ax.set_title("Pengaruh keunggulan awal terhadap porsi pembuat baru")
        _legenda_bawah(ax)
        _simpan(fig, berkas)


def grafik_seed(seed_banyak: dict[str, dict], berkas: Path) -> None:
    """Rentang porsi tayangan pembuat baru pada banyak seed (dari docs/kepekaan.json)."""
    with plt.rc_context(GAYA):
        fig, ax = plt.subplots(figsize=UKURAN)
        for i, nama in enumerate(SKEMA):
            warna, _, penanda = GAYA_SKEMA[nama]
            r = seed_banyak[nama]["porsi_baru"]
            ax.vlines(i, r["minimum"] * 100, r["maksimum"] * 100, color=warna, linewidth=2.5)
            ax.plot(
                i, r["rata"] * 100, penanda, color=warna, markersize=9,
                markeredgecolor=KERTAS, markeredgewidth=1,
            )
            ax.annotate(
                f"{r['rata'] * 100:.1f}".replace(".", ","),
                (i, r["rata"] * 100), xytext=(9, 0), textcoords="offset points",
                va="center", fontsize=9, color=TINTA,
            )
        ax.set_xticks(range(len(SKEMA)), list(SKEMA))
        ax.set_xlim(-0.5, len(SKEMA) - 0.4)
        ax.set_ylim(-2, 60)
        ax.set_ylabel("porsi tayangan pembuat baru (%)")
        ax.set_title("Porsi pembuat baru pada 50 seed: rata-rata dan rentang")
        _simpan(fig, berkas)


def main(keluaran: Path = Path("docs")) -> None:
    ds = buat_dataset()
    grafik_porsi(jalankan(ds), keluaran / "porsi-tayangan.png")
    grafik_putaran(jalankan_berulang(ds), keluaran / "gini-per-putaran.png")
    if BERKAS_BUKTI.exists():
        seed_banyak, sapuan = muat()
        grafik_kepekaan(sapuan, keluaran / "kepekaan-koefisien.png")
        grafik_seed(seed_banyak, keluaran / "rentang-seed.png")
    else:
        print(f"{BERKAS_BUKTI} belum ada; jalankan `python -m cermin.kepekaan` dulu untuk dua grafik lainnya")
    print(f"grafik ditulis ke {keluaran}/")


if __name__ == "__main__":
    main()
