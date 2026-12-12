# Materi Pengumpulan DevFest 2026 Hackathon — StrukKu AI

Gunakan teks di bawah ini untuk mengisi formulir submission DevFest 2026 Hackathon (sesuaikan tautan URL setelah deploy dan upload video).

## Judul Proyek
**StrukKu AI: Pemindai Struk, Split Bill Proporsional & Asisten Keuangan Harian**

## Problem Statement
Mencatat pengeluaran harian dan membagi tagihan (*split bill*) setelah makan bersama adalah rutinitas sehari-hari mahasiswa, pekerja muda, dan keluarga yang sering menyita waktu. Memasukkan item struk satu per satu secara manual ke aplikasi pencatat keuangan terasa melelahkan sehingga banyak orang akhirnya berhenti mencatat pengeluaran. Di sisi lain, saat patungan dengan teman, menghitung proporsi pajak (PPN/PB1), biaya layanan (*service charge*), dan diskon secara manual sering memicu salah hitung.

## Solution & Features
**StrukKu AI** memanfaatkan kemampuan multimodal, *system instructions*, dan *structured outputs* dari **Gemini 3.5 Flash-Lite (Google AI Studio)** serta di-hosting secara publik di **Google Cloud Run** tanpa login atau paywall. Pengguna cukup mengunggah foto struk (atau mengetik pengeluaran dalam bahasa sehari-hari), lalu aplikasi otomatis mengekstrak setiap item dan mengubahnya menjadi data siap pakai:
1. **Multimodal Receipt Extraction:** Membaca foto struk belanja secara akurat hingga rincian item, pajak, *service charge*, dan diskon dalam hitungan detik.
2. **Proportional Split Bill & Salin WhatsApp:** Cukup klik nama pemesan pada tiap menu (termasuk menu *sharing*), pajak dan biaya layanan dihitung proporsional otomatis, lalu ringkasan tagihan bisa langsung disalin ke grup WhatsApp.
3. **Catat Teks Alami & Insight Hemat AI:** Mendukung input teks bebas sekaligus memberikan saran penghematan harian yang kontekstual.
4. **Dashboard Pengeluaran Harian (Zero-Friction):** Menyimpan riwayat pengeluaran secara lokal di browser dengan grafik kategori dan fitur ekspor CSV, dilengkapi 3 **Struk Sampel 1-Klik** agar dewan juri dapat langsung menguji aplikasi tanpa perlu menyiapkan file sendiri.

---

## Skrip Video Demonstrasi (Maksimal 2 Menit — Live Screen Recording)

> **Tips Rekam:** Rekam layar browser langsung di URL Cloud Run (`https://strukku-ai-xxxx.run.app`). Hindari slide PowerPoint; biarkan aplikasi aktif di layar sejak detik pertama.

- **[0:00 – 0:20] Perkenalan Masalah (20 detik)**
  "Halo juri DevFest 2026! Pernah malas mencatat pengeluaran harian karena ribet ketik struk satu per satu, atau pusing menghitung split bill gara-gara ada PB1, service charge, dan diskon? Perkenalkan **StrukKu AI**, asisten keuangan harian berbasis Google AI Studio dan Google Cloud Run yang bisa langsung dipakai tanpa login."

- **[0:20 – 0:55] Live Demo 1 — Scan Struk Multimodal & Structured Output (35 detik)**
  *(Klik tombol sampel "Kafe & Nongkrong" atau unggah foto struk)*
  "Di sini saya langsung klik salah satu struk sampel kafe. Gambar struk dikirim ke Gemini 3.5 Flash-Lite dengan System Instructions dan Structured Outputs. Dalam beberapa detik, seluruh item, harga, PB1 10%, service charge, hingga kategori dan insight hemat harian langsung terekstrak rapi. Di tab JSON Output, kita juga bisa melihat struktur datanya konsisten 100%."

- **[0:55 – 1:25] Live Demo 2 — Split Bill Proporsional & Salin WhatsApp (30 detik)**
  *(Pindah ke tab "Split Bill", klik beberapa nama peserta pada item, lalu klik "Salin ke WhatsApp")*
  "Sekarang kita masuk ke tab Split Bill. Cukup klik siapa memesan menu apa—bahkan bisa lebih dari satu orang untuk menu sharing. Pajak dan service charge otomatis dibagi secara proporsional. Tinggal klik 'Salin ke WhatsApp' dan rincian patungan siap dikirim ke grup."

- **[1:25 – 1:45] Live Demo 3 — Catatan Harian, Grafik & Input Teks Cepat (20 detik)**
  *(Klik "+ Simpan ke Catatan Harian", scroll ke grafik donat, tunjukkan tab "Catat Teks Cepat")*
  "Transaksi bisa langsung disimpan ke Dashboard Keuangan Harian untuk melihat grafik pengeluaran per kategori dan ekspor CSV. Jika tidak ada struk fisik, pengguna juga bisa mengetik pengeluaran dengan bahasa alami di tab Catat Teks Cepat."

- **[1:45 – 2:00] Dampak & Penutup (15 detik)**
  "Dengan memanfaatkan Gemini AI Studio dan Google Cloud Run, StrukKu AI memangkas waktu pencatatan keuangan dan split bill dari beberapa menit menjadi hitungan detik. Aplikasi ini sudah aktif dan bisa langsung dicoba melalui tautan Cloud Run kami. Terima kasih!"
