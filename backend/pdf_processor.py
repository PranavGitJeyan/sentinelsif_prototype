import io
import os
from typing import Tuple
import pypdf
from fastapi import HTTPException, status, UploadFile

MAX_PDF_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB limit
PDF_MAGIC_BYTES = b"%PDF-"

def validate_and_extract_pdf_text(file_bytes: bytes, filename: str = "uploaded.pdf") -> str:
    """
    Validates PDF magic bytes, size limits, and password protection.
    Extracts text using pypdf cleanly.
    Never logs or persists raw PDF content.
    """
    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Uploaded file is empty (0 bytes)."
        )

    if len(file_bytes) > MAX_PDF_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Uploaded file exceeds the maximum permitted size of {MAX_PDF_SIZE_BYTES // (1024 * 1024)}MB."
        )

    # Validate PDF magic header
    if not file_bytes.startswith(PDF_MAGIC_BYTES):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid file format. The file does not have a valid PDF signature header (%PDF-)."
        )

    try:
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        if reader.is_encrypted:
            # Check if password protected
            try:
                # Attempt empty password decrypt
                if not reader.decrypt(""):
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail="PDF file is password protected and cannot be processed."
                    )
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="PDF file is encrypted or password-protected."
                )

        extracted_text_list = []
        for idx, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                extracted_text_list.append(page_text.strip())

        full_text = "\n\n".join(extracted_text_list).strip()
        if not full_text or len(full_text) < 10:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No readable text found in PDF. The document may be scanned or empty."
            )

        return full_text

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to parse PDF document: {type(e).__name__}"
        )
