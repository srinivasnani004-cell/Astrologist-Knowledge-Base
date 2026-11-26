from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.document_processing.pdf_processor import extract_text_from_pdf
from backend.document_processing.chunker import split_text_into_chunks
from backend.document_processing.embedding_service import generate_embeddings
from backend.document_processing.document_service import save_processed_document

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])

MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    if Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    temp_path = None

    try:
        content = await file.read(MAX_FILE_SIZE + 1)

        if not content:
            raise HTTPException(status_code=400, detail="Uploaded PDF is empty")

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail="PDF must be 10 MB or smaller")

        if not content.startswith(b"%PDF-"):
            raise HTTPException(status_code=400, detail="Invalid PDF file")

        with NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            temp_file.write(content)
            temp_path = Path(temp_file.name)

        extracted_text = extract_text_from_pdf(str(temp_path))
        chunks = split_text_into_chunks(extracted_text)

        if not chunks:
            raise HTTPException(status_code=400, detail="No readable text found in PDF")

        embeddings = generate_embeddings(chunks)

        document_id = save_processed_document(
            document_name=Path(file.filename).name,
            file_path=f"uploaded-pdfs/{Path(file.filename).name}",
            chunks=chunks,
            embeddings=embeddings,
        )

        return {
            "message": "PDF processed and saved successfully",
            "document_id": document_id,
            "document_name": Path(file.filename).name,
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