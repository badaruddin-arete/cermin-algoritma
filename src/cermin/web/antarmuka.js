// Penghubung kendali dengan perhitungan. Tanpa skrip ini halaman tetap utuh.
(function () {
  "use strict";

  const data = JSON.parse(document.getElementById("data-simulasi").textContent);
  const kelompok = ["besar", "menengah", "baru"];
  const tombol = [...document.querySelectorAll("button[data-skema]")];
  const geser = ["kesamaan", "suka", "kebaruan"].map((n) => ({
    masuk: document.getElementById("w-" + n),
    keluar: document.getElementById("o-" + n),
  }));
  const batang = [...document.querySelectorAll("#strip rect")];
  const angka = (x, d) => x.toFixed(d).replace(".", ",");
  let skema = "campuran";

  const bobot = () => geser.map((g) => g.masuk.value / 100);

  function tampilkan() {
    const w = bobot();
    geser.forEach((g, i) => { g.keluar.textContent = angka(w[i], 2); });
    const hasil = globalThis.CerminInti.hitung(data, skema, w);

    tombol.forEach((t) => {
      const aktif = t.dataset.skema === skema;
      t.setAttribute("aria-pressed", String(aktif));
      if (aktif) document.getElementById("deskripsi-skema").textContent = t.dataset.deskripsi;
    });
    document.getElementById("nama-skema").textContent = skema;
    document.getElementById("gini").textContent = angka(hasil.gini, 2);
    document.getElementById("tak-tampil").textContent = hasil.takTampil;

    kelompok.forEach((k, i) => {
      document.querySelector('[data-porsi="' + k + '"]').textContent = angka(hasil.porsi[i] * 100, 1) + "%";
      const ruas = document.querySelector('#porsi-batang [data-kelompok="' + k + '"]');
      ruas.style.flexGrow = hasil.porsi[i];
      ruas.hidden = hasil.porsi[i] === 0;
    });

    const maks = Math.max(...hasil.perPembuat);
    document.getElementById("maks").textContent = maks;
    batang.forEach((r, i) => {
      const n = hasil.perPembuat[i];
      const tinggi = n ? (n / maks) * 170 : 5;
      r.setAttribute("y", 178 - tinggi);
      r.setAttribute("height", tinggi);
      r.setAttribute("class", n ? "isi-" + r.dataset.kelompok : "nihil");
      r.querySelector("title").textContent = r.dataset.id + ": " + n + " tayangan";
    });
  }

  tombol.forEach((t) => t.addEventListener("click", () => {
    skema = t.dataset.skema;
    if (skema === "campuran") geser.forEach((g) => { g.masuk.value = g.masuk.defaultValue; });
    tampilkan();
  }));
  geser.forEach((g) => g.masuk.addEventListener("input", () => {
    skema = "campuran";
    tampilkan();
  }));

  document.getElementById("kendali").hidden = false;
  tampilkan();
})();
