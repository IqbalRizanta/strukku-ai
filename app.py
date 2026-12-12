import os
import json
import time
from collections import deque
from typing import Dict, List
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")


def _load_local_dotenv() -> None:
    """Muat file .env lokal jika tersedia (dengan fallback tanpa dependensi)."""
    env_path = os.path.join(BASE_DIR, ".env")
    if not os.path.isfile(env_path):
        return
    try:
        from dotenv import load_dotenv

        load_dotenv(env_path)
        return
    except ImportError:
        pass

    try:
        with open(env_path, "r", encoding="utf-8") as fh:
            for raw_line in fh:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip()
                if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                    val = val[1:-1]
                if key:
                    os.environ.setdefault(key, val)
    except OSError:
        pass


_load_local_dotenv()

# ---------------------------------------------------------------------------
# Konfigurasi Aplikasi & Google AI Studio (Gemini)
# ---------------------------------------------------------------------------
app = FastAPI(
    title="StrukKu AI",
    description="Everyday Problem Solver with AI — Scan Struk, Split Bill Proporsional & Catatan Keuangan Harian",
    version="1.1.0",
)

SYSTEM_INSTRUCTION = """Kamu adalah StrukKu AI, asisten keuangan harian dan pemindai struk belanja berbahasa Indonesia yang sangat teliti.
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
6. Selalu kembalikan output strictly sesuai JSON schema yang ditentukan."""


# ---------------------------------------------------------------------------
# Structured Output Schema (Pydantic)
# ---------------------------------------------------------------------------
class ReceiptItem(BaseModel):
    name: str = Field(description="Nama item atau menu di struk")
    qty: int = Field(default=1, description="Jumlah unit item")
    unit_price: int = Field(description="Harga satuan dalam Rupiah (integer)")
    total_price: int = Field(description="Total harga item (qty * unit_price) dalam Rupiah (integer)")
    category: str = Field(
        description='Kategori item: "Makanan & Minuman", "Belanja Harian", "Transportasi", "Hiburan", "Kesehatan", atau "Lainnya"'
    )


class ReceiptExtraction(BaseModel):
    merchant_name: str = Field(description="Nama toko, kafe, restoran, atau merchant")
    date: str = Field(description="Tanggal transaksi (format YYYY-MM-DD jika ada, atau string kosong)")
    currency: str = Field(default="IDR", description="Mata uang transaksi, default IDR")
    items: List[ReceiptItem] = Field(description="Daftar seluruh item yang dibeli")
    subtotal: int = Field(description="Subtotal sebelum pajak, service charge, dan diskon")
    tax: int = Field(default=0, description="Nominal pajak (PPN/PB1) dalam Rupiah")
    service_charge: int = Field(default=0, description="Nominal biaya layanan (service charge) dalam Rupiah")
    discount: int = Field(default=0, description="Nominal diskon/potongan harga dalam Rupiah (nilai positif)")
    grand_total: int = Field(description="Total akhir yang dibayarkan dalam Rupiah")
    dominant_category: str = Field(description="Kategori pengeluaran yang paling dominan pada transaksi ini")
    ai_budget_tip: str = Field(
        description="Saran hemat atau insight keuangan harian singkat (1-2 kalimat) dalam Bahasa Indonesia"
    )


# ---------------------------------------------------------------------------
# Gemini Client Cache, Rate Limiter & Normalisasi Respons
# ---------------------------------------------------------------------------
_client_cache: Dict[str, genai.Client] = {}
_rate_buckets: Dict[str, deque] = {}
RATE_LIMIT_WINDOW_SECONDS = 60.0

EXT_TO_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".heic": "image/heic",
    ".heif": "image/heif",
}


def get_gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"


def get_gemini_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY belum dikonfigurasi di environment server. Set GEMINI_API_KEY dari Google AI Studio terlebih dahulu.",
        )
    use_vertex = api_key.startswith("AQ.") or os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    cache_key = f"{'vertex' if use_vertex else 'aistudio'}:{api_key}"
    client = _client_cache.get(cache_key)
    if client is None:
        client = genai.Client(vertexai=True, api_key=api_key) if use_vertex else genai.Client(api_key=api_key)
        _client_cache[cache_key] = client
    return client


def _get_rate_limit_max() -> int:
    try:
        val = int(os.getenv("RATE_LIMIT_PER_MINUTE", "20"))
        return val if val > 0 else 20
    except ValueError:
        return 20


def check_rate_limit(request: Request) -> None:
    """Batasi jumlah permintaan per IP per menit untuk melindungi kuota API publik."""
    limit = _get_rate_limit_max()
    forwarded = request.headers.get("x-forwarded-for", "")
    client_ip = forwarded.split(",")[0].strip() if forwarded else ""
    if not client_ip:
        client_ip = request.client.host if request.client else "unknown"

    now = time.monotonic()
    cutoff = now - RATE_LIMIT_WINDOW_SECONDS

    if len(_rate_buckets) > 500:
        stale_ips = []
        for ip_key, ts_queue in _rate_buckets.items():
            while ts_queue and ts_queue[0] < cutoff:
                ts_queue.popleft()
            if not ts_queue:
                stale_ips.append(ip_key)
        for ip_key in stale_ips:
            del _rate_buckets[ip_key]

    bucket = _rate_buckets.setdefault(client_ip, deque())
    while bucket and bucket[0] < cutoff:
        bucket.popleft()

    if len(bucket) >= limit:
        raise HTTPException(
            status_code=429,
            detail=f"Batas permintaan tercapai (maks. {limit} analisis/menit). Silakan tunggu sebentar lalu coba lagi.",
        )

    bucket.append(now)


def _to_int(value, default: int = 0) -> int:
    if value is None or value == "":
        return default
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def parse_and_normalize_receipt(response) -> dict:
    """Ambil hasil Structured Output Gemini secara aman dan pastikan konsistensi angka."""
    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, BaseModel):
        data = parsed.model_dump()
    elif isinstance(parsed, dict):
        data = dict(parsed)
    else:
        raw_text = (getattr(response, "text", None) or "").strip()
        if not raw_text:
            raise HTTPException(
                status_code=502,
                detail="Gemini tidak mengembalikan data terstruktur. Coba gunakan foto struk yang lebih jelas.",
            )
        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=502,
                detail="Respons Gemini tidak berbentuk JSON valid. Silakan coba ulangi analisis.",
            )

    if not isinstance(data, dict):
        raise HTTPException(
            status_code=502,
            detail="Format hasil ekstraksi tidak valid. Silakan coba lagi.",
        )

    normalized_items = []
    for raw_item in data.get("items") or []:
        if not isinstance(raw_item, dict):
            continue
        qty = max(1, _to_int(raw_item.get("qty"), 1))
        unit_price = abs(_to_int(raw_item.get("unit_price"), 0))
        total_price = abs(_to_int(raw_item.get("total_price"), 0))
        if total_price == 0 and unit_price > 0:
            total_price = qty * unit_price
        elif unit_price == 0 and total_price > 0:
            unit_price = round(total_price / qty)
        normalized_items.append(
            {
                "name": str(raw_item.get("name") or "Item").strip() or "Item",
                "qty": qty,
                "unit_price": unit_price,
                "total_price": total_price,
                "category": str(raw_item.get("category") or "Lainnya").strip() or "Lainnya",
            }
        )

    items_sum = sum(it["total_price"] for it in normalized_items)
    subtotal = abs(_to_int(data.get("subtotal"), 0))
    if subtotal == 0 and items_sum > 0:
        subtotal = items_sum

    tax = abs(_to_int(data.get("tax"), 0))
    service_charge = abs(_to_int(data.get("service_charge"), 0))
    discount = abs(_to_int(data.get("discount"), 0))
    grand_total = abs(_to_int(data.get("grand_total"), 0))
    if grand_total == 0 and subtotal > 0:
        grand_total = max(0, subtotal + tax + service_charge - discount)

    return {
        "merchant_name": str(data.get("merchant_name") or "Merchant Tidak Diketahui").strip()
        or "Merchant Tidak Diketahui",
        "date": str(data.get("date") or "").strip(),
        "currency": str(data.get("currency") or "IDR").strip() or "IDR",
        "items": normalized_items,
        "subtotal": subtotal,
        "tax": tax,
        "service_charge": service_charge,
        "discount": discount,
        "grand_total": grand_total,
        "dominant_category": str(data.get("dominant_category") or "Lainnya").strip() or "Lainnya",
        "ai_budget_tip": str(data.get("ai_budget_tip") or "").strip(),
    }


def _resolve_image_mime(file: UploadFile) -> str:
    content_type = (file.content_type or "").lower().strip()
    if content_type.startswith("image/"):
        return content_type
    ext = os.path.splitext((file.filename or "").lower())[1]
    if ext in EXT_TO_MIME:
        return EXT_TO_MIME[ext]
    raise HTTPException(
        status_code=400,
        detail="File harus berupa gambar (PNG, JPG, WEBP, atau HEIC).",
    )


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------
@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "model": get_gemini_model(),
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }


@app.post("/api/analyze-receipt")
async def analyze_receipt(request: Request, file: UploadFile = File(...)):
    """Analisis foto struk menggunakan Gemini Multimodal + Structured Outputs (async)."""
    check_rate_limit(request)
    mime_type = _resolve_image_mime(file)

    image_bytes = await file.read()
    if len(image_bytes) == 0:
        raise HTTPException(status_code=400, detail="File gambar kosong.")
    if len(image_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Ukuran gambar maksimal 10 MB.")

    client = get_gemini_client()

    try:
        response = await client.aio.models.generate_content(
            model=get_gemini_model(),
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                "Ekstrak semua item, pajak, service charge, diskon, dan total dari struk ini secara akurat.",
            ],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=ReceiptExtraction,
                temperature=0.1,
            ),
        )
        data = parse_and_normalize_receipt(response)
        return JSONResponse(content={"source": "gemini_vision", "data": data})
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gagal menganalisis struk dengan Gemini: {str(exc)}")


@app.post("/api/analyze-text")
async def analyze_text(request: Request, text: str = Form(...)):
    """Analisis catatan pengeluaran harian berbentuk teks bebas dengan Structured Outputs (async)."""
    check_rate_limit(request)
    cleaned = text.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Teks pengeluaran tidak boleh kosong.")

    client = get_gemini_client()

    try:
        response = await client.aio.models.generate_content(
            model=get_gemini_model(),
            contents=[
                f"Ubah catatan pengeluaran harian berikut menjadi data transaksi terstruktur:\n\n{cleaned}"
            ],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=ReceiptExtraction,
                temperature=0.1,
            ),
        )
        data = parse_and_normalize_receipt(response)
        return JSONResponse(content={"source": "gemini_text", "data": data})
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gagal menganalisis teks dengan Gemini: {str(exc)}")


# ---------------------------------------------------------------------------
# Static Frontend & Sample Receipts
# ---------------------------------------------------------------------------
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def serve_index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8080"))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
