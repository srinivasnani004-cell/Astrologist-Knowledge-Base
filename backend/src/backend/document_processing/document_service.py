
from math import isfinite

from backend.supabase_client import supabase


EMBEDDING_DIMENSION = 384
BATCH_SIZE = 100

SUPPORTED_DOMAINS = {"astrology", "restaurant"}
SUPPORTED_FILE_TYPES = {"PDF", "JSON"}


def _format_embedding(embedding: list[float]) -> str:
    """
    Convert an embedding into pgvector-compatible string format.
    Example: [0.12345678,0.23456789,...]
    """
    if len(embedding) != EMBEDDING_DIMENSION:
        raise ValueError(
            f"Expected {EMBEDDING_DIMENSION} embedding dimensions, "
            f"received {len(embedding)}."
        )

    values = [float(value) for value in embedding]

    if not all(isfinite(value) for value in values):
        raise ValueError("Embedding contains invalid numeric values.")

    return "[" + ",".join(f"{value:.8f}" for value in values) + "]"


def save_processed_document(
    document_name: str,
    file_path: str,
    chunks: list[str],
    embeddings: list[list[float]],
    domain: str = "astrology",
    file_type: str = "PDF",
) -> int:
    """
    Save document metadata, text chunks, and embeddings
    into Supabase.

    Supported domains:
    - astrology
    - restaurant

    Supported file types:
    - PDF
    - JSON

    Defaults preserve existing Astrology PDF upload behavior.

    Returns the newly created document ID.
    """

    document_name = document_name.strip()
    domain = domain.strip().lower()
    file_type = file_type.strip().upper()

    if not document_name:
        raise ValueError("Document name cannot be empty.")

    if domain not in SUPPORTED_DOMAINS:
        raise ValueError(
            f"Unsupported domain: {domain}. "
            f"Supported domains: {SUPPORTED_DOMAINS}"
        )

    if file_type not in SUPPORTED_FILE_TYPES:
        raise ValueError(
            f"Unsupported file type: {file_type}. "
            f"Supported file types: {SUPPORTED_FILE_TYPES}"
        )

    if not chunks:
        raise ValueError("No text chunks available to save.")

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Number of chunks and embeddings must be equal."
        )

    if any(not chunk.strip() for chunk in chunks):
        raise ValueError("Chunks cannot contain empty text.")

    document_id = None

    try:
        # Step 1: Insert document metadata with its domain.
        document_result = (
            supabase.table("knowledge_documents")
            .insert({
                "document_name": document_name,
                "file_path": file_path,
                "file_type": file_type,
                "domain": domain,
                "processing_status": "processing",
            })
            .execute()
        )

        if not document_result.data:
            raise RuntimeError("Failed to create document record.")

        document_id = document_result.data[0]["id"]

        # Step 2: Prepare chunks and embeddings.
        chunk_records = []

        for index, (chunk, embedding) in enumerate(
            zip(chunks, embeddings),
            start=1,
        ):
            chunk_records.append({
                "document_id": document_id,
                "chunk_text": chunk,
                "chunk_number": index,
                "embedding": _format_embedding(embedding),
            })

        # Step 3: Insert chunks in batches.
        for start in range(0, len(chunk_records), BATCH_SIZE):
            batch = chunk_records[start:start + BATCH_SIZE]

            supabase.table("document_chunks").insert(
                batch
            ).execute()

        # Step 4: Mark document as completed.
        supabase.table("knowledge_documents").update({
            "processing_status": "completed"
        }).eq("id", document_id).execute()

        return document_id

    except Exception:
        # Clean up partially inserted chunks for this document.
        if document_id is not None:
            try:
                supabase.table("document_chunks").delete().eq(
                    "document_id", document_id
                ).execute()
            except Exception:
                pass

            try:
                supabase.table("knowledge_documents").update({
                    "processing_status": "failed"
                }).eq("id", document_id).execute()
            except Exception:
                pass

        raise
