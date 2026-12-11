// Pemeringkatan dan metrik paparan, setara dengan umpan.py dan metrik.py.
(function (lingkup) {
  "use strict";

  const SERAGAM = ["kronologis", "suka", "suka_rasio", "waktu_tonton"];

  // Kolom kiriman: pembuat, topik, umur, penonton awal, suka, detik tonton.
  function penskor(data, nama, bobot) {
    const k = data.kiriman;
    const logMaks = Math.log1p(data.maksSuka);
    switch (nama) {
      case "kronologis": return (u, i) => 1.0 - k[i][2] / 72.0;
      case "suka": return (u, i) => k[i][4];
      case "suka_rasio": return (u, i) => (k[i][4] + 1) / (k[i][3] + 10);
      case "waktu_tonton": return (u, i) => k[i][5];
      case "kesamaan": return (u, i) => data.minat[u][k[i][1]];
      case "campuran": return (u, i) =>
        bobot[0] * data.minat[u][k[i][1]] / 0.5
        + bobot[1] * Math.log1p(k[i][4]) / logMaks
        + bobot[2] * (1.0 - k[i][2] / 72.0);
      default: throw new Error("skema tidak dikenal: " + nama);
    }
  }

  // Nomor kiriman dengan skor tertinggi; seri dimenangkan nomor yang lebih kecil.
  function teratas(data, skor, u) {
    const n = data.jumlahUmpan;
    const nilai = [];
    const nomor = [];
    for (let i = 0; i < data.kiriman.length; i++) {
      const s = skor(u, i);
      if (nilai.length === n && !(s > nilai[n - 1])) continue;
      let j = nilai.length;
      while (j > 0 && s > nilai[j - 1]) j--;
      nilai.splice(j, 0, s);
      nomor.splice(j, 0, i);
      if (nilai.length > n) { nilai.pop(); nomor.pop(); }
    }
    return nomor;
  }

  function susunUmpan(data, nama, bobot) {
    if (nama === "acak") return data.acak;
    const skor = penskor(data, nama, bobot);
    if (SERAGAM.includes(nama)) {
      const sama = teratas(data, skor, 0);
      return data.minat.map(() => sama);
    }
    return data.minat.map((_, u) => teratas(data, skor, u));
  }

  function gini(nilai) {
    const urut = nilai.slice().sort((a, b) => a - b);
    const total = urut.reduce((a, b) => a + b, 0);
    if (total === 0) return 0;
    const n = urut.length;
    const berbobot = urut.reduce((a, v, i) => a + (i + 1) * v, 0);
    return (2 * berbobot) / (n * total) - (n + 1) / n;
  }

  function hitung(data, nama, bobot) {
    const perPembuat = data.pembuat.map(() => 0);
    for (const daftar of susunUmpan(data, nama, bobot)) {
      for (const i of daftar) perPembuat[data.kiriman[i][0]]++;
    }
    const jumlah = [0, 0, 0];
    perPembuat.forEach((n, p) => { jumlah[data.pembuat[p]] += n; });
    const total = jumlah[0] + jumlah[1] + jumlah[2];
    return {
      perPembuat,
      porsi: jumlah.map((n) => n / total),
      gini: gini(perPembuat),
      takTampil: perPembuat.filter((n) => n === 0).length,
    };
  }

  lingkup.CerminInti = { hitung };
})(globalThis);
