
from datetime import date, datetime, time
import re

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from backend.supabase_client import supabase
from backend.chat import router as chat_router
from backend.booking_agent import router as booking_agent_router
from backend.document_processing.document_router import (
    router as document_router,
)
from backend.document_processing.knowledge_search_router import (
    router as knowledge_search_router,
)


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


# Register API routers
app.include_router(chat_router)
app.include_router(document_router)
app.include_router(booking_agent_router)
app.include_router(knowledge_search_router)


class AppointmentBooking(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_name: str = Field(min_length=1, max_length=150)
    guruji_id: int = Field(gt=0)

    service_id: int | None = Field(default=None, gt=0)
    custom_service_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
    )

    customer_dob: date | None = None
    birthplace: str | None = Field(default=None, max_length=250)

    appointment_date: date
    appointment_time: time

    customer_phone: str
    customer_email: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_service_selection(self):
        if self.service_id is None and not self.custom_service_name:
            raise ValueError(
                "Select a predefined service or enter a custom service name"
            )

        if self.service_id is not None and self.custom_service_name:
            raise ValueError(
                "Choose either a predefined service or a custom service, not both"
            )

        return self

    @field_validator("customer_name")
    @classmethod
    def validate_customer_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Customer name cannot be empty")

        return value

    @field_validator("custom_service_name")
    @classmethod
    def validate_custom_service_name(
        cls,
        value: str | None,
    ) -> str | None:
        if value is not None:
            value = value.strip()
            return value or None

        return None

    @field_validator("birthplace")
    @classmethod
    def clean_birthplace(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            return value or None

        return None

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
    def validate_dob(cls, value: date | None) -> date | None:
        if value is not None and value >= datetime.now().date():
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


@app.get("/api/v1/appointments/availability")
def check_appointment_availability(
    guruji_id: int = Query(gt=0),
    appointment_date: date = Query(),
    service_id: int | None = Query(default=None, gt=0),
    custom_service_name: str | None = Query(
        default=None,
        min_length=1,
        max_length=150,
    ),
):
    """
    Return available appointment start times for one Guruji and date.
    Slots are generated at 30-minute intervals.
    """

    try:
        # Validate that exactly one service selection is provided.
        if (service_id is None) == (custom_service_name is None):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Provide either service_id or custom_service_name, "
                    "but not both"
                ),
            )

        if custom_service_name is not None:
            custom_service_name = custom_service_name.strip()

            if not custom_service_name:
                raise HTTPException(
                    status_code=400,
                    detail="Custom service name cannot be empty",
                )

            service_duration = 60
            selected_service_name = custom_service_name

        else:
            service_result = (
                supabase.table("services")
                .select("id,service_name,duration_minutes")
                .eq("id", service_id)
                .execute()
            )

            if not service_result.data:
                raise HTTPException(
                    status_code=404,
                    detail="Selected service was not found",
                )

            selected_service = service_result.data[0]

            service_duration = int(
                selected_service["duration_minutes"]
            )

            selected_service_name = selected_service["service_name"]

            if service_duration <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid service duration",
                )

        # Validate Guruji.
        guruji_result = (
            supabase.table("guruji_profile")
            .select("id")
            .eq("id", guruji_id)
            .execute()
        )

        if not guruji_result.data:
            raise HTTPException(
                status_code=404,
                detail="Selected Guruji was not found",
            )

        # Past dates cannot be booked.
        today = datetime.now().date()

        if appointment_date < today:
            raise HTTPException(
                status_code=400,
                detail="Appointment date must be today or in the future",
            )

        # Find working hours for the selected weekday.
        weekday = appointment_date.strftime("%A")

        hours_result = (
            supabase.table("working_hours")
            .select("*")
            .ilike("day_of_week", weekday)
            .execute()
        )

        if not hours_result.data:
            return {
                "guruji_id": guruji_id,
                "appointment_date": appointment_date.isoformat(),
                "service_name": selected_service_name,
                "duration_minutes": service_duration,
                "available_slots": [],
                "message": "No working hours configured for this day",
            }

        working_hours = hours_result.data[0]

        if not working_hours["is_available"]:
            return {
                "guruji_id": guruji_id,
                "appointment_date": appointment_date.isoformat(),
                "service_name": selected_service_name,
                "duration_minutes": service_duration,
                "available_slots": [],
                "message": "Guruji is not available on this day",
            }

        opening_time = time.fromisoformat(
            str(working_hours["opening_time"])
        )

        closing_time = time.fromisoformat(
            str(working_hours["closing_time"])
        )

        # Fetch existing appointments for this Guruji and date.
        appointments_result = (
            supabase.table("appointments")
            .select(
                "appointment_time,service_id,"
                "custom_service_name,status"
            )
            .eq("guruji_id", guruji_id)
            .eq("appointment_date", appointment_date.isoformat())
            .execute()
        )

        # Fetch service durations to calculate existing appointment end times.
        all_services_result = (
            supabase.table("services")
            .select("id,duration_minutes")
            .execute()
        )

        duration_by_service_id = {
            int(item["id"]): int(item["duration_minutes"])
            for item in all_services_result.data
        }

        booked_intervals = []

        for appointment in appointments_result.data:
            status = (
                appointment.get("status") or ""
            ).strip().lower()

            # Cancelled and rejected appointments do not block a slot.
            if status in {"cancelled", "rejected"}:
                continue

            booked_start = time.fromisoformat(
                str(appointment["appointment_time"])
            )

            existing_service_id = appointment.get("service_id")

            if existing_service_id is None:
                booked_duration = 60
            else:
                booked_duration = duration_by_service_id.get(
                    int(existing_service_id),
                    60,
                )

            booked_start_minutes = (
                booked_start.hour * 60 + booked_start.minute
            )

            booked_end_minutes = (
                booked_start_minutes + booked_duration
            )

            booked_intervals.append(
                (booked_start_minutes, booked_end_minutes)
            )

        # Generate candidate slots every 30 minutes.
        opening_minutes = (
            opening_time.hour * 60 + opening_time.minute
        )

        closing_minutes = (
            closing_time.hour * 60 + closing_time.minute
        )

        available_slots = []
        current_minutes = opening_minutes
        slot_interval = 30

        now = datetime.now()

        while current_minutes + service_duration <= closing_minutes:
            slot_start = current_minutes
            slot_end = slot_start + service_duration

            # Do not suggest past times when the selected date is today.
            if appointment_date == today and slot_start <= (
                now.hour * 60 + now.minute
            ):
                current_minutes += slot_interval
                continue

            # Check whether appointment intervals overlap.
            has_conflict = any(
                slot_start < booked_end
                and slot_end > booked_start
                for booked_start, booked_end in booked_intervals
            )

            if not has_conflict:
                slot_hour = slot_start // 60
                slot_minute = slot_start % 60

                available_slots.append(
                    f"{slot_hour:02d}:{slot_minute:02d}"
                )

            current_minutes += slot_interval

        return {
            "guruji_id": guruji_id,
            "appointment_date": appointment_date.isoformat(),
            "service_name": selected_service_name,
            "duration_minutes": service_duration,
            "working_hours": {
                "opening_time": opening_time.strftime("%H:%M"),
                "closing_time": closing_time.strftime("%H:%M"),
            },
            "available_slots": available_slots,
            "message": (
                "Available appointment slots retrieved successfully"
                if available_slots
                else "No available slots for this date"
            ),
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("Availability check error:", str(exc))

        raise HTTPException(
            status_code=500,
            detail="Failed to check appointment availability",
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
                "p_customer_dob": (
                    booking.customer_dob.isoformat()
                    if booking.customer_dob
                    else None
                ),
                "p_birthplace": booking.birthplace,
                "p_appointment_date": booking.appointment_date.isoformat(),
                "p_appointment_time": booking.appointment_time.isoformat(),
                "p_customer_phone": booking.customer_phone,
                "p_customer_email": booking.customer_email,
                "p_notes": booking.notes,
                "p_custom_service_name": booking.custom_service_name,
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
            "custom service",
            "overlap",
            "available",
            "future",
        ]

        if any(
            message in error_message
            for message in booking_errors
        ):
            raise HTTPException(
                status_code=409,
                detail=str(exc),
            )

        raise HTTPException(
            status_code=500,
            detail="Failed to create appointment",
        )