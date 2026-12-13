# Type presets — delapan register, bukan katalog terkunci

Delapan titik awal untuk memilih tipografi dari **topik**, bukan dari kebiasaan.
Tidak ada font yang terpasang di mesin: setiap keluarga diunduh dari Google Fonts
ke `assets/fonts/` proyek dan dirujuk lewat path (`RENDER.md` §1). Tabel ini
menyebut keluarga yang sudah terbukti; memakai keluarga lain yang lebih cocok
dengan topik **selalu sah** — sebutkan alasannya di satu kalimat.

Kenapa tabel, bukan tiga kolom bebas: scaffold yang mengirim satu pasangan
(Inter + JetBrains Mono) menghasilkan pasangan itu di semua topik, karena jalur
termurah adalah mempertahankan default. Daftar pilihan tidak mengubah perilaku;
pilihan yang harus diambil dengan alasanlah yang mengubah.

## Cara memakai

1. Baca register topiknya lebih dulu (berita? sejarah? angka? sistem?).
2. Pilih satu baris, lalu ambil tiga peran: **display** (judul/angka), **meta**
   (label, satuan, kredit), **accent** (tulisan tangan/sorotan) — accent opsional.
3. Periksa `capRatio` sebelum mengunci ukuran: ukuran font yang mencapai cap
   height yang diminta berbeda per keluarga (aturan 4% / 2,5% dari sisi pendek
   ada di `GUIDE.md` §2). `size = target_cap_px / capRatio`.
4. Sebutkan preset + alasannya di pesan penyerahan. Satu video satu register.

## Delapan register

| Preset | Cocok untuk | Display | Meta | Accent | capRatio (D / M / A) |
|---|---|---|---|---|---|
| `playful-rounded` | topik ringan: makanan, kebiasaan, anak, sains sehari-hari | Fredoka 600 | JetBrains Mono 500 | Caveat 700 | 0,71 / 0,73 / 0,66 |
| `playful-bold` | energik tapi hangat: fitness, produktivitas, how-to | Baloo Two 700 | Nunito 700 | Patrick Hand 400 | 0,69 / 0,71 / 0,68 |
| `poster-display` | budaya, musik, opini — judul adalah desainnya | Shrikhand 400 | Poppins 600 | Caveat 700 | 0,70 / 0,70 / 0,66 |
| `editorial` | esai, sejarah, analisis — suaranya tertulis | Fraunces 700 | JetBrains Mono 500 | Caveat 700 | 0,70 / 0,73 / 0,66 |
| `archival` | finansial, hukum, dokumen, arsip | Libre Caslon Text 700 | Space Mono 700 | Kalam 700 | 0,68 / 0,71 / 0,68 |
| `kinetic-impact` | statistik, rekor, hook, olahraga — angkanya argumen | Anton 400 | JetBrains Mono 500 | Caveat 700 | 0,73 / 0,73 / 0,66 |
| `technical` | sistem, kode, data, infrastruktur | Space Grotesk 700 | IBM Plex Mono 500 | Kalam 700 | 0,72 / 0,72 / 0,68 |
| `handwritten` | orang pertama, diary, reflektif | Caveat 700 | Nunito 600 | Indie Flower 400 | 0,66 / 0,71 / 0,68 |

## Batas kebebasan

Yang tidak boleh dilanggar bukan nama keluarganya, melainkan tiga hal:

- **Cap height**, bukan ukuran font: 4% (primer) dan 2,5% (pendukung) dari sisi
  pendek frame.
- **Tiga peran tidak boleh dipegang satu keluarga** kecuali memang dirancang
  begitu (mis. satu grotesk dengan tiga bobot) — dan itu keputusan yang
  disebutkan, bukan kelalaian.
- **Font asli lewat kode**, tidak pernah teks yang digambar oleh image generator.
