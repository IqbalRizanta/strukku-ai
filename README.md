# StrukKu AI — Everyday Problem Solver with AI (DevFest 2026 Hackathon)

**StrukKu AI** adalah aplikasi web berbasis **Google AI Studio (Gemini 3.5 Flash-Lite)** dan **Google Cloud Run** yang menyelesaikan masalah sehari-hari dalam mencatat pengeluaran harian dan membagi tagihan (*split bill*) secara adil dari foto struk belanja maupun catatan teks bebas.

## Fitur Utama
- **Multimodal Receipt Scanner:** Unggah foto dari galeri, seret & lepas (*drag-and-drop*), ambil langsung via kamera HP (dengan kompresi gambar otomatis), atau gunakan 3 **Struk Sampel 1-Klik** bawaan. Gemini otomatis mengekstrak daftar item, harga satuan, pajak (PPN/PB1), *service charge*, diskon, dan total akhir.
- **Structured Outputs (JSON Schema) + Edit Koreksi:** Respons Gemini dikunci dengan skema Pydantic (`ReceiptExtraction`) dan dinormalisasi di server, dilengkapi mode **Edit Koreksi** inline jika struk fisik pudar/terlipat.
- **Split Bill Proporsional + Pecah per Unit + Salin WhatsApp:** Pilih pemesan per item (mendukung menu *sharing* dan tombol **Pecah `qty > 1` jadi satuan**), lengkap dengan indikator validasi item yang belum terbagi dan tombol salin ringkasan rapi langsung ke WhatsApp.
- **Catat Pengeluaran Bahasa Alami:** Ketik pengeluaran harian secara bebas (mis. *"kopi susu 28rb, parkir 3rb"*) untuk diubah menjadi transaksi terstruktur.
- **Dashboard Keuangan Harian (Tanpa Login):** Riwayat transaksi lokal di browser, grafik donat kategori beserta legenda persentase, dan ekspor CSV tanpa paywall atau registrasi.

## Cara Menjalankan di Lokal

Pastikan terminal Anda berada di dalam folder `strukku-ai/` (tempat `app.py` dan `Dockerfile` berada).

1. Ambil API Key dari [Google AI Studio](https://aistudio.google.com/apikey).
2. Buat virtual environment dan instal dependensi:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux/macOS/WSL:
   source .venv/bin/activate

   pip install -r requirements.txt
   ```
3. Konfigurasi `GEMINI_API_KEY` menggunakan file `.env` (otomatis dibaca oleh `app.py`):
   ```powershell
   # Salin template .env.example menjadi .env, lalu isi GEMINI_API_KEY Anda:
   Copy-Item .env.example .env
   python app.py
   ```
   *(Atau set langsung lewat environment variable terminal: `$env:GEMINI_API_KEY="AIzaSy..."` di PowerShell / `export GEMINI_API_KEY="AIzaSy..."` di bash.)*
4. Buka `http://localhost:8080`.

## Cara Deploy ke Google Cloud Run (1 Perintah)

Pastikan sudah login dengan `gcloud auth login`, memilih project dengan `gcloud config set project <PROJECT_ID>`, dan jalankan perintah berikut **dari dalam folder `strukku-ai/`**:

```bash
gcloud run deploy strukku-ai \
  --source . \
  --region asia-southeast2 \
  --allow-unauthenticated \
  --min-instances 0 \
  --max-instances 3 \
  --memory 512Mi \
  --set-env-vars GEMINI_API_KEY=MASUKKAN_API_KEY_GEMINI_ANDA
```

Setelah selesai, Cloud Run akan memberikan URL publik aktif seperti `https://strukku-ai-xxxxx-et.a.run.app` yang langsung bisa diakses dewan juri.

## Arsitektur Teknis
- **AI Model & SDK:** Google AI Studio (`gemini-3.5-flash-lite`) via `google-genai` async SDK (`client.aio`) dengan *System Instructions*, *Multimodal Vision*, dan *Structured Outputs*.
- **Backend:** Python FastAPI + Uvicorn, auto-loader `.env`, normalisasi angka respons, dan *rate limiter* per-IP ringan untuk melindungi kuota publik.
- **Frontend:** HTML5 + Tailwind CSS + Chart.js (ringan, *mobile-friendly*, tanpa tahap build rumit).
- **Hosting:** Google Cloud Run (containerized via `Dockerfile`).
