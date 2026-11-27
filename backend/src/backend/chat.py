
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from backend.openai_client import openai_client
from backend.document_processing.embedding_service import generate_embeddings
from backend.document_processing.retrieval_service import retrieve_relevant_chunks


router = APIRouter(
    prefix="/api/v1",
    tags=["AI Chat"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty")

        return value


@router.post("/chat")
def chat(request: ChatRequest):
    try:
        # Step 1: Generate embedding for the user's question
        query_embedding = generate_embeddings([request.message])[0]

        # Step 2: Retrieve relevant PDF chunks from Supabase
        relevant_chunks = retrieve_relevant_chunks(
            query_embedding=query_embedding,
            match_threshold=0.30,
            match_count=5,
        )

        # Step 3: Print retrieved chunks for debugging
        print("\n========== RAG DEBUG ==========")

        for chunk in relevant_chunks:
            print("Document ID:", chunk["document_id"])
            print("Chunk ID:", chunk["id"])
            print("Similarity:", chunk["similarity"])
            print("Text:", chunk["chunk_text"][:300])
            print("-------------------------------")

        print("Total retrieved chunks:", len(relevant_chunks))
        print("========== END RAG DEBUG ==========\n")

        # Step 4: Prepare retrieved PDF context
        if relevant_chunks:
            context = "\n\n".join(
                [
                    f"Document ID: {chunk['document_id']}\n"
                    f"Content: {chunk['chunk_text']}"
                    for chunk in relevant_chunks
                ]
            )
        else:
            context = (
                "No relevant information was found in the knowledge base."
            )

        # Step 5: Generate an answer using the retrieved context
        response = openai_client.responses.create(
            model="gpt-6-luna",
            instructions=(
                "You are a friendly AI assistant for an astrology "
                "consultation platform. Answer astrology questions using "
                "the supplied knowledge base context. "
                "Treat astrology as traditional beliefs, not scientifically "
                "proven facts. Never invent information or claim that "
                "information exists in the documents when it does not. "
                "If the context does not contain the answer, clearly say "
                "that the uploaded knowledge base does not contain "
                "sufficient information."
            ),
            input=(
                f"Knowledge base context:\n{context}\n\n"
                f"User question:\n{request.message}"
            ),
            max_output_tokens=500,
        )

        answer = response.output_text

        if not answer:
            raise HTTPException(
                status_code=502,
                detail="AI did not return a response",
            )

        return {
            "reply": answer,
            "retrieved_chunks": len(relevant_chunks),
        }

    except HTTPException:
        raise

    except Exception as error:
        print("RAG ERROR:", str(error))

        raise HTTPException(
            status_code=502,
            detail=(
                "AI service or knowledge base retrieval is "
                "temporarily unavailable"
            ),
        )
