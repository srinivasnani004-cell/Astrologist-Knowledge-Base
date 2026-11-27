
from backend.supabase_client import supabase


def retrieve_relevant_chunks(
    query_embedding: list[float],
    match_threshold: float = 0.30,
    match_count: int = 5,
) -> list[dict]:
    """
    Retrieve relevant PDF chunks using Supabase vector search.
    """

    if len(query_embedding) != 384:
        raise ValueError(
            "Query embedding must contain exactly 384 dimensions."
        )

    embedding_string = (
        "[" + ",".join(str(float(value)) for value in query_embedding) + "]"
    )

    result = supabase.rpc(
        "match_document_chunks",
        {
            "query_embedding": embedding_string,
            "match_threshold": match_threshold,
            "match_count": match_count,
        },
    ).execute()

    return result.data or []
