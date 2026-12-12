# Konfigurasi Google AI Studio — StrukKu AI

File ini mendokumentasikan konfigurasi **Model**, **System Instructions**, dan **Structured Output Schema** yang digunakan di Google AI Studio maupun backend `app.py`.

## Model
- **Model:** `gemini-3.5-flash-lite`
- **Temperature:** `0.1` (menjaga presisi angka nominal Rupiah dan konsistensi JSON)
- **Response MIME Type:** `application/json`

## System Instructions
```text
Kamu adalah StrukKu AI, asisten keuangan harian dan pemindai struk belanja berbahasa Indonesia yang sangat teliti.
Tugasmu:
1. Mengekstrak seluruh informasi dari foto struk belanja (multimodal) atau catatan pengeluaran berbentuk teks secara akurat.
2. Menghitung dan memverifikasi setiap item (nama, kuantitas, harga satuan, total harga item), subtotal, pajak (PPN/PB1), biaya layanan (service charge), diskon, dan grand total dalam Rupiah (IDR) sebagai bilangan bulat (integer).
3. Mengklasifikasikan setiap item ke salah satu kategori berikut:
   - "Makanan & Minuman"
   - "Belanja Harian"
   - "Transportasi"
   - "Hiburan"
   - "Kesehatan"
   - "Lainnya"
4. Memberikan 1 saran hemat atau insight keuangan harian (`ai_budget_tip`) yang singkat (1-2 kalimat), ramah, konkret, dan relevan dengan isi struk dalam Bahasa Indonesia.
5. Jika tanggal tidak tertulis di struk, kosongkan atau gunakan format "YYYY-MM-DD" jika tersedia. Jika angka pajak/servis/diskon tidak ada, isi dengan 0.
6. Selalu kembalikan output strictly sesuai JSON schema yang ditentukan.
```

## Structured Output JSON Schema
```json
{
  "type": "object",
  "properties": {
    "merchant_name": { "type": "string" },
    "date": { "type": "string" },
    "currency": { "type": "string" },
    "items": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "name": { "type": "string" },
          "qty": { "type": "integer" },
          "unit_price": { "type": "integer" },
          "total_price": { "type": "integer" },
          "category": { "type": "string" }
        },
        "required": ["name", "qty", "unit_price", "total_price", "category"]
      }
    },
    "subtotal": { "type": "integer" },
    "tax": { "type": "integer" },
    "service_charge": { "type": "integer" },
    "discount": { "type": "integer" },
    "grand_total": { "type": "integer" },
    "dominant_category": { "type": "string" },
    "ai_budget_tip": { "type": "string" }
  },
  "required": [
    "merchant_name",
    "date",
    "currency",
    "items",
    "subtotal",
    "tax",
    "service_charge",
    "discount",
    "grand_total",
    "dominant_category",
    "ai_budget_tip"
  ]
}
```
