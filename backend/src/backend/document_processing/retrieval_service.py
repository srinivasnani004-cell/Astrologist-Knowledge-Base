
from backend.supabase_client import supabase


EMBEDDING_DIMENSION = 384
SUPPORTED_DOMAINS = {"astrology", "restaurant"}


def retrieve_relevant_chunks(
    query_embedding: list[float],
    match_threshold: float = 0.30,
    match_count: int = 5,
    domain_filter: str = "astrology",
) -> list[dict]:
    """
    Retrieve relevant document chunks from Supabase
    using domain-based vector search.

    Supported domains:
    - astrology
    - restaurant

    Default domain is astrology to maintain compatibility
    with existing chat and booking agent functionality.
    """

    if len(query_embedding) != EMBEDDING_DIMENSION:
        raise ValueError(
            f"Query embedding must contain exactly "
            f"{EMBEDDING_DIMENSION} dimensions."
        )

    if domain_filter not in SUPPORTED_DOMAINS:
        raise ValueError(
            f"Unsupported domain: {domain_filter}. "
            f"Supported domains: {SUPPORTED_DOMAINS}"
        )

    if not 0 <= match_threshold <= 1:
        raise ValueError("Match threshold must be between 0 and 1.")

    if match_count <= 0:
        raise ValueError("Match count must be greater than zero.")

    embedding_string = (
        "[" + ",".join(
            str(float(value)) for value in query_embedding
        ) + "]"
    )

    result = supabase.rpc(
        "match_document_chunks_by_domain",
        {
            "query_embedding": embedding_string,
            "domain_filter": domain_filter,
            "match_threshold": match_threshold,
            "match_count": match_count,
        },
    ).execute()

    return result.data or []
