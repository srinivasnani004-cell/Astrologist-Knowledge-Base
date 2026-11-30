
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from backend.api_auth import require_gopi_api_key
from backend.document_processing.pdf_processor import extract_text_from_pdf
from backend.document_processing.chunker import split_text_into_chunks
from backend.document_processing.embedding_service import generate_embeddings
from backend.document_processing.document_service import save_processed_document


router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])

MAX_FILE_SIZE = 10 * 1024 * 1024

RESTAURANT_PRICE_WARNING = (
    "IMPORTANT: The menu prices are illustrative sample values "
    "for RAG testing only. They are not verified live restaurant prices. "
    "Customers must confirm actual prices, availability, and operating "
    "hours with the restaurant before making decisions."
)


def build_restaurant_text(data: dict) -> str:
    restaurant = data.get("restaurant")

    if not isinstance(restaurant, dict):
        raise ValueError("Restaurant information is missing or invalid.")

    restaurant_name = restaurant.get("name")

    if not restaurant_name:
        raise ValueError("Restaurant name is required.")

    items = data.get("items")

    if not isinstance(items, list) or not items:
        raise ValueError("Restaurant menu items are missing or invalid.")

    location = restaurant.get("location") or {}
    opening_hours = restaurant.get("opening_hours") or {}
    payment_methods = restaurant.get("payment_methods") or []

    if not isinstance(location, dict):
        raise ValueError("Restaurant location must be an object.")

    if not isinstance(opening_hours, dict):
        raise ValueError("Opening hours must be an object.")

    if not isinstance(payment_methods, list):
        raise ValueError("Payment methods must be a list.")

    currency = data.get("currency", "INR")

    lines = [
        f"Restaurant Name: {restaurant_name}",
        f"Tagline: {restaurant.get('tagline', 'Not provided')}",
        (
            "Location: "
            f"{location.get('city', 'Not provided')}, "
            f"{location.get('state', 'Not provided')}"
        ),
        f"Opening Days: {opening_hours.get('days', 'Not provided')}",
        f"Opening Time: {opening_hours.get('opens', 'Not provided')}",
        f"Closing Time: {opening_hours.get('closes', 'Not provided')}",
        (
            "Payment Methods: "
            + ", ".join(str(method) for method in payment_methods)
            if payment_methods
            else "Payment Methods: Not provided"
        ),
        f"Currency: {currency}",
        "",
        "Restaurant Menu and Catering Information:",
        "",
    ]

    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(
                f"Menu item number {index} must be an object."
            )

        item_name = item.get("name")

        if not item_name:
            raise ValueError(
                f"Menu item number {index} does not have a name."
            )

        lines.extend([
            f"Menu Item: {item_name}",
            f"Category: {item.get('category', 'Not provided')}",
            f"Price: {item.get('price', 'Not provided')} {currency}",
            f"Description: {item.get('description', 'Not provided')}",
        ])

        if item.get("price_unit"):
            lines.append(f"Price Unit: {item['price_unit']}")

        if item.get("minimum_guests") is not None:
            lines.append(f"Minimum Guests: {item['minimum_guests']}")

        if item.get("source_page") is not None:
            lines.append(f"Source PDF Page: {item['source_page']}")

        lines.append("")

    source_note = data.get("note", "")

    lines.extend([
        "Price and Information Disclaimer:",
        str(source_note),
        RESTAURANT_PRICE_WARNING,
    ])

    return "\n".join(lines)


@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    """Upload and process an Astrology PDF document."""

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required",
        )

    if Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed",
        )

    temp_path = None

    try:
        content = await file.read(MAX_FILE_SIZE + 1)

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded PDF is empty",
            )

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="PDF must be 10 MB or smaller",
            )

        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file",
            )

        with NamedTemporaryFile(
            delete=False,
            suffix=".pdf",
        ) as temp_file:
            temp_file.write(content)
            temp_path = Path(temp_file.name)

        extracted_text = extract_text_from_pdf(str(temp_path))
        chunks = split_text_into_chunks(extracted_text)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No readable text found in PDF",
            )

        embeddings = generate_embeddings(chunks)

        document_id = save_processed_document(
            document_name=Path(file.filename).name,
            file_path=f"uploaded-pdfs/{Path(file.filename).name}",
            chunks=chunks,
            embeddings=embeddings,
            domain="astrology",
            file_type="PDF",
        )

        return {
            "message": "PDF processed and saved successfully",
            "document_id": document_id,
            "document_name": Path(file.filename).name,
            "domain": "astrology",
            "chunks_saved": len(chunks),
            "embedding_dimensions": len(embeddings[0]),
            "processing_status": "completed",
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"PDF processing failed: {str(exc)}",
        )

    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)

        await file.close()


@router.post("/upload-json")
async def upload_restaurant_json(
    file: UploadFile = File(...),
    authenticated: bool = Depends(require_gopi_api_key),
):
    """Upload and process a restaurant JSON document."""

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required",
        )

    if Path(file.filename).suffix.lower() != ".json":
        raise HTTPException(
            status_code=400,
            detail="Only JSON files are allowed for this endpoint",
        )

    try:
        content = await file.read(MAX_FILE_SIZE + 1)

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded JSON file is empty",
            )

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="JSON file must be 10 MB or smaller",
            )

        try:
            data = json.loads(content.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise HTTPException(
                status_code=400,
                detail="Invalid JSON file or unsupported text encoding",
            )

        if not isinstance(data, dict):
            raise HTTPException(
                status_code=400,
                detail="JSON root must be an object",
            )

        try:
            restaurant_text = build_restaurant_text(data)
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            )

        chunks = split_text_into_chunks(restaurant_text)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No readable restaurant information found",
            )

        embeddings = generate_embeddings(chunks)

        document_name = Path(file.filename).name

        document_id = save_processed_document(
            document_name=document_name,
            file_path=f"uploaded-json/{document_name}",
            chunks=chunks,
            embeddings=embeddings,
            domain="restaurant",
            file_type="JSON",
        )

        return {
            "message": "Restaurant JSON processed and saved successfully",
            "document_id": document_id,
            "document_name": document_name,
            "restaurant_name": data["restaurant"]["name"],
            "domain": "restaurant",
            "chunks_saved": len(chunks),
            "embedding_dimensions": len(embeddings[0]),
            "processing_status": "completed",
            "price_warning": (
                "Menu prices are illustrative sample values "
                "and are not verified live restaurant prices."
            ),
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Restaurant JSON processing failed: {str(exc)}",
        )

    finally:
        await file.close()
