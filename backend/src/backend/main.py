from datetime import date, datetime, time
import re

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.supabase_client import supabase
from backend.chat import router as chat_router
from backend.document_processing.document_router import router as document_router


app = FastAPI(
    title="Astrologist Knowledge Base API",
    description="Backend API for the Astrologist Knowledge Base project",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register AI Chat API
app.include_router(chat_router)

# Register PDF Document Upload API
app.include_router(document_router)


class AppointmentBooking(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_name: str = Field(min_length=1, max_length=150)
    guruji_id: int = Field(gt=0)
    service_id: int = Field(gt=0)
    customer_dob: date
    birthplace: str = Field(min_length=1, max_length=250)
    appointment_date: date
    appointment_time: time
    customer_phone: str
    customer_email: str | None = None
    notes: str | None = None

    @field_validator("customer_name", "birthplace")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty")
        return value

    @field_validator("customer_phone")
    @classmethod
    def validate_mobile_number(cls, value: str) -> str:
        value = value.strip()
        if not re.fullmatch(r"[0-9]{10}", value):
            raise ValueError(
                "Mobile number must contain exactly 10 digits"
            )
        return value

    @field_validator("customer_email")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            return value or None
        return None

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            return value or None
        return None

    @field_validator("customer_dob")
    @classmethod
    def validate_dob(cls, value: date) -> date:
        if value >= datetime.now().date():
            raise ValueError("Date of birth must be in the past")
        return value


@app.get("/")
def home():
    return {
        "message": "Astrologist Knowledge Base API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/api/v1/gurujis")
def get_all_gurujis():
    try:
        result = (
            supabase.table("guruji_profile")
            .select("*")
            .order("id")
            .execute()
        )
        return result.data

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch Guruji profiles",
        )


@app.get("/api/v1/services")
def get_services():
    try:
        result = (
            supabase.table("services")
            .select("*")
            .order("id")
            .execute()
        )
        return result.data

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch services",
        )


@app.get("/api/v1/working-hours")
def get_working_hours():
    try:
        result = (
            supabase.table("working_hours")
            .select("*")
            .order("id")
            .execute()
        )
        return result.data

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch working hours",
        )


@app.post("/api/v1/appointments/book")
def book_appointment(booking: AppointmentBooking):
    try:
        result = supabase.rpc(
            "create_appointment_booking",
            {
                "p_customer_name": booking.customer_name,
                "p_guruji_id": booking.guruji_id,
                "p_service_id": booking.service_id,
                "p_customer_dob": booking.customer_dob.isoformat(),
                "p_birthplace": booking.birthplace,
                "p_appointment_date": booking.appointment_date.isoformat(),
                "p_appointment_time": booking.appointment_time.isoformat(),
                "p_customer_phone": booking.customer_phone,
                "p_customer_email": booking.customer_email,
                "p_notes": booking.notes,
            },
        ).execute()

        return result.data

    except Exception as exc:
        error_message = str(exc).lower()

        booking_errors = [
            "appointment",
            "guruji",
            "service",
            "working hours",
            "mobile number",
            "date of birth",
            "birthplace",
        ]

        if any(message in error_message for message in booking_errors):
            raise HTTPException(
                status_code=409,
                detail=str(exc),
            )

        raise HTTPException(
            status_code=500,
            detail="Failed to create appointment",
        )