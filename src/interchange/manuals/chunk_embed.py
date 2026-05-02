"""PDF extraction, chunking, and Chroma persistence."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from interchange.config import CHROMA_PERSIST_DIR, GEMINI_EMBEDDING_MODEL, GOOGLE_API_KEY, MANUALS_DIR


@dataclass
class Chunk:
    text: str
    manual_id: str
    page: int
    chunk_index: int


def _chunk_text(text: str, max_chars: int = 1200, overlap: int = 150) -> list[str]:
    text = text.strip()
    if not text:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
        if start < 0:
            start = 0
    return chunks


def extract_pdf_chunks(pdf_path: Path) -> list[Chunk]:
    import fitz  # pymupdf

    manual_id = pdf_path.stem
    doc = fitz.open(pdf_path)
    out: list[Chunk] = []
    try:
        for page_idx in range(len(doc)):
            page = doc[page_idx]
            raw = page.get_text("text") or ""
            parts = _chunk_text(raw)
            for i, p in enumerate(parts):
                out.append(Chunk(text=p, manual_id=manual_id, page=page_idx + 1, chunk_index=i))
    finally:
        doc.close()
    return out


class ManualIndex:
    """Chroma-backed manual chunk store with optional Google embeddings."""

    def __init__(self, persist_dir: Path | None = None):
        try:
            import chromadb
        except ImportError as exc:
            raise ImportError(
                "chromadb is required for ManualIndex. pip install chromadb pymupdf"
            ) from exc
        self.persist_dir = Path(persist_dir or CHROMA_PERSIST_DIR)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(self.persist_dir))
        self._collection = self._client.get_or_create_collection(
            name="service_manuals",
            metadata={"hnsw:space": "cosine"},
        )

    def index_directory(self, directory: Path | None = None) -> int:
        d = Path(directory or MANUALS_DIR)
        if not d.exists():
            return 0
        pdfs = list(d.glob("*.pdf"))
        if not pdfs:
            return 0
        texts: list[str] = []
        metas: list[dict[str, Any]] = []
        ids: list[str] = []
        embed_inputs: list[str] = []

        for pdf in pdfs:
            for ch in extract_pdf_chunks(pdf):
                uid = hashlib.sha256(
                    f"{ch.manual_id}:{ch.page}:{ch.chunk_index}:{ch.text[:80]}".encode()
                ).hexdigest()[:24]
                ids.append(uid)
                texts.append(ch.text)
                embed_inputs.append(ch.text)
                metas.append(
                    {
                        "manual_id": ch.manual_id,
                        "page": ch.page,
                        "chunk_index": ch.chunk_index,
                        "source_file": str(pdf.name),
                    }
                )

        embeddings = self._embed(embed_inputs) if embed_inputs else None
        if embeddings is not None:
            self._collection.upsert(ids=ids, documents=texts, metadatas=metas, embeddings=embeddings)
        else:
            self._collection.upsert(ids=ids, documents=texts, metadatas=metas)
        return len(ids)

    def _embed(self, texts: list[str]) -> list[list[float]] | None:
        if not texts:
            return None
        if GOOGLE_API_KEY:
            try:
                from langchain_google_genai import GoogleGenerativeAIEmbeddings

                ef = GoogleGenerativeAIEmbeddings(
                    model=GEMINI_EMBEDDING_MODEL,
                    google_api_key=GOOGLE_API_KEY,
                )
                return ef.embed_documents(texts)
            except Exception:
                return None
        return None

    def query(self, query_text: str, k: int = 5) -> list[dict[str, Any]]:
        if not query_text.strip():
            return []
        kwargs: dict[str, Any] = {"query_texts": [query_text], "n_results": k}
        if GOOGLE_API_KEY:
            try:
                from langchain_google_genai import GoogleGenerativeAIEmbeddings

                ef = GoogleGenerativeAIEmbeddings(
                    model=GEMINI_EMBEDDING_MODEL,
                    google_api_key=GOOGLE_API_KEY,
                )
                qe = ef.embed_query(query_text)
                kwargs = {"query_embeddings": [qe], "n_results": k}
            except Exception:
                pass
        try:
            res = self._collection.query(**kwargs)
        except Exception:
            return []
        rows: list[dict[str, Any]] = []
        if not res["ids"] or not res["ids"][0]:
            return rows
        for i, doc_id in enumerate(res["ids"][0]):
            rows.append(
                {
                    "id": doc_id,
                    "document": (res["documents"] or [[]])[0][i],
                    "metadata": (res["metadatas"] or [[]])[0][i],
                    "distance": (res["distances"] or [[]])[0][i] if res.get("distances") else None,
                }
            )
        return rows


class NullManualIndex:
    """Fallback when optional manual-search dependencies are missing."""

    def index_directory(self, directory: Path | None = None) -> int:
        return 0

    def query(self, query_text: str, k: int = 5) -> list[dict[str, Any]]:
        return []


def index_manuals_cli() -> int:
    try:
        idx: ManualIndex | NullManualIndex = ManualIndex()
    except ImportError:
        print("Install chromadb and pymupdf to index manuals: pip install chromadb pymupdf")
        return 0
    n = idx.index_directory(MANUALS_DIR)
    print(f"Indexed {n} chunks from {MANUALS_DIR}")
    return n


def get_manual_index() -> ManualIndex | NullManualIndex:
    try:
        return ManualIndex()
    except ImportError:
        return NullManualIndex()
