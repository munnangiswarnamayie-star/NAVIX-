
import json
from pathlib import Path

import fitz
from google.genai import types

from modules.config import (
    get_gemini_client,
    GEMINI_MODEL
)


def extract_pdf_text(pdf_path):
    """Extract readable text from a PDF document."""

    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Document not found: {path}"
        )

    if path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported currently.")

    extracted_pages = []

    with fitz.open(path) as document:

        if len(document) == 0:
            raise ValueError("The PDF document is empty.")

        for page_number, page in enumerate(document, start=1):

            page_text = page.get_text("text").strip()

            if page_text:
                extracted_pages.append(
                    f"\n--- PAGE {page_number} ---\n{page_text}"
                )

    full_text = "\n".join(extracted_pages)

    if not full_text.strip():
        raise ValueError(
            "No readable text found. This may be a scanned PDF. "
            "OCR support will be added separately."
        )

    return {
        "text": full_text,
        "page_count": len(extracted_pages)
    }


def analyze_document(pdf_path, document_type="auto"):
    """
    Extract logistics information from a PDF using Gemini.

    Returns structured JSON-compatible data.
    """

    try:

        # 1. Extract PDF text
        pdf_result = extract_pdf_text(pdf_path)

        document_text = pdf_result["text"]

        # 2. Connect to Gemini
        client = get_gemini_client()

        # 3. Prepare AI extraction instructions
        prompt = f"""
You are an AI document intelligence system
for an enterprise logistics platform called LegacyLink AI.

Analyze the following logistics document.

Requested document type: {document_type}

Extract the following information wherever available:

- document_type
- supplier_name
- document_number
- document_date
- due_date
- material_name
- quantity
- unit
- unit_price
- total_amount
- currency
- purchase_order_reference
- delivery_reference
- customer_name
- missing_fields
- notes

IMPORTANT RULES:

1. Return valid JSON only.
2. Do not invent missing information.
3. Use null for unavailable individual values.
4. Use numbers for quantity, unit_price and total_amount.
5. Use arrays for missing_fields and notes.
6. Mention uncertain or inconsistent information in notes.
7. Preserve the actual values from the document.
8. Do not calculate values that are not explicitly supported
   by the document.

Required JSON structure:

{{
    "document_type": null,
    "supplier_name": null,
    "document_number": null,
    "document_date": null,
    "due_date": null,
    "material_name": null,
    "quantity": null,
    "unit": null,
    "unit_price": null,
    "total_amount": null,
    "currency": null,
    "purchase_order_reference": null,
    "delivery_reference": null,
    "customer_name": null,
    "missing_fields": [],
    "notes": []
}}

DOCUMENT CONTENT:

{document_text[:30000]}
"""

        # 4. Send document content to Gemini
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1
            )
        )

        # 5. Parse Gemini JSON response
        response_text = response.text

        if not response_text:
            raise ValueError(
                "Gemini returned an empty response."
            )

        cleaned_response = response_text.strip()

        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.split(
                "\n", 1
            )[1]

            cleaned_response = cleaned_response.rsplit(
                "```", 1
            )[0].strip()

        extracted_data = json.loads(cleaned_response)

        if not isinstance(extracted_data, dict):
            raise ValueError(
                "Gemini returned an invalid JSON object."
            )

        # 6. Independently identify missing important fields
        required_fields = [
            "supplier_name",
            "document_number",
            "document_date",
            "material_name",
            "quantity",
            "total_amount"
        ]

        missing_fields = [
            field
            for field in required_fields
            if extracted_data.get(field) is None
            or extracted_data.get(field) == ""
        ]

        extracted_data["missing_fields"] = missing_fields

        # 7. Return structured result
        return {
            "success": True,
            "message": "Document analyzed successfully.",
            "document_name": Path(pdf_path).name,
            "page_count": pdf_result["page_count"],
            "document_type": extracted_data.get("document_type"),
            "extracted_data": extracted_data
        }

    except Exception as error:

        return {
            "success": False,
            "message": str(error)
        }
