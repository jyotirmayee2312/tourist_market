import json
import io
import re
from pathlib import Path

import boto3
import fitz  # PyMuPDF
from pdf2image import convert_from_path
from botocore.exceptions import NoCredentialsError, ClientError


# ===============================
# AWS CLIENTS
# ===============================
REGION = "ap-south-1"

textract = boto3.client("textract", region_name=REGION)
bedrock = boto3.client("bedrock-runtime", region_name=REGION)


# ===============================
# STEP 1: TRY FITZ (PyMuPDF)
# ===============================
def extract_text_fitz(pdf_path: str) -> str:
    try:
        doc = fitz.open(pdf_path)
        text = ""

        for page in doc:
            text += page.get_text("text") + " "

        return text.strip()
    except Exception:
        return ""


def is_text_sufficient(text: str) -> bool:
    return len(text) > 10


# ===============================
# STEP 2: OCR USING TEXTRACT
# ===============================
def textract_image_bytes(image_bytes: bytes) -> str:
    try:
        response = textract.detect_document_text(
            Document={"Bytes": image_bytes}
        )
    except NoCredentialsError:
        raise RuntimeError("AWS credentials not configured.")
    except ClientError as e:
        raise RuntimeError(f"Textract error: {e}")

    lines = [
        block["Text"]
        for block in response["Blocks"]
        if block["BlockType"] == "LINE"
    ]
    return "\n".join(lines)


def extract_text_textract_pdf(pdf_path: str) -> str:
    images = convert_from_path(pdf_path)
    text = ""

    for img in images:
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        text += textract_image_bytes(buf.getvalue()) + "\n"

    return text.strip()


# ===============================
# STEP 3: CLEAN TEXT
# ===============================
def normalize_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# ===============================
# STEP 4: BEDROCK JSON EXTRACTION
# ===============================
def extract_json_bedrock(text: str) -> dict:
    prompt = f"""
You are a boarding pass extraction expert.

Extract the following fields from the text and return ONLY valid JSON.

Fields:
- airline
- passengerName
- flightNumber
- pnr
- from
- to
- travelDate (YYYY-MM-DD)
- boardingTime (HH:MM)
- departureTime (HH:MM)
- boardingZone
- seatNumber
- gate
- arrivalTerminal
- services

Rules:
- If a field is missing, return an empty string
- Do NOT hallucinate
- Output must be valid JSON only

Text:
<<<{text}>>>
"""

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 2000,
        "temperature": 0,
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }

    response = bedrock.invoke_model(
        modelId="anthropic.claude-3-haiku-20240307-v1:0",
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json"
    )

    response_body = json.loads(response["body"].read())
    raw_output = response_body["content"][0]["text"]

    return json.loads(raw_output)


# ===============================
# STEP 5: MAIN CONTROLLER
# ===============================
def process_boarding_pass(pdf_path: str) -> dict:
    pdf_path = str(Path(pdf_path).resolve())

    # 1️⃣ Try FITZ
    text = extract_text_fitz(pdf_path)

    print("----- FITZ Extracted Text -----")
    print(text)
    print("----- END FITZ Text -----")

    source = "FITZ"

    # 2️⃣ Fallback to Textract
    if not is_text_sufficient(text):
        text = extract_text_textract_pdf(pdf_path)
        source = "Textract"

    text = normalize_text(text)

    # 3️⃣ Bedrock JSON formatting
    extracted_json = extract_json_bedrock(text)
    extracted_json["source"] = source + " + Bedrock"

    return extracted_json


# ===============================
# CLI ENTRY
# ===============================
if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python3 boarding_pass_extractor.py <boarding_pass.pdf>")
        sys.exit(1)

    result = process_boarding_pass(sys.argv[1])
    print(json.dumps(result, indent=4))
