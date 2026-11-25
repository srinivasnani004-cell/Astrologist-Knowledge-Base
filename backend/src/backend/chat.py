
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from backend.openai_client import openai_client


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
        response = openai_client.responses.create(
            model="gpt-6-luna",
            instructions=(
                "You are the friendly AI assistant for an astrology "
                "consultation platform. Be polite and helpful. "
                "Explain astrology as traditional beliefs, not "
                "scientifically proven facts. Do not invent Guruji-specific "
                "information or claim to have access to uploaded PDF "
                "documents. The project knowledge base is not connected yet."
            ),
            input=request.message,
            max_output_tokens=500,
        )

        answer = response.output_text

        if not answer:
            raise HTTPException(
                status_code=502,
                detail="AI did not return a response",
            )

        return {"reply": answer}

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="AI service is temporarily unavailable",
        )
