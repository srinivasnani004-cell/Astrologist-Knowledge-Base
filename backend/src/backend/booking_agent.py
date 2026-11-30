import json
import re
from datetime import date, datetime, time

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.openai_client import openai_client
from backend.supabase_client import supabase
from backend.document_processing.embedding_service import generate_embeddings
from backend.document_processing.retrieval_service import retrieve_relevant_chunks


router = APIRouter(
    prefix="/api/v1/booking-agent",
    tags=["AI Booking Agent"],
)


class BookingAgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session: dict = Field(default_factory=dict)


def get_catalog():
    gurujis_result = (
        supabase.table("guruji_profile")
        .select("id,guruji_name")
        .order("id")
        .execute()
    )

    services_result = (
        supabase.table("services")
        .select("id,service_name,duration_minutes")
        .order("id")
        .execute()
    )

    return gurujis_result.data or [], services_result.data or []


def normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def is_skip_message(message: str) -> bool:
    value = normalize_text(message)

    skip_phrases = {
        "skip",
        "no",
        "no thanks",
        "not provided",
        "dont know",
        "do not know",
        "i dont know",
        "i do not know",
        "unknown",
        "leave it",
        "prefer not to say",
        "none",
        "na",
        "n a",
    }

    return value in skip_phrases


def extract_booking_details(message: str, session: dict, gurujis: list, services: list):
    known_details = {
        key: session.get(key)
        for key in [
            "guruji_id",
            "guruji_name",
            "service_id",
            "service_name",
            "custom_service_name",
            "appointment_date",
            "appointment_time",
            "customer_name",
            "customer_phone",
            "customer_email",
            "notes",
        ]
        if session.get(key) is not None
    }

    today = date.today().isoformat()

    prompt = f"""
You are an information extraction assistant for an astrology appointment booking system.

Today's date is {today}.

Available Gurujis:
{json.dumps(gurujis, ensure_ascii=False)}

Available predefined services:
{json.dumps(services, ensure_ascii=False)}

Existing booking conversation details:
{json.dumps(known_details, ensure_ascii=False)}

Current booking stage:
{session.get("booking_step", "starting")}

Read the customer's latest message and extract only details clearly provided
or corrected in that message.

Return ONLY valid JSON. Do not include markdown or explanations.

Required JSON structure:
{{
  "intent": "booking",
  "fields": {{
    "guruji_name": null,
    "service_name": null,
    "custom_service_name": null,
    "appointment_date": null,
    "appointment_time": null,
    "customer_name": null,
    "customer_phone": null,
    "customer_dob": null,
    "birthplace": null,
    "customer_email": null,
    "notes": null
  }}
}}

Rules:
- intent must be "booking", "question", or "other".
- If the session already contains booking details or a booking is in progress,
  treat a short answer to the assistant's latest question as booking information.
- Use "booking" when the customer wants to book, select, change, or discuss an appointment.
- Use "question" when the customer asks an astrology or general knowledge question.
- Use "other" for greetings or unrelated messages.
- For guruji_name, use the exact name from the available Guruji list when possible.
- For service_name, use the exact predefined service name when possible.
- If the customer clearly requests a service not in the predefined list,
  put its name in custom_service_name.
- Do not invent a Guruji, service, date, time, name, phone number, or other detail.
- Convert appointment dates into YYYY-MM-DD using today's date for relative dates.
- Convert appointment times into 24-hour HH:MM format.
- Convert date of birth into YYYY-MM-DD.
- If a detail is not present in the latest message, use null.
- Do not copy existing session values into fields unless the customer repeats or changes them.
- DOB, birthplace, customer_email, and notes are optional.
- When the assistant is asking for email, interpret the latest message as customer_email.
- When the assistant is asking for additional notes, interpret the latest message as notes.
- Email should be captured exactly as provided; do not invent an email address.
- Notes may be a short description of the customer's requirements. If the customer says Skip/no/none, leave the field null.
- The customer phone number must be a 10-digit Indian mobile number if provided.
- A short name such as "Ravi" may be the customer's name when the assistant asked for their name.
- A 10-digit number may be the customer's mobile number when the assistant asked for it.
"""

    response = openai_client.responses.create(
        model="gpt-6-luna",
        instructions=(
            "Extract structured appointment information accurately. "
            "Return only the requested JSON object."
        ),
        input=f"{prompt}\n\nCustomer message:\n{message}",
        max_output_tokens=400,
    )

    output = (response.output_text or "").strip()

    if output.startswith("```"):
        output = re.sub(r"^```(?:json)?", "", output).strip()
        output = re.sub(r"```$", "", output).strip()

    try:
        return json.loads(output)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=502,
            detail="The AI could not understand the booking details. Please try again.",
        )


def answer_from_knowledge_base(message: str):
    query_embedding = generate_embeddings([message])[0]

    relevant_chunks = retrieve_relevant_chunks(
        query_embedding=query_embedding,
        match_threshold=0.30,
        match_count=5,
    )

    if relevant_chunks:
        context = "\n\n".join(
            [
                f"Document ID: {chunk['document_id']}\n"
                f"Content: {chunk['chunk_text']}"
                for chunk in relevant_chunks
            ]
        )
    else:
        context = "No relevant information was found in the knowledge base."

    response = openai_client.responses.create(
        model="gpt-6-luna",
        instructions=(
            "You are a friendly astrology assistant. Answer using the supplied "
            "knowledge base context. Treat astrology as traditional beliefs, "
            "not scientifically proven facts. Do not invent information. "
            "If the context does not contain the answer, clearly say that the "
            "uploaded knowledge base does not contain sufficient information."
        ),
        input=(
            f"Knowledge base context:\n{context}\n\n"
            f"Customer question:\n{message}"
        ),
        max_output_tokens=500,
    )

    return response.output_text or (
        "Sorry, I could not prepare an answer right now."
    )


def get_available_slots(
    guruji_id: int,
    appointment_date: date,
    service_id: int | None,
    custom_service_name: str | None,
):
    if (service_id is None) == (custom_service_name is None):
        raise HTTPException(
            status_code=400,
            detail="Choose either a predefined service or a custom service.",
        )

    if custom_service_name:
        custom_service_name = custom_service_name.strip()

        if not custom_service_name:
            raise HTTPException(
                status_code=400,
                detail="Custom service name cannot be empty.",
            )

        service_duration = 60
        service_name = custom_service_name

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
                detail="Selected service was not found.",
            )

        selected_service = service_result.data[0]
        service_duration = int(selected_service["duration_minutes"])
        service_name = selected_service["service_name"]

        if service_duration <= 0:
            raise HTTPException(
                status_code=400,
                detail="Invalid service duration.",
            ) 

    guruji_result = (
        supabase.table("guruji_profile")
        .select("id")
        .eq("id", guruji_id)
        .execute()
    )

    if not guruji_result.data:
        raise HTTPException(
            status_code=404,
            detail="Selected Guruji was not found.",
        )

    today = datetime.now().date()

    if appointment_date < today:
        raise HTTPException(
            status_code=400,
            detail="Please choose today or a future date.",
        )

    weekday = appointment_date.strftime("%A")

    hours_result = (
        supabase.table("working_hours")
        .select("*")
        .ilike("day_of_week", weekday)
        .execute()
    )

    if not hours_result.data:
        return [], service_name

    working_hours = hours_result.data[0]

    if not working_hours["is_available"]:
        return [], service_name

    opening_time = time.fromisoformat(
        str(working_hours["opening_time"])
    )

    closing_time = time.fromisoformat(
        str(working_hours["closing_time"])
    )

    appointments_result = (
        supabase.table("appointments")
        .select("appointment_time,service_id,custom_service_name,status")
        .eq("guruji_id", guruji_id)
        .eq("appointment_date", appointment_date.isoformat())
        .execute()
    )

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
        status = (appointment.get("status") or "").strip().lower()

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

        start_minutes = booked_start.hour * 60 + booked_start.minute
        end_minutes = start_minutes + booked_duration

        booked_intervals.append((start_minutes, end_minutes))

    opening_minutes = opening_time.hour * 60 + opening_time.minute
    closing_minutes = closing_time.hour * 60 + closing_time.minute

    available_slots = []
    current_minutes = opening_minutes
    now = datetime.now()

    while current_minutes + service_duration <= closing_minutes:
        slot_start = current_minutes
        slot_end = slot_start + service_duration

        if appointment_date == today and slot_start <= (
            now.hour * 60 + now.minute
        ):
            current_minutes += 30
            continue

        has_conflict = any(
            slot_start < booked_end and slot_end > booked_start
            for booked_start, booked_end in booked_intervals
        )

        if not has_conflict:
            hour = slot_start // 60
            minute = slot_start % 60
            available_slots.append(f"{hour:02d}:{minute:02d}")

        current_minutes += 30

    return available_slots, service_name


def book_confirmed_appointment(details: dict):
    phone = str(details.get("customer_phone") or "").strip()

    if not re.fullmatch(r"[0-9]{10}", phone):
        raise HTTPException(
            status_code=400,
            detail="Mobile number must contain exactly 10 digits.",
        )

    try:
        appointment_date = date.fromisoformat(
            details["appointment_date"]
        )

        appointment_time = time.fromisoformat(
            details["appointment_time"]
        )

        customer_dob = (
            date.fromisoformat(details["customer_dob"])
            if details.get("customer_dob")
            else None
        )

        result = supabase.rpc(
            "create_appointment_booking",
            {
                "p_customer_name": details["customer_name"],
                "p_guruji_id": int(details["guruji_id"]),
                "p_service_id": (
                    int(details["service_id"])
                    if details.get("service_id") is not None
                    else None
                ),
                "p_customer_dob": (
                    customer_dob.isoformat()
                    if customer_dob
                    else None
                ),
                "p_birthplace": details.get("birthplace"),
                "p_appointment_date": appointment_date.isoformat(),
                "p_appointment_time": appointment_time.isoformat(),
                "p_customer_phone": phone,
                "p_customer_email": details.get("customer_email"),
                "p_notes": details.get("notes"),
                "p_custom_service_name": details.get(
                    "custom_service_name"
                ),
            },
        ).execute()

        return result.data

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=409,
            detail=f"Booking could not be completed: {str(exc)}",
        )


@router.post("/chat")
def booking_agent_chat(request: BookingAgentRequest):
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    session = dict(request.session or {})
    session["awaiting_confirmation"] = bool(
        session.get("awaiting_confirmation")
    )

    try:
        # Handle YES / NO confirmation.
        if session.get("awaiting_confirmation"):
            answer = message.lower().strip().strip(".!?")

            if answer in {
                "yes",
                "yes confirm",
                "confirm",
                "confirm booking",
                "book it",
            }:
                details = session.get("pending_booking") or {}

                required_fields = [
                    "customer_name",
                    "customer_phone",
                    "guruji_id",
                    "appointment_date",
                    "appointment_time",
                ]

                if any(not details.get(field) for field in required_fields):
                    session["awaiting_confirmation"] = False
                    session.pop("pending_booking", None)

                    return {
                        "reply": (
                            "Some booking details are missing. "
                            "Let's complete them first."
                        ),
                        "session": session,
                    }

                appointment_date = date.fromisoformat(
                    details["appointment_date"]
                )

                latest_slots, _ = get_available_slots(
                    guruji_id=int(details["guruji_id"]),
                    appointment_date=appointment_date,
                    service_id=(
                        int(details["service_id"])
                        if details.get("service_id") is not None
                        else None
                    ),
                    custom_service_name=details.get("custom_service_name"),
                )

                if details["appointment_time"] not in latest_slots:
                    session["awaiting_confirmation"] = False
                    session.pop("pending_booking", None)
                    session.pop("appointment_time", None)

                    return {
                        "reply": (
                            "Sorry, that slot is no longer available. "
                            "Please select another available time."
                        ),
                        "session": session,
                    }

                booking_result = book_confirmed_appointment(details)

                session["awaiting_confirmation"] = False
                session.pop("pending_booking", None)
                session["booking_completed"] = True
                session["booking_step"] = "completed"

                return {
                    "reply": (
                        "Your appointment booking has been submitted successfully! "
                        "Thank you. Please check with the platform for your booking status."
                    ),
                    "booking": booking_result,
                    "session": session,
                }

            if answer in {"no", "cancel", "no thanks", "change"}:
                session["awaiting_confirmation"] = False
                session.pop("pending_booking", None)
                session.pop("appointment_time", None)
                session["booking_step"] = "appointment_time"

                return {
                    "reply": (
                        "No problem. Your appointment has not been booked. "
                        "Please tell me another preferred time."
                    ),
                    "session": session,
                }

            session["awaiting_confirmation"] = False
            session.pop("pending_booking", None)

        gurujis, services = get_catalog()

        # Handle explicit Skip responses for optional details.
        optional_skip_handled = False

        if session.get("booking_step") == "customer_dob" and is_skip_message(message):
            session["customer_dob"] = None
            session["dob_skipped"] = True
            session["booking_step"] = "birthplace"
            optional_skip_handled = True

        elif session.get("booking_step") == "birthplace" and is_skip_message(message):
            session["birthplace"] = None
            session["birthplace_skipped"] = True
            session["booking_step"] = "customer_email"
            optional_skip_handled = True

        elif session.get("booking_step") == "customer_email" and is_skip_message(message):
            session["customer_email"] = None
            session["email_skipped"] = True
            session["booking_step"] = "notes"
            optional_skip_handled = True

        elif session.get("booking_step") == "notes" and is_skip_message(message):
            session["notes"] = None
            session["notes_skipped"] = True
            session["booking_step"] = "ready_for_summary"
            optional_skip_handled = True

        if optional_skip_handled:
            extracted = {
                "intent": "booking",
                "fields": {},
            }
        else:
            extracted = extract_booking_details(
                message=message,
                session=session,
                gurujis=gurujis,
                services=services,
            )

        intent = extracted.get("intent", "other")
        fields = extracted.get("fields") or {}

        if intent == "question":
            answer = answer_from_knowledge_base(message)

            return {
                "reply": answer,
                "session": session,
            }

        if intent != "booking":
            return {
                "reply": (
                    "Hello! I'm your AI astrology assistant. "
                    "I can answer astrology questions using our knowledge base "
                    "or help you book an appointment. What would you like to do?"
                ),
                "session": session,
            }
        # Resolve the Guruji.
        guruji_name = fields.get("guruji_name")

        if guruji_name:
            requested_name = normalize_text(str(guruji_name))

            matched_guruji = next(
                (
                    guruji
                    for guruji in gurujis
                    if normalize_text(guruji["guruji_name"]) == requested_name
                ),
                None,
            )

            if matched_guruji:
                if session.get("guruji_id") != int(matched_guruji["id"]):
                    session.pop("appointment_time", None)

                session["guruji_id"] = int(matched_guruji["id"])
                session["guruji_name"] = matched_guruji["guruji_name"]

            else:
                session.pop("guruji_id", None)
                session.pop("guruji_name", None)

        # Resolve predefined or custom service.
        service_name = fields.get("service_name")
        custom_service_name = fields.get("custom_service_name")

        service_changed = False

        if service_name:
            requested_service = normalize_text(str(service_name))

            matched_service = next(
                (
                    service
                    for service in services
                    if normalize_text(service["service_name"]) == requested_service
                ),
                None,
            )

            if matched_service:
                new_service_id = int(matched_service["id"])

                service_changed = (
                    session.get("service_id") != new_service_id
                    or session.get("custom_service_name") is not None
                )

                session["service_id"] = new_service_id
                session["service_name"] = matched_service["service_name"]
                session.pop("custom_service_name", None)

            else:
                service_changed = True
                session.pop("service_id", None)
                session.pop("service_name", None)
                session["custom_service_name"] = str(service_name).strip()

        if custom_service_name:
            service_changed = True
            session.pop("service_id", None)
            session.pop("service_name", None)
            session["custom_service_name"] = str(custom_service_name).strip()

        if service_changed:
            session.pop("appointment_time", None)

        # A new date also requires a new time selection.
        if fields.get("appointment_date") is not None:
            new_date = str(fields["appointment_date"]).strip()

            if session.get("appointment_date") != new_date:
                session.pop("appointment_time", None)

            session["appointment_date"] = new_date

        # Merge extracted details.
        simple_fields = [
            "appointment_time",
            "customer_name",
            "customer_phone",
            "customer_dob",
            "birthplace",
            "customer_email",
            "notes",
        ]

        for field in simple_fields:
            value = fields.get(field)

            if value is not None:
                session[field] = str(value).strip()

                if field == "customer_dob":
                    session["dob_skipped"] = False

                if field == "birthplace":
                    session["birthplace_skipped"] = False

        # Ask for Guruji.
        if not session.get("guruji_id"):
            names = ", ".join(
                guruji["guruji_name"] for guruji in gurujis
            )

            session["booking_step"] = "guruji"

            return {
                "reply": (
                    "Sure! Which Guruji would you like to consult? "
                    f"Available Gurujis: {names}."
                ),
                "session": session,
            }

        # Ask for service.
        if not session.get("service_id") and not session.get("custom_service_name"):
            service_names = ", ".join(
                service["service_name"] for service in services
            )

            session["booking_step"] = "service"

            return {
                "reply": (
                    f"Which service would you like? Available services: "
                    f"{service_names}. You can also tell me another service "
                    "if it is not listed."
                ),
                "session": session,
            }

        # Ask for appointment date.
        if not session.get("appointment_date"):
            session["booking_step"] = "appointment_date"

            return {
                "reply": (
                    "Which date would you prefer for your appointment? "
                    "Please mention the date, for example, 2 December 2026."
                ),
                "session": session,
            }

        try:
            selected_date = date.fromisoformat(
                session["appointment_date"]
            )
        except ValueError:
            session.pop("appointment_date", None)
            session["booking_step"] = "appointment_date"

            return {
                "reply": "Please provide the appointment date in a valid format.",
                "session": session,
            }

        # Check available slots.
        available_slots, selected_service_name = get_available_slots(
            guruji_id=int(session["guruji_id"]),
            appointment_date=selected_date,
            service_id=(
                int(session["service_id"])
                if session.get("service_id") is not None
                else None
            ),
            custom_service_name=session.get("custom_service_name"),
        )

        if not available_slots:
            session.pop("appointment_time", None)
            session["booking_step"] = "appointment_date"

            return {
                "reply": (
                    f"Sorry, there are no available slots for "
                    f"{selected_service_name} on "
                    f"{selected_date.strftime('%d %B %Y')}. "
                    "Please choose another date."
                ),
                "session": session,
            }

        # Ask for time.
        selected_time = session.get("appointment_time")

        if not selected_time:
            session["booking_step"] = "appointment_time"
            displayed_slots = ", ".join(available_slots)

            return {
                "reply": (
                    f"Good news! {session['guruji_name']} has available slots "
                    f"for {selected_service_name} on "
                    f"{selected_date.strftime('%d %B %Y')}:\n"
                    f"{displayed_slots}\n\n"
                    "Which time would you prefer? Please use one of the listed slots."
                ),
                "session": session,
            }

        if selected_time not in available_slots:
            session.pop("appointment_time", None)
            session["booking_step"] = "appointment_time"

            return {
                "reply": (
                    "That time is not available. Please choose one of these slots:\n"
                    + ", ".join(available_slots)
                ),
                "session": session,
            }

        # Ask for customer name.
        if not session.get("customer_name"):
            session["booking_step"] = "customer_name"

            return {
                "reply": "May I know your full name for the appointment?",
                "session": session,
            }

        # Ask for mobile number.
        phone = str(session.get("customer_phone") or "").strip()

        if not re.fullmatch(r"[0-9]{10}", phone):
            session.pop("customer_phone", None)
            session["booking_step"] = "customer_phone"

            return {
                "reply": (
                    "Please share your 10-digit mobile number. "
                    "We need it to complete the booking."
                ),
                "session": session,
            }

        # Ask for DOB separately. Customer can skip.
        if (
            not session.get("customer_dob")
            and not session.get("dob_skipped")
        ):
            session["booking_step"] = "customer_dob"

            return {
                "reply": (
                    "What is your date of birth? "
                    "Please enter it in DD-MM-YYYY or YYYY-MM-DD format. "
                    "If you don't know it or prefer not to share it, type Skip."
                ),
                "session": session,
            }

        # Ask for birthplace separately. Customer can skip.
        if (
            not session.get("birthplace")
            and not session.get("birthplace_skipped")
        ):
            session["booking_step"] = "birthplace"

            return {
                "reply": (
                    "What is your birthplace (city or town)? "
                    "If you don't know it or prefer not to share it, type Skip."
                ),
                "session": session,
            }

        # Ask for email. This field is optional.
        if (
            not session.get("customer_email")
            and not session.get("email_skipped")
        ):
            session["booking_step"] = "customer_email"

            return {
                "reply": (
                    "Would you like to share your email address? "
                    "This is optional. Type Skip if you do not want to provide it."
                ),
                "session": session,
            }

        # Validate email if provided.
        email_value = str(session.get("customer_email") or "").strip()
        if email_value and not re.fullmatch(
            r"[^\s@]+@[^\s@]+\.[^\s@]+", email_value
        ):
            session.pop("customer_email", None)
            session["email_skipped"] = False
            session["booking_step"] = "customer_email"

            return {
                "reply": (
                    "That email address does not look valid. "
                    "Please enter a valid email address or type Skip."
                ),
                "session": session,
            }

        # Ask for additional notes. This field is optional.
        if (
            session.get("notes") is None
            and not session.get("notes_skipped")
        ):
            session["booking_step"] = "notes"

            return {
                "reply": (
                    "Do you have any additional requirements or notes for the Guruji? "
                    "This is optional. Type Skip if you have nothing to add."
                ),
                "session": session,
            }
        # Validate DOB if provided.
        if session.get("customer_dob"):
            try:
                dob = date.fromisoformat(session["customer_dob"])

                if dob >= date.today():
                    session.pop("customer_dob", None)
                    session["dob_skipped"] = False
                    session["booking_step"] = "customer_dob"

                    return {
                        "reply": (
                            "The date of birth should be in the past. "
                            "Please provide a valid DOB or type Skip."
                        ),
                        "session": session,
                    }

            except ValueError:
                session.pop("customer_dob", None)
                session["dob_skipped"] = False
                session["booking_step"] = "customer_dob"

                return {
                    "reply": (
                        "I could not understand that date of birth. "
                        "Please enter YYYY-MM-DD or DD-MM-YYYY, or type Skip."
                    ),
                    "session": session,
                }

        # Prepare booking summary.
        pending_booking = {
            "customer_name": session["customer_name"],
            "customer_phone": phone,
            "guruji_id": int(session["guruji_id"]),
            "service_id": (
                int(session["service_id"])
                if session.get("service_id") is not None
                else None
            ),
            "custom_service_name": session.get("custom_service_name"),
            "appointment_date": selected_date.isoformat(),
            "appointment_time": selected_time,
            "customer_dob": session.get("customer_dob"),
            "birthplace": session.get("birthplace"),
            "customer_email": session.get("customer_email"),
            "notes": session.get("notes"),
        }

        session["pending_booking"] = pending_booking
        session["awaiting_confirmation"] = True
        session["booking_step"] = "confirmation"

        return {
            "reply": (
                "Please review your appointment details:\n\n"
                f"Name: {pending_booking['customer_name']}\n"
                f"Mobile: {pending_booking['customer_phone']}\n"
                f"Guruji: {session['guruji_name']}\n"
                f"Service: {selected_service_name}\n"
                f"Date: {selected_date.strftime('%d %B %Y')}\n"
                f"Time: {selected_time}\n"
                f"DOB: {pending_booking['customer_dob'] or 'Not provided'}\n"
                f"Birthplace: {pending_booking['birthplace'] or 'Not provided'}\n"
                f"Email: {pending_booking['customer_email'] or 'Not provided'}\n"
                f"Additional notes: {pending_booking['notes'] or 'None'}\n\n"
                "Would you like me to confirm this appointment? "
                "Reply YES to book or NO to cancel."
            ),
            "session": session,
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("BOOKING AGENT ERROR:", str(exc))

        raise HTTPException(
            status_code=502,
            detail=(
                "The booking assistant is temporarily unavailable. "
                "Please try again."
            ),
        )
