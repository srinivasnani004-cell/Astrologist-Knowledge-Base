
import math

from backend.supabase_client import supabase
from backend.document_processing.embedding_service import generate_embeddings


def backfill_missing_embeddings():
    print("\n========== EMBEDDING BACKFILL STARTED ==========\n")

    # Step 1: Fetch existing chunks without embeddings
    result = (
        supabase.table("document_chunks")
        .select("id, document_id, chunk_text")
        .is_("embedding", "null")
        .execute()
    )

    missing_chunks = result.data or []

    if not missing_chunks:
        print("All chunks already have embeddings.")
        return

    print("Missing embeddings found:", len(missing_chunks))

    # Step 2: Validate chunk text
    for chunk in missing_chunks:
        if not chunk.get("chunk_text", "").strip():
            raise ValueError(
                f"Chunk ID {chunk['id']} has empty text. Stopping."
            )

    # Step 3: Generate embeddings using the existing model
    texts = [chunk["chunk_text"] for chunk in missing_chunks]
    embeddings = generate_embeddings(texts)

    if len(embeddings) != len(missing_chunks):
        raise ValueError("Embedding count does not match chunk count.")

    # Step 4: Validate and update each existing chunk
    updated_count = 0

    for chunk, embedding in zip(missing_chunks, embeddings):
        if len(embedding) != 384:
            raise ValueError(
                f"Invalid embedding dimensions for chunk {chunk['id']}."
            )

        if not all(math.isfinite(value) for value in embedding):
            raise ValueError(
                f"Invalid embedding values for chunk {chunk['id']}."
            )

        embedding_string = (
            "[" + ",".join(str(float(value)) for value in embedding) + "]"
        )

        (
            supabase.table("document_chunks")
            .update({"embedding": embedding_string})
            .eq("id", chunk["id"])
            .execute()
        )

        updated_count += 1
        print(
            f"Updated chunk ID: {chunk['id']} "
            f"(Document ID: {chunk['document_id']})"
        )

    print("\n========== BACKFILL COMPLETED ==========")
    print("Chunks updated:", updated_count)
    print("Embedding dimensions: 384")


if __name__ == "__main__":
    try:
        backfill_missing_embeddings()
    except Exception as error:
        print("\nBACKFILL FAILED:", str(error))
        raise
