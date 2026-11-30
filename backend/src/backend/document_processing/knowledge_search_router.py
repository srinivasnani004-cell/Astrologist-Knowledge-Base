
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from backend.api_auth import (
    require_gopi_api_key,
    require_internal_api_key,
)
from backend.document_processing.embedding_service import (
    generate_embeddings,
)
from backend.document_processing.retrieval_service import (
    retrieve_relevant_chunks,
)


router = APIRouter(
    prefix="/api/v1/knowledge",
    tags=["Knowledge Search"],
)


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    domain: str = Field(default="astrology")
    match_threshold: float = Field(default=0.30, ge=0, le=1)
    match_count: int = Field(default=5, ge=1, le=20)

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Query cannot be empty.")

        return value

    @field_validator("domain")
    @classmethod
    def validate_domain(cls, value: str) -> str:
        value = value.strip().lower()

        if value not in {"astrology", "restaurant"}:
            raise ValueError(
                "Domain must be astrology or restaurant."
            )

        return value


def perform_knowledge_search(request: KnowledgeSearchRequest):
    try:
        embeddings = generate_embeddings([request.query])

        if not embeddings:
            raise HTTPException(
                status_code=500,
                detail="Failed to generate query embedding.",
            )

        chunks = retrieve_relevant_chunks(
            query_embedding=embeddings[0],
            match_threshold=request.match_threshold,
            match_count=request.match_count,
            domain_filter=request.domain,
        )

        return {
            "query": request.query,
            "domain": request.domain,
            "results_count": len(chunks),
            "results": chunks,
        }

    except HTTPException:
        raise

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception as exc:
        print("Knowledge search error:", str(exc))

        raise HTTPException(
            status_code=500,
            detail="Knowledge search failed.",
        )


@router.post("/search")
def search_internal_knowledge(
    request: KnowledgeSearchRequest,
    authenticated: bool = Depends(require_internal_api_key),
):
    """Internal authenticated search for astrology or restaurant knowledge."""

    return perform_knowledge_search(request)


@router.post("/restaurant/search")
def search_restaurant_knowledge(
    request: KnowledgeSearchRequest,
    authenticated: bool = Depends(require_gopi_api_key),
):
    """External authenticated search restricted to restaurant knowledge."""

    if request.domain != "restaurant":
        raise HTTPException(
            status_code=403,
            detail="This API key can access restaurant knowledge only.",
        )

    return perform_knowledge_search(request)
