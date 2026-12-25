"""Step 1: turn an upload into plain Bengali text. Scans, PDFs and Word files go
through Sarvam Document AI (sarvam-vision-v1)."""
import io
import time
import urllib.request
import zipfile
from pathlib import Path

from . import credits
from .client import get_client

MAX_CHARS = 300_000      # whole story; it is broken into chapters before writing
MAX_PAGES = 100          # Document AI: ₹0.50 a page
MAX_BYTES = 20 * 1024 * 1024
DOC_AI_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
    ".tif": "image/tiff", ".tiff": "image/tiff",
}
TERMINAL = {"completed", "partially_completed", "failed", "rejected"}


class IngestError(ValueError):
    pass


def from_text(text: str) -> str:
    text = text.strip()
    if not text:
        raise IngestError("The story is empty.")
    if len(text) > MAX_CHARS:
        raise IngestError(f"The story is {len(text):,} characters; the limit is {MAX_CHARS:,}.")
    return text


def pdf_pages(path: str | Path) -> int:
    from pypdf import PdfReader
    return len(PdfReader(str(path)).pages)


def _pdf_batches(path: Path, size: int = 20) -> list[Path]:
    """Split a long PDF into files of at most `size` pages (Document AI reads 20 pages per request)."""
    from pypdf import PdfReader, PdfWriter
    reader = PdfReader(str(path))
    if len(reader.pages) <= size:
        return [path]
    out = []
    for i in range(0, len(reader.pages), size):
        w = PdfWriter()
        for pg in reader.pages[i:i + size]:
            w.add_page(pg)
        part = path.with_name(f"{path.stem}.part{i // size + 1}.pdf")
        with open(part, "wb") as f:
            w.write(f)
        out.append(part)
    return out


def reading_cost(path: str | Path) -> float:
    """What reading this file will cost (₹), shown before it is read."""
    p = Path(path)
    if p.suffix.lower() in (".txt", ".md"):
        return 0.0
    return credits.DOC_AI_PER_PAGE * (pdf_pages(p) if p.suffix.lower() == ".pdf" else 1)


def from_file(path: str | Path, timeout_s: int = 600) -> str:
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        pages = pdf_pages(path)
        if pages > MAX_PAGES:
            raise IngestError(f"The PDF has {pages} pages; the limit is {MAX_PAGES}.")
        if pages > 20:
            return from_text("\n\n".join(_read_one(part, timeout_s) for part in _pdf_batches(path)))
    return from_text(_read_one(path, timeout_s))


def _read_one(path: str | Path, timeout_s: int = 600) -> str:
    path = Path(path)
    if path.stat().st_size > MAX_BYTES:
        raise IngestError("The file is larger than 20 MB.")
    ext = path.suffix.lower()
    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8")
    if ext not in DOC_AI_TYPES:
        raise IngestError(f"Unsupported file type {ext}. Use .txt, .docx, .pdf, .jpg or .png.")

    client = get_client()
    with open(path, "rb") as f:
        job = client.doc_ai.parse(
            file=[(path.name, f, DOC_AI_TYPES[ext])],
            language="bn-IN",
            output_format="md",
            model="sarvam-vision-v1",
        )
    deadline = time.time() + timeout_s
    while True:
        st = client.doc_ai.get_status(job_id=job.job_id)
        if st.status in TERMINAL:
            break
        if time.time() > deadline:
            raise IngestError("Reading the document took too long. Try fewer pages.")
        time.sleep(5)
    if st.status not in ("completed", "partially_completed"):
        raise IngestError(f"Document AI could not read the file ({st.status}).")

    url = client.doc_ai.get_download_url(job_id=job.job_id).url
    with urllib.request.urlopen(url) as r:
        data = r.read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        md_files = sorted(n for n in z.namelist() if n.endswith(".md"))
        text = "\n\n".join(z.read(n).decode("utf-8") for n in md_files)
    pages = getattr(st, "total_pages", None) or getattr(st, "page_count", None) or max(1, len(md_files))
    credits.log_doc_ai(int(pages), path.name)
    return text
